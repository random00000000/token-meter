from __future__ import annotations

import json
import os
import platform
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from token_meter.models import UsageSnapshot


def app_data_dir() -> Path:
    system = platform.system()
    if system == "Windows":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    elif system == "Darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "TokenMeter"


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=path.name, dir=path.parent, text=True)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(value, stream, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


@dataclass
class Settings:
    refresh_minutes: int = 5
    launch_at_login: bool = True
    notifications: bool = False
    always_on_top: bool = True
    click_through: bool = True
    theme: str = "watermark"
    active_provider_id: str = "auto"


class Store:
    # Version 2 discards snapshots produced by the former single-session Codex
    # selection, which could cache a transient, unqualified 100% reading.
    CACHE_VERSION = 2

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or app_data_dir()
        self.settings_path = self.root / "settings.json"
        self.cache_path = self.root / "usage-cache.json"

    def load_settings(self) -> Settings:
        raw = _read_json(self.settings_path)
        refresh = raw.get("refresh_minutes", 5)
        theme = raw.get("theme", "watermark")
        return Settings(
            refresh_minutes=max(1, min(60, refresh if isinstance(refresh, int) else 5)),
            launch_at_login=bool(raw.get("launch_at_login", True)),
            notifications=bool(raw.get("notifications", False)),
            always_on_top=bool(raw.get("always_on_top", True)),
            click_through=bool(raw.get("click_through", True)),
            theme=theme if theme in {"watermark", "openlab-console"} else "watermark",
            active_provider_id=str(raw.get("active_provider_id", "auto")),
        )

    def save_settings(self, settings: Settings) -> None:
        _atomic_json(self.settings_path, asdict(settings))

    def load_cache(self) -> tuple[UsageSnapshot, ...]:
        raw = _read_json(self.cache_path)
        if raw.get("version") != self.CACHE_VERSION:
            return ()
        try:
            return tuple(
                UsageSnapshot.from_dict(item).as_stale() for item in raw.get("snapshots", [])
            )
        except (KeyError, TypeError, ValueError):
            return ()

    def save_cache(self, snapshots: tuple[UsageSnapshot, ...]) -> None:
        _atomic_json(
            self.cache_path,
            {
                "version": self.CACHE_VERSION,
                "snapshots": [snapshot.to_dict() for snapshot in snapshots],
            },
        )
