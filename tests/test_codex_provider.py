import json
from pathlib import Path

from token_meter.providers.codex import (
    CodexProvider,
    find_best_token_event,
    find_latest_token_event,
)


def event(timestamp: str, used: float, tokens: int, plan: str | None = "pro") -> str:
    return json.dumps(
        {
            "timestamp": timestamp,
            "type": "event_msg",
            "payload": {
                "type": "token_count",
                "info": {
                    "total_token_usage": {"total_tokens": tokens},
                    "last_token_usage": {"total_tokens": 100},
                    "model_context_window": 1000,
                },
                "rate_limits": {
                    "primary": {
                        "used_percent": used,
                        "window_minutes": 300,
                        "resets_at": 1_800_000_000,
                    },
                    "plan_type": plan,
                },
            },
        }
    )


def test_parser_returns_newest_supported_event(tmp_path: Path) -> None:
    log = tmp_path / "session.jsonl"
    log.write_text(
        '{"type":"response_item","payload":{"content":"ignored"}}\n'
        + event("2027-01-01T00:00:00Z", 20, 100)
        + "\n"
        + event("2027-01-01T00:01:00Z", 30, 200)
        + "\n",
        encoding="utf-8",
    )
    result = find_latest_token_event(log)
    assert result is not None
    assert result[0]["rate_limits"]["primary"]["used_percent"] == 30
    assert result[1] == "2027-01-01T00:01:00Z"


def test_provider_preserves_real_quota_and_activity(tmp_path: Path) -> None:
    sessions = tmp_path / ".codex" / "sessions" / "2027" / "01" / "01"
    sessions.mkdir(parents=True)
    (sessions / "rollout.jsonl").write_text(
        event("2027-01-01T00:00:00Z", 25, 900) + "\n", encoding="utf-8"
    )
    snapshot = CodexProvider(tmp_path).collect_usage()
    assert snapshot.status == "connected"
    assert snapshot.account_label == "Pro plan"
    quota = next(meter for meter in snapshot.meters if meter.id == "primary-rate-limit")
    assert quota.used == 25
    assert quota.remaining == 75
    activity = next(meter for meter in snapshot.meters if meter.id == "session-tokens")
    assert activity.limit is None


def test_provider_ignores_newer_unqualified_zero_from_auxiliary_session(
    tmp_path: Path,
) -> None:
    sessions = tmp_path / ".codex" / "sessions" / "2027" / "01" / "01"
    sessions.mkdir(parents=True)
    (sessions / "main.jsonl").write_text(
        event("2027-01-01T12:00:00Z", 25, 900) + "\n", encoding="utf-8"
    )
    (sessions / "auxiliary.jsonl").write_text(
        event("2027-01-01T12:01:00Z", 0, 100, plan=None) + "\n", encoding="utf-8"
    )

    snapshot = CodexProvider(tmp_path).collect_usage()

    quota = next(meter for meter in snapshot.meters if meter.id == "primary-rate-limit")
    assert snapshot.collected_at == "2027-01-01T12:00:00Z"
    assert snapshot.account_label == "Pro plan"
    assert quota.used == 25
    assert quota.remaining == 75


def test_cross_session_selection_falls_back_when_plan_is_never_reported(
    tmp_path: Path,
) -> None:
    sessions = tmp_path / "sessions"
    sessions.mkdir()
    (sessions / "older.jsonl").write_text(
        event("2027-01-01T12:00:00Z", 20, 800, plan=None) + "\n", encoding="utf-8"
    )
    (sessions / "newer.jsonl").write_text(
        event("2027-01-01T12:01:00Z", 30, 900, plan=None) + "\n", encoding="utf-8"
    )

    selected = find_best_token_event(sessions)

    assert selected is not None
    assert selected[1] == "2027-01-01T12:01:00Z"
    assert selected[0]["rate_limits"]["primary"]["used_percent"] == 30


def test_missing_codex_is_not_connected(tmp_path: Path) -> None:
    snapshot = CodexProvider(tmp_path).collect_usage()
    assert snapshot.status == "not-installed"
    assert not snapshot.meters
