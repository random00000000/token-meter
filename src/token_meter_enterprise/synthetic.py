from token_meter_enterprise.models import (
    AuditEvent,
    CapacitySummary,
    ConsentPolicy,
    DataSource,
    OnboardingStatus,
    TeamInsight,
    TenantDashboard,
    TrendPoint,
)

DEMO_TENANT_ID = "northstar-demo"


def build_demo_dashboard() -> TenantDashboard:
    """Return deterministic synthetic data; no personal or provider data is read."""
    return TenantDashboard(
        tenant_id=DEMO_TENANT_ID,
        tenant_name="Northstar Engineering (Synthetic Demo)",
        generated_at="2026-07-28T14:00:00Z",
        sources=(
            DataSource(
                id="synthetic-planning",
                label="Synthetic planning dataset",
                kind="synthetic",
                state="demo-only",
                collected_at="2026-07-28T14:00:00Z",
                detail="In-memory fixtures only. No provider API or desktop meter is connected.",
            ),
            DataSource(
                id="codex-admin-placeholder",
                label="Codex organization usage",
                kind="official-admin-api",
                state="not-configured",
                collected_at="Never",
                detail=(
                    "Placeholder only. Requires documented API access, tenant authorization, "
                    "credentials, and contract tests before activation."
                ),
                authorization_required=True,
            ),
            DataSource(
                id="claude-billing-placeholder",
                label="Claude organization billing",
                kind="billing-export",
                state="not-configured",
                collected_at="Never",
                detail="Placeholder only. No billing export, secret, or connection exists.",
                authorization_required=True,
            ),
        ),
        capacity=(
            CapacitySummary(
                "Codex", "credits", 6840, 10000, 82, 100, "July planning period", 65, 85
            ),
            CapacitySummary(
                "Claude Code",
                "currency",
                10920,
                12000,
                69,
                90,
                "July planning period",
                70,
                90,
            ),
        ),
        trends=(
            TrendPoint("Apr", 74, 42),
            TrendPoint("May", 91, 51),
            TrendPoint("Jun", 112, 58),
            TrendPoint("Jul", 126, 66),
        ),
        teams=(
            TeamInsight(
                "Platform",
                31,
                34,
                "healthy",
                88,
                "Shared two approved debugging playbooks.",
            ),
            TeamInsight(
                "Product Apps",
                46,
                52,
                "watch",
                73,
                "Capacity demand rose alongside weekly active adoption.",
            ),
            TeamInsight(
                "Developer Experience",
                24,
                25,
                "healthy",
                92,
                "Reduced access blockers from 7 to 2 in the demo period.",
            ),
            TeamInsight(
                "Data Systems",
                25,
                33,
                "constrained",
                61,
                "Provider capacity is the constraint; usage is not scored as productivity.",
            ),
        ),
        consent=ConsentPolicy(
            policy_version="demo-v1",
            state="not-requested",
            contribution_enabled=False,
            leaderboard_enabled=False,
            minimum_cohort_size=5,
            permitted_fields=(),
            statement=(
                "Personal meter contribution is disabled. The standalone desktop meter is not "
                "connected, enrolled, queried, or changed by this demonstrator."
            ),
        ),
        onboarding=OnboardingStatus(
            tenant_created=True,
            roles_reviewed=True,
            privacy_policy_published=True,
            provider_sources_configured=False,
            personal_meter_requested=False,
            production_auth_configured=False,
        ),
        audit_events=(
            AuditEvent(
                "evt-003",
                "2026-07-28T13:40:00Z",
                "demo-admin",
                "privacy-policy.review",
                "demo-v1",
                "success",
                "Reviewed synthetic policy; no consent request was issued.",
            ),
            AuditEvent(
                "evt-002",
                "2026-07-28T13:20:00Z",
                "demo-executive",
                "report.preview",
                "executive-summary",
                "success",
                "Generated a local synthetic report preview.",
            ),
            AuditEvent(
                "evt-001",
                "2026-07-28T13:00:00Z",
                "system-demo",
                "tenant.create",
                DEMO_TENANT_ID,
                "success",
                "Created deterministic in-memory tenant fixture.",
            ),
        ),
        monthly_license_cost=18400,
        estimated_avoidable_cost=2760,
    )


def build_second_tenant_dashboard() -> TenantDashboard:
    """A second fixture used to verify tenant isolation."""
    dashboard = build_demo_dashboard()
    return TenantDashboard(
        tenant_id="harbor-demo",
        tenant_name="Harbor Labs (Synthetic Demo)",
        generated_at=dashboard.generated_at,
        sources=dashboard.sources,
        capacity=dashboard.capacity,
        trends=dashboard.trends,
        teams=dashboard.teams,
        consent=dashboard.consent,
        onboarding=dashboard.onboarding,
        audit_events=dashboard.audit_events,
        monthly_license_cost=9200,
        estimated_avoidable_cost=870,
    )
