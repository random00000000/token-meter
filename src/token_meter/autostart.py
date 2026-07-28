from __future__ import annotations

import os
import platform
import plistlib
import shlex
import sys
from importlib import import_module
from pathlib import Path
from typing import Any

APP_ID = "com.tokenmeter.app"


def launch_command() -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable]
    return [sys.executable, "-m", "token_meter"]


def should_auto_configure(system: str, frozen: bool, enabled: bool) -> bool:
    """Only packaged Windows launches reconcile their own startup registration."""
    return system == "Windows" and frozen and enabled


def configure_packaged_startup(enabled: bool) -> None:
    if should_auto_configure(platform.system(), bool(getattr(sys, "frozen", False)), enabled):
        AutoStart().set_enabled(True)


class AutoStart:
    def __init__(self, command: list[str] | None = None) -> None:
        self.command = command or launch_command()
        self.system = platform.system()

    def set_enabled(self, enabled: bool) -> None:
        if self.system == "Windows":
            self._windows(enabled)
        elif self.system == "Darwin":
            self._mac(enabled)
        else:
            self._linux(enabled)

    def _windows(self, enabled: bool) -> None:
        winreg: Any = import_module("winreg")

        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                command = " ".join(f'"{part}"' if " " in part else part for part in self.command)
                winreg.SetValueEx(key, "TokenMeter", 0, winreg.REG_SZ, command)
            else:
                try:
                    winreg.DeleteValue(key, "TokenMeter")
                except FileNotFoundError:
                    pass

    def _mac(self, enabled: bool) -> None:
        path = Path.home() / "Library" / "LaunchAgents" / f"{APP_ID}.plist"
        if not enabled:
            path.unlink(missing_ok=True)
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "Label": APP_ID,
            "ProgramArguments": self.command,
            "RunAtLoad": True,
            "ProcessType": "Interactive",
        }
        temporary = path.with_suffix(".tmp")
        with temporary.open("wb") as stream:
            plistlib.dump(data, stream)
        os.replace(temporary, path)

    def _linux(self, enabled: bool) -> None:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
        path = base / "autostart" / "token-meter.desktop"
        if not enabled:
            path.unlink(missing_ok=True)
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        command = " ".join(shlex.quote(part) for part in self.command)
        path.write_text(
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Token Meter\n"
            f"Exec={command}\n"
            "Terminal=false\n"
            "X-GNOME-Autostart-enabled=true\n",
            encoding="utf-8",
        )
