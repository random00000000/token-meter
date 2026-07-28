from token_meter.app import (
    format_usage_rate,
    meter_percent_used_per_hour,
    meter_remaining_percent,
    select_primary_usage,
)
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


def test_percent_used_per_hour_uses_comparable_reset_window() -> None:
    previous_meter = UsageMeter(
        "quota",
        "Quota",
        "percent",
        used=20,
        limit=100,
        remaining=80,
        reset_at="2026-01-02T00:00:00Z",
    )
    current_meter = UsageMeter(
        "quota",
        "Quota",
        "percent",
        used=30,
        limit=100,
        remaining=70,
        reset_at="2026-01-02T00:00:00Z",
    )
    previous = UsageSnapshot(
        "codex", "Codex", "connected", "2026-01-01T10:00:00Z", "local-file"
    )
    current = UsageSnapshot(
        "codex", "Codex", "connected", "2026-01-01T12:00:00Z", "local-file"
    )

    assert meter_percent_used_per_hour(previous, previous_meter, current, current_meter) == 5


def test_percent_used_per_hour_rejects_reset_and_short_samples() -> None:
    previous_meter = UsageMeter(
        "quota",
        "Quota",
        "percent",
        limit=100,
        remaining=80,
        reset_at="2026-01-02T00:00:00Z",
    )
    reset_meter = UsageMeter(
        "quota",
        "Quota",
        "percent",
        limit=100,
        remaining=98,
        reset_at="2026-01-03T00:00:00Z",
    )
    current_meter = UsageMeter(
        "quota",
        "Quota",
        "percent",
        limit=100,
        remaining=79,
        reset_at="2026-01-02T00:00:00Z",
    )
    previous = UsageSnapshot(
        "codex", "Codex", "connected", "2026-01-01T10:00:00Z", "local-file"
    )
    too_soon = UsageSnapshot(
        "codex", "Codex", "connected", "2026-01-01T10:04:00Z", "local-file"
    )
    later = UsageSnapshot(
        "codex", "Codex", "connected", "2026-01-01T11:00:00Z", "local-file"
    )

    assert meter_percent_used_per_hour(previous, previous_meter, later, reset_meter) is None
    assert meter_percent_used_per_hour(previous, previous_meter, too_soon, current_meter) is None


def test_usage_rate_copy_is_explicit_about_units() -> None:
    assert format_usage_rate(None) == "RATE LEARNING"
    assert format_usage_rate(0) == "<0.1% USED/H"
    assert format_usage_rate(2.34) == "2.3% USED/H"
