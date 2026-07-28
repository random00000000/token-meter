from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from token_meter.models import ProviderCapabilities, UsageMeter, UsageSnapshot, utc_now
from token_meter.providers.base import UsageProvider

_TAIL_BYTES = 2 * 1024 * 1024


def _iso_from_epoch(value: object) -> str | None:
    if not isinstance(value, (int, float)) or value <= 0:
        return None
    try:
        return datetime.fromtimestamp(value, tz=timezone.utc).isoformat()
    except (OverflowError, OSError, ValueError):
        return None


def _number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def find_latest_token_event(path: Path) -> tuple[dict[str, Any], str | None] | None:
    """Read only a bounded tail and return the newest Codex token_count payload."""
    try:
        with path.open("rb") as handle:
            size = handle.seek(0, 2)
            handle.seek(max(0, size - _TAIL_BYTES))
            data = handle.read().decode("utf-8", errors="replace")
    except OSError:
        return None

    lines = data.splitlines()
    if size > _TAIL_BYTES and lines:
        lines = lines[1:]
    for line in reversed(lines):
        if '"token_count"' not in line or '"event_msg"' not in line:
            continue
        try:
            record = json.loads(line)
        except (json.JSONDecodeError, TypeError):
            continue
        payload = record.get("payload")
        if (
            record.get("type") == "event_msg"
            and isinstance(payload, dict)
            and payload.get("type") == "token_count"
        ):
            return payload, record.get("timestamp")
    return None


class CodexProvider(UsageProvider):
    id = "codex"
    display_name = "Codex"

    def __init__(self, home: Path | None = None) -> None:
        self.home = home or Path.home()
        self.sessions = self.home / ".codex" / "sessions"

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            local_usage=True,
            quota=True,
            collection_sources=("local-file",),
            notes=(
                "Reads bounded tails of local Codex session JSONL files.",
                "Quota is shown only when a token_count event reports rate limits.",
            ),
        )

    def collect_usage(self) -> UsageSnapshot:
        now = utc_now().isoformat()
        if not (self.home / ".codex").exists():
            return UsageSnapshot(
                self.id,
                self.display_name,
                "not-installed",
                now,
                "local-file",
                message="Codex local data was not found.",
            )
        latest = self.newest_file(self.sessions, "*.jsonl")
        if latest is None:
            return UsageSnapshot(
                self.id,
                self.display_name,
                "unavailable",
                now,
                "local-file",
                message="No Codex usage events are available yet.",
            )
        event = find_latest_token_event(latest)
        if event is None:
            return UsageSnapshot(
                self.id,
                self.display_name,
                "unavailable",
                now,
                "local-file",
                message="The latest Codex session has no supported usage event.",
            )

        payload, timestamp = event
        info_value = payload.get("info")
        info: dict[str, Any] = info_value if isinstance(info_value, dict) else {}
        total_value = info.get("total_token_usage")
        total: dict[str, Any] = total_value if isinstance(total_value, dict) else {}
        rate_value = payload.get("rate_limits")
        rate: dict[str, Any] = rate_value if isinstance(rate_value, dict) else {}
        meters: list[UsageMeter] = []

        primary_value = rate.get("primary")
        primary: dict[str, Any] = primary_value if isinstance(primary_value, dict) else {}
        used_percent = _number(primary.get("used_percent"))
        if used_percent is not None:
            window_minutes = _number(primary.get("window_minutes"))
            window = (
                f"{int(window_minutes / 1440)} day window"
                if window_minutes and window_minutes % 1440 == 0
                else f"{int(window_minutes)} minute window"
                if window_minutes
                else "Provider limit"
            )
            meters.append(
                UsageMeter(
                    id="primary-rate-limit",
                    label="Usage limit",
                    unit="percent",
                    used=used_percent,
                    limit=100.0,
                    remaining=max(0.0, 100.0 - used_percent),
                    reset_at=_iso_from_epoch(primary.get("resets_at")),
                    window_label=window,
                    detail="Reported directly by the Codex session.",
                )
            )

        total_tokens = _number(total.get("total_tokens"))
        if total_tokens is not None:
            meters.append(
                UsageMeter(
                    id="session-tokens",
                    label="Current session tokens",
                    unit="tokens",
                    used=total_tokens,
                    detail=(
                        "Cumulative tokens reported for the latest local session; no quota implied."
                    ),
                )
            )
        context = _number(info.get("model_context_window"))
        last_value = info.get("last_token_usage")
        last: dict[str, Any] = last_value if isinstance(last_value, dict) else {}
        last_tokens = _number(last.get("total_tokens"))
        if context is not None and last_tokens is not None:
            meters.append(
                UsageMeter(
                    id="context-window",
                    label="Latest turn context",
                    unit="tokens",
                    used=last_tokens,
                    limit=context,
                    remaining=max(0.0, context - last_tokens),
                    window_label="Model context window",
                )
            )

        plan = rate.get("plan_type")
        label = str(plan).title() + " plan" if isinstance(plan, str) and plan else None
        warnings: list[str] = []
        if not any(meter.id == "primary-rate-limit" for meter in meters):
            warnings.append("Codex did not report a quota limit in the latest event.")
        return UsageSnapshot(
            self.id,
            self.display_name,
            "connected",
            timestamp if isinstance(timestamp, str) else now,
            "local-file",
            tuple(meters),
            account_label=label,
            warnings=tuple(warnings),
        )
