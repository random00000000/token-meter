from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

ConnectionKind = Literal["synthetic", "official-admin-api", "billing-export"]
ConnectionState = Literal["demo-only", "not-configured", "connected", "stale", "unavailable"]
ConsentState = Literal["not-requested", "accepted", "paused", "revoked"]
Role = Literal["organization-owner", "executive", "admin", "viewer"]
AlertState = Literal["normal", "watch", "critical"]


@dataclass(frozen=True)
class Principal:
    subject_id: str
    tenant_id: str
    role: Role


@dataclass(frozen=True)
class DataSource:
    id: str
    label: str
    kind: ConnectionKind
    state: ConnectionState
    collected_at: str
    detail: str
    personal_meter_collection: bool = False
    authorization_required: bool = False


@dataclass(frozen=True)
class CapacitySummary:
    provider: str
    unit: str
    used: float
    budget: float
    active_seats: int
    assigned_seats: int
    window: str
    watch_percent: float = 70
    critical_percent: float = 90

    @property
    def used_percent(self) -> float:
        if self.budget <= 0:
            return 0.0
        return min(100.0, max(0.0, 100.0 * self.used / self.budget))

    @property
    def alert_state(self) -> AlertState:
        if self.used_percent >= self.critical_percent:
            return "critical"
        if self.used_percent >= self.watch_percent:
            return "watch"
        return "normal"


@dataclass(frozen=True)
class TrendPoint:
    label: str
    active_seats: int
    capacity_used_percent: float


@dataclass(frozen=True)
class TeamInsight:
    team: str
    active_seats: int
    eligible_seats: int
    capacity_health: Literal["healthy", "watch", "constrained"]
    enablement_percent: int
    outcome: str


@dataclass(frozen=True)
class ConsentPolicy:
    policy_version: str
    state: ConsentState
    contribution_enabled: bool
    leaderboard_enabled: bool
    minimum_cohort_size: int
    permitted_fields: tuple[str, ...]
    statement: str


@dataclass(frozen=True)
class OnboardingStatus:
    tenant_created: bool
    roles_reviewed: bool
    privacy_policy_published: bool
    provider_sources_configured: bool
    personal_meter_requested: bool
    production_auth_configured: bool

    @property
    def completed_steps(self) -> int:
        return sum(
            (
                self.tenant_created,
                self.roles_reviewed,
                self.privacy_policy_published,
                self.provider_sources_configured,
                self.production_auth_configured,
            )
        )

    @property
    def total_steps(self) -> int:
        return 5


@dataclass(frozen=True)
class AuditEvent:
    id: str
    occurred_at: str
    actor: str
    action: str
    target: str
    outcome: Literal["success", "denied"]
    detail: str


@dataclass(frozen=True)
class TenantDashboard:
    tenant_id: str
    tenant_name: str
    generated_at: str
    sources: tuple[DataSource, ...]
    capacity: tuple[CapacitySummary, ...]
    trends: tuple[TrendPoint, ...]
    teams: tuple[TeamInsight, ...]
    consent: ConsentPolicy
    onboarding: OnboardingStatus
    audit_events: tuple[AuditEvent, ...]
    monthly_license_cost: float
    estimated_avoidable_cost: float
