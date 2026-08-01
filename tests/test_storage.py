from pathlib import Path

from token_meter.models import UsageMeter, UsageSnapshot
from token_meter.storage import Settings, Store


def test_settings_round_trip(tmp_path: Path) -> None:
    store = Store(tmp_path)
    expected = Settings(10, True, True, False, True, "openlab-console", "claude-code")
    store.save_settings(expected)
    assert store.load_settings() == expected


def test_launch_at_login_is_enabled_by_default(tmp_path: Path) -> None:
    assert Store(tmp_path).load_settings().launch_at_login


def test_legacy_usage_cache_is_not_shown_on_startup(tmp_path: Path) -> None:
    store = Store(tmp_path)
    store.cache_path.write_text(
        '{"version": 1, "snapshots": [{"provider_id": "codex"}]}',
        encoding="utf-8",
    )

    assert store.load_cache() == ()


def test_cache_loads_as_stale(tmp_path: Path) -> None:
    store = Store(tmp_path)
    snapshot = UsageSnapshot(
        "codex",
        "Codex",
        "connected",
        "2027-01-01T00:00:00Z",
        "local-file",
        (UsageMeter("quota", "Quota", "percent", 10, 100, 90),),
    )
    store.save_cache((snapshot,))
    cached = store.load_cache()
    assert cached[0].stale
    assert cached[0].meters[0].remaining == 90


def test_unknown_cache_version_is_ignored(tmp_path: Path) -> None:
    store = Store(tmp_path)
    store.cache_path.write_text('{"version":999,"snapshots":[]}', encoding="utf-8")
    assert store.load_cache() == ()
