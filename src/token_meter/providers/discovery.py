from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from token_meter.models import ProviderCapabilities, UsageSnapshot, utc_now
from token_meter.providers.base import UsageProvider


class DiscoveryOnlyProvider(UsageProvider):
    """Detect an installation without reading account, prompt, or project data."""

    installation_markers: tuple[Path, ...] = ()
    limitation = "No supported local aggregate usage source is available."

    def __init__(self, home: Path | None = None, markers: Iterable[Path] | None = None) -> None:
        self.home = home or Path.home()
        self._markers = (
            tuple(markers)
            if markers is not None
            else tuple(self.home / marker for marker in self.installation_markers)
        )

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            notes=(
                self.limitation,
                "Installation discovery checks paths only and does not read their contents.",
            )
        )

    def collect_usage(self) -> UsageSnapshot:
        installed = any(marker.exists() for marker in self._markers)
        return UsageSnapshot(
            self.id,
            self.display_name,
            "unsupported" if installed else "not-installed",
            utc_now().isoformat(),
            "local-file",
            message=(
                self.limitation
                if installed
                else f"{self.display_name} was not found in a known local location."
            ),
        )


class GeminiCliProvider(DiscoveryOnlyProvider):
    id = "gemini-cli"
    display_name = "Gemini CLI"
    installation_markers = (Path(".gemini"),)
    limitation = "Gemini CLI has no supported local aggregate usage or quota source."


class CursorProvider(DiscoveryOnlyProvider):
    id = "cursor"
    display_name = "Cursor"
    installation_markers = (Path(".cursor"),)
    limitation = "Cursor has no supported local aggregate usage or quota source."


class CopilotCliProvider(DiscoveryOnlyProvider):
    id = "github-copilot-cli"
    display_name = "GitHub Copilot CLI"
    installation_markers = (Path(".copilot"),)
    limitation = "GitHub Copilot CLI has no supported local aggregate usage or quota source."


class OpenCodeProvider(DiscoveryOnlyProvider):
    id = "opencode"
    display_name = "OpenCode"
    installation_markers = (
        Path(".config") / "opencode",
        Path(".local") / "share" / "opencode",
    )
    limitation = "OpenCode has no supported local aggregate usage or quota source."


class OllamaProvider(DiscoveryOnlyProvider):
    id = "ollama"
    display_name = "Ollama"
    installation_markers = (Path(".ollama"),)
    limitation = (
        "Ollama is a local model runtime and exposes no provider quota; "
        "model and chat data are not read."
    )


class GrokProvider(UsageProvider):
    id = "grok"
    display_name = "Grok"

    def __init__(self, home: Path | None = None) -> None:
        # Keep the common constructor shape without using or inspecting the home directory.
        self.home = home

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            local_discovery=False,
            notes=(
                "Grok usage would require a separately authorized, documented API integration.",
                "Token Meter does not inspect browser sessions, cookies, or credentials.",
            ),
        )

    def collect_usage(self) -> UsageSnapshot:
        return UsageSnapshot(
            self.id,
            self.display_name,
            "unsupported",
            utc_now().isoformat(),
            "manual",
            message="Grok requires an explicit authorized API integration that is not implemented.",
        )
