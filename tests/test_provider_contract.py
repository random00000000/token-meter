import json
from pathlib import Path

import pytest

from token_meter.providers import (
    ClaudeCodeProvider,
    CopilotCliProvider,
    CursorProvider,
    GeminiCliProvider,
    GrokProvider,
    OllamaProvider,
    OpenCodeProvider,
    create_providers,
)

FIXTURES = Path(__file__).parent / "fixtures" / "providers"


def test_claude_fixture_exposes_only_supported_aggregate_counters(tmp_path: Path) -> None:
    root = tmp_path / ".claude"
    root.mkdir()
    fixture = json.loads((FIXTURES / "claude-stats-supported.json").read_text(encoding="utf-8"))
    (root / "stats-cache.json").write_text(json.dumps(fixture), encoding="utf-8")

    snapshot = ClaudeCodeProvider(tmp_path).collect_usage()

    assert snapshot.status == "connected"
    assert {meter.id for meter in snapshot.meters} == {
        "totalInputTokens",
        "totalOutputTokens",
    }
    assert all(meter.limit is None for meter in snapshot.meters)


@pytest.mark.parametrize(
    ("provider_type", "marker"),
    [
        (GeminiCliProvider, Path(".gemini")),
        (CursorProvider, Path(".cursor")),
        (CopilotCliProvider, Path(".copilot")),
        (OpenCodeProvider, Path(".config") / "opencode"),
        (OllamaProvider, Path(".ollama")),
    ],
)
def test_discovery_only_adapters_never_invent_usage(
    tmp_path: Path, provider_type: type, marker: Path
) -> None:
    provider = provider_type(tmp_path)
    assert provider.collect_usage().status == "not-installed"
    (tmp_path / marker).mkdir(parents=True)

    snapshot = provider.collect_usage()

    assert snapshot.status == "unsupported"
    assert not snapshot.meters
    assert provider.capabilities().local_usage is False


def test_grok_placeholder_requires_explicit_integration(tmp_path: Path) -> None:
    snapshot = GrokProvider(tmp_path).collect_usage()
    assert snapshot.status == "unsupported"
    assert snapshot.source == "manual"
    assert not snapshot.meters


def test_registry_keeps_experimental_adapters_disabled_by_default(tmp_path: Path) -> None:
    assert [provider.id for provider in create_providers(home=tmp_path)] == [
        "codex",
        "claude-code",
    ]
    with pytest.raises(ValueError, match="Unknown provider"):
        create_providers(("unknown",), tmp_path)
