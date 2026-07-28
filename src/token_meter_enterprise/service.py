from __future__ import annotations

from collections.abc import Iterable

from token_meter_enterprise.models import AuditEvent, Principal, Role, TenantDashboard


class TenantAccessError(PermissionError):
    """Raised when a principal attempts to cross a tenant boundary."""


class RoleAccessError(PermissionError):
    """Raised when a tenant member lacks the required prototype capability."""


ROLE_CAPABILITIES: dict[Role, frozenset[str]] = {
    "organization-owner": frozenset({"dashboard", "executive-report", "audit", "onboarding"}),
    "viewer": frozenset({"dashboard"}),
    "executive": frozenset({"dashboard", "executive-report"}),
    "admin": frozenset({"dashboard", "executive-report", "audit", "onboarding"}),
}


class EnterpriseDashboardService:
    """Tenant-scoped read service with no provider or personal-meter data path."""

    def __init__(self, dashboards: Iterable[TenantDashboard]) -> None:
        self._dashboards = {dashboard.tenant_id: dashboard for dashboard in dashboards}

    def dashboard_for(self, principal: Principal, tenant_id: str) -> TenantDashboard:
        self._authorize(principal, tenant_id, "dashboard")
        return self._get_dashboard(tenant_id)

    def audit_for(self, principal: Principal, tenant_id: str) -> tuple[AuditEvent, ...]:
        self._authorize(principal, tenant_id, "audit")
        return self._get_dashboard(tenant_id).audit_events

    def executive_report_for(self, principal: Principal, tenant_id: str) -> TenantDashboard:
        self._authorize(principal, tenant_id, "executive-report")
        return self._get_dashboard(tenant_id)

    def _authorize(self, principal: Principal, tenant_id: str, capability: str) -> None:
        if principal.tenant_id != tenant_id:
            raise TenantAccessError("Cross-tenant dashboard access is not permitted.")
        if capability not in ROLE_CAPABILITIES[principal.role]:
            raise RoleAccessError(f"Role {principal.role!r} cannot access {capability!r}.")

    def _get_dashboard(self, tenant_id: str) -> TenantDashboard:
        try:
            return self._dashboards[tenant_id]
        except KeyError as error:
            raise TenantAccessError("Tenant dashboard is not available.") from error
