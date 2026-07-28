from token_meter.app import meter_remaining_percent
from token_meter.models import UsageMeter


def test_remaining_percent_uses_provider_remaining() -> None:
    meter = UsageMeter("quota", "Quota", "percent", used=40, limit=100, remaining=60)
    assert meter_remaining_percent(meter) == 60


def test_unknown_limit_stays_unknown() -> None:
    meter = UsageMeter("activity", "Activity", "tokens", used=1234)
    assert meter_remaining_percent(meter) is None


def test_fraction_is_bounded() -> None:
    meter = UsageMeter("quota", "Quota", "percent", used=140, limit=100)
    assert meter.used_fraction == 1.0
