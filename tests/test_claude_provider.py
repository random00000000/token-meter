import json
from pathlib import Path

from token_meter.providers.claude import ClaudeCodeProvider, parse_stats_cache


def test_stats_parser_only_accepts_known_aggregate_fields() -> None:
    meters = parse_stats_cache(
        {"totalInputTokens": 120, "totalOutputTokens": 30, "madeUpQuotaPercent": 50}
    )
    assert [meter.used for meter in meters] == [120, 30]
    assert all(meter.limit is None for meter in meters)


def test_claude_cache_does_not_claim_quota(tmp_path: Path) -> None:
    root = tmp_path / ".claude"
    root.mkdir()
    (root / "stats-cache.json").write_text(
        json.dumps({"totalInputTokens": 1000, "lastComputedDate": "2027-01-01T00:00:00Z"}),
        encoding="utf-8",
    )
    snapshot = ClaudeCodeProvider(tmp_path).collect_usage()
    assert snapshot.status == "connected"
    assert snapshot.meters[0].used == 1000
    assert snapshot.meters[0].limit is None
    assert "quota" in snapshot.warnings[0].lower()


def test_unknown_cache_schema_is_unavailable(tmp_path: Path) -> None:
    root = tmp_path / ".claude"
    root.mkdir()
    (root / "stats-cache.json").write_text('{"other": 1}', encoding="utf-8")
    snapshot = ClaudeCodeProvider(tmp_path).collect_usage()
    assert snapshot.status == "unavailable"
