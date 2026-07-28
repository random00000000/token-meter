from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Literal

Unit = Literal["tokens", "requests", "credits", "currency", "percent", "unknown"]
Source = Literal["official-api", "local-cli", "local-file", "manual"]
Status = Literal[
    "connected",
    "not-connected",
    "not-installed",
    "unsupported",
    "unavailable",
    "error",
]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None


@dataclass(frozen=True)
class UsageMeter:
    id: str
    label: str
    unit: Unit
    used: float | None = None
    limit: float | None = None
    remaining: float | None = None
    reset_at: str | None = None
    window_label: str | None = None
    detail: str | None = None

    @property
    def used_fraction(self) -> float | None:
        if self.used is None or self.limit in (None, 0):
            return None
        return min(1.0, max(0.0, self.used / self.limit))

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> UsageMeter:
        allowed = cls.__dataclass_fields__.keys()
        return cls(**{key: value[key] for key in allowed if key in value})


@dataclass(frozen=True)
class ProviderCapabilities:
    """Static adapter promises; no provider process or service is contacted."""

    local_discovery: bool = True
    local_usage: bool = False
    quota: bool = False
    network_access: bool = False
    collection_sources: tuple[Source, ...] = ()
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class UsageSnapshot:
    provider_id: str
    provider_name: str
    status: Status
    collected_at: str
    source: Source
    meters: tuple[UsageMeter, ...] = ()
    account_label: str | None = None
    message: str | None = None
    warnings: tuple[str, ...] = ()
    stale: bool = False

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["meters"] = [meter.to_dict() for meter in self.meters]
        value["warnings"] = list(self.warnings)
        return value

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> UsageSnapshot:
        return cls(
            provider_id=str(value["provider_id"]),
            provider_name=str(value["provider_name"]),
            status=value.get("status", "unavailable"),
            collected_at=str(value["collected_at"]),
            source=value.get("source", "local-file"),
            meters=tuple(UsageMeter.from_dict(item) for item in value.get("meters", [])),
            account_label=value.get("account_label"),
            message=value.get("message"),
            warnings=tuple(value.get("warnings", [])),
            stale=bool(value.get("stale", False)),
        )

    def as_stale(self) -> UsageSnapshot:
        return UsageSnapshot(
            provider_id=self.provider_id,
            provider_name=self.provider_name,
            status=self.status,
            collected_at=self.collected_at,
            source=self.source,
            meters=self.meters,
            account_label=self.account_label,
            message=self.message,
            warnings=self.warnings,
            stale=True,
        )
