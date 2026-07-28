from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from token_meter.models import ProviderCapabilities, UsageMeter, UsageSnapshot, utc_now
from token_meter.providers.base import UsageProvider


def parse_stats_cache(value: dict[str, Any]) -> tuple[UsageMeter, ...]:
    """Extract only aggregate counters from Claude Code's local stats cache."""
    candidates: tuple[tuple[str, str], ...] = (
        ("totalTokens", "Total recorded tokens"),
        ("totalTokenCount", "Total recorded tokens"),
        ("totalInputTokens", "Recorded input tokens"),
        ("totalOutputTokens", "Recorded output tokens"),
    )
    meters: list[UsageMeter] = []
    seen_labels: set[str] = set()
    for key, label in candidates:
        number = value.get(key)
        if (
            isinstance(number, (int, float))
            and not isinstance(number, bool)
            and number >= 0
            and label not in seen_labels
        ):
            meters.append(
                UsageMeter(
                    id=key,
                    label=label,
                    unit="tokens",
                    used=float(number),
                    detail=(
                        "Aggregate activity from Claude Code's local statistics; no quota implied."
                    ),
                )
            )
            seen_labels.add(label)
    return tuple(meters)


class ClaudeCodeProvider(UsageProvider):
    id = "claude-code"
    display_name = "Claude Code"

    def __init__(self, home: Path | None = None) -> None:
        self.home = home or Path.home()
        self.root = self.home / ".claude"
        self.stats = self.root / "stats-cache.json"

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            local_usage=True,
            collection_sources=("local-file",),
            notes=(
                "Reads only aggregate counters from ~/.claude/stats-cache.json.",
                "Claude Code subscription quota is not available from this source.",
            ),
        )

    def collect_usage(self) -> UsageSnapshot:
        now = utc_now().isoformat()
        if not self.root.exists():
            return UsageSnapshot(
                self.id,
                self.display_name,
                "not-installed",
                now,
                "local-file",
                message="Claude Code local data was not found.",
            )
        if not self.stats.is_file():
            return UsageSnapshot(
                self.id,
                self.display_name,
                "unavailable",
                now,
                "local-file",
                message="Claude Code does not expose supported local usage totals on this device.",
                warnings=("Subscription quota is not available from supported local data.",),
            )
        try:
            raw = json.loads(self.stats.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return UsageSnapshot(
                self.id,
                self.display_name,
                "error",
                now,
                "local-file",
                message="Claude Code's local statistics could not be read.",
            )
        if not isinstance(raw, dict):
            raw = {}
        meters = parse_stats_cache(raw)
        updated = raw.get("lastComputedDate")
        return UsageSnapshot(
            self.id,
            self.display_name,
            "connected" if meters else "unavailable",
            updated if isinstance(updated, str) else now,
            "local-file",
            meters,
            message=None if meters else "No supported aggregate token fields were found.",
            warnings=("Claude Code subscription quota is not exposed by this local cache.",),
        )
