from __future__ import annotations

from collections.abc import Callable, Mapping
from pathlib import Path

from token_meter.providers.base import UsageProvider
from token_meter.providers.claude import ClaudeCodeProvider
from token_meter.providers.codex import CodexProvider
from token_meter.providers.discovery import (
    CopilotCliProvider,
    CursorProvider,
    GeminiCliProvider,
    GrokProvider,
    OllamaProvider,
    OpenCodeProvider,
)

PROVIDER_TYPES: Mapping[str, Callable[[Path | None], UsageProvider]] = {
    "codex": CodexProvider,
    "claude-code": ClaudeCodeProvider,
    "gemini-cli": GeminiCliProvider,
    "cursor": CursorProvider,
    "github-copilot-cli": CopilotCliProvider,
    "opencode": OpenCodeProvider,
    "ollama": OllamaProvider,
    "grok": GrokProvider,
}

DEFAULT_PROVIDER_IDS = ("codex", "claude-code")


def create_providers(
    enabled: tuple[str, ...] = DEFAULT_PROVIDER_IDS, home: Path | None = None
) -> tuple[UsageProvider, ...]:
    """Create explicitly enabled adapters; experimental providers stay flagged off."""
    unknown = sorted(set(enabled) - PROVIDER_TYPES.keys())
    if unknown:
        raise ValueError(f"Unknown provider ids: {', '.join(unknown)}")
    return tuple(PROVIDER_TYPES[provider_id](home) for provider_id in enabled)
