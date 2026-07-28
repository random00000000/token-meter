import json
import threading
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from token_meter_enterprise.models import Principal
from token_meter_enterprise.service import (
    EnterpriseDashboardService,
    RoleAccessError,
    TenantAccessError,
)
from token_meter_enterprise.synthetic import (
    DEMO_TENANT_ID,
    build_demo_dashboard,
    build_second_tenant_dashboard,
)
from token_meter_enterprise.web import (
    build_demo_server,
    dashboard_as_dict,
    executive_report_csv,
    render_dashboard,
)


def test_demo_is_synthetic_and_personal_collection_is_disabled() -> None:
    dashboard = build_demo_dashboard()
    assert all(source.kind == "synthetic" for source in dashboard.sources[:1])
    assert not any(source.personal_meter_collection for source in dashboard.sources)
    assert dashboard.consent.state == "not-requested"
    assert not dashboard.consent.contribution_enabled
    assert dashboard.consent.permitted_fields == ()
    assert not dashboard.onboarding.personal_meter_requested


def test_dashboard_service_rejects_cross_tenant_access() -> None:
    service = EnterpriseDashboardService((build_demo_dashboard(), build_second_tenant_dashboard()))
    principal = Principal("demo-admin", DEMO_TENANT_ID, "admin")
    with pytest.raises(TenantAccessError):
        service.dashboard_for(principal, "harbor-demo")


def test_budget_thresholds_produce_deterministic_alerts() -> None:
    states = [item.alert_state for item in build_demo_dashboard().capacity]
    assert states == ["watch", "critical"]


def test_role_capabilities_limit_audit_and_reports() -> None:
    service = EnterpriseDashboardService((build_demo_dashboard(),))
    viewer = Principal("demo-viewer", DEMO_TENANT_ID, "viewer")
    executive = Principal("demo-executive", DEMO_TENANT_ID, "executive")
    admin = Principal("demo-admin", DEMO_TENANT_ID, "admin")
    with pytest.raises(RoleAccessError):
        service.executive_report_for(viewer, DEMO_TENANT_ID)
    with pytest.raises(RoleAccessError):
        service.audit_for(executive, DEMO_TENANT_ID)
    assert service.executive_report_for(executive, DEMO_TENANT_ID).tenant_id == DEMO_TENANT_ID
    assert len(service.audit_for(admin, DEMO_TENANT_ID)) == 3


def test_role_aware_views_and_report_are_explicitly_prototype_only() -> None:
    dashboard = build_demo_dashboard()
    viewer = render_dashboard(dashboard, "viewer")
    executive = render_dashboard(dashboard, "executive")
    admin = render_dashboard(dashboard, "admin")
    report = executive_report_csv(dashboard)
    assert "No personal-meter data is being collected." in viewer
    assert "No cross-provider token conversion." in viewer
    assert "No individual ranking" in viewer
    assert "Export synthetic CSV" not in viewer
    assert "Export synthetic CSV" in executive
    assert "Audit events" not in executive
    assert "Audit events" in admin
    assert "Synthetic local prototype" in report
    assert "Personal meter collection,Disabled" in report


def test_connection_placeholders_require_authorization() -> None:
    sources = build_demo_dashboard().sources
    placeholders = [source for source in sources if source.state == "not-configured"]
    assert len(placeholders) == 2
    assert all(source.authorization_required for source in placeholders)
    assert not any(source.personal_meter_collection for source in sources)


def test_status_contract_is_explicitly_synthetic() -> None:
    payload = dashboard_as_dict(build_demo_dashboard())
    assert payload == {
        "tenant_id": DEMO_TENANT_ID,
        "mode": "synthetic-only",
        "simulated_role": "viewer",
        "personal_meter_collection": False,
        "source_states": ["demo-only", "not-configured", "not-configured"],
        "consent_state": "not-requested",
        "critical_alerts": 1,
    }


def test_local_server_smoke_and_report_authorization() -> None:
    server = build_demo_server(port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address
        with urlopen(f"http://{host}:{port}/api/status", timeout=2) as response:
            payload = json.loads(response.read())
            assert response.status == 200
        assert payload["mode"] == "synthetic-only"
        assert payload["personal_meter_collection"] is False
        with urlopen(
            f"http://{host}:{port}/reports/executive.csv?role=executive", timeout=2
        ) as response:
            report = response.read().decode()
            assert response.headers["Content-Type"] == "text/csv; charset=utf-8"
        assert "Synthetic local prototype" in report
        with pytest.raises(HTTPError) as error:
            urlopen(f"http://{host}:{port}/reports/executive.csv?role=viewer", timeout=2)
        assert error.value.code == 403
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
