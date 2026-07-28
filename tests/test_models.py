from token_meter.app import meter_remaining_percent, select_primary_usage
from token_meter.models import UsageMeter, UsageSnapshot


def test_remaining_percent_uses_provider_remaining() -> None:
    meter = UsageMeter("quota", "Quota", "percent", used=40, limit=100, remaining=60)
    assert meter_remaining_percent(meter) == 60


def test_unknown_limit_stays_unknown() -> None:
    meter = UsageMeter("activity", "Activity", "tokens", used=1234)
    assert meter_remaining_percent(meter) is None


def test_fraction_is_bounded() -> None:
    meter = UsageMeter("quota", "Quota", "percent", used=140, limit=100)
    assert meter.used_fraction == 1.0


def test_primary_usage_prefers_connected_provider_with_quota() -> None:
    unavailable = UsageSnapshot(
        "claude-code",
        "Claude Code",
        "not-installed",
        "2026-01-01T00:00:00Z",
        "local-file",
    )
    meter = UsageMeter("quota", "Quota", "percent", used=25, limit=100, remaining=75)
    codex = UsageSnapshot(
        "codex", "Codex", "connected", "2026-01-01T00:00:00Z", "local-file", (meter,)
    )
    assert select_primary_usage((unavailable, codex)) == (codex, meter)


def test_explicit_provider_selection_is_respected_even_when_unavailable() -> None:
    claude = UsageSnapshot(
        "claude-code",
        "Claude Code",
        "not-installed",
        "2026-01-01T00:00:00Z",
        "local-file",
    )
    codex = UsageSnapshot("codex", "Codex", "connected", "2026-01-01T00:00:00Z", "local-file")
    assert select_primary_usage((codex, claude), "claude-code") == (claude, None)
