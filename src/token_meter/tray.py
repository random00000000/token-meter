from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any


class TrayController:
    def __init__(
        self,
        show: Callable[[], None],
        interact: Callable[[], None],
        passive: Callable[[], None],
        refresh: Callable[[], None],
        settings: Callable[[], None],
        quit_app: Callable[[], None],
    ) -> None:
        self.show = show
        self.interact = interact
        self.passive = passive
        self.refresh = refresh
        self.settings = settings
        self.quit_app = quit_app
        self.icon: Any = None

    @property
    def available(self) -> bool:
        try:
            import PIL  # noqa: F401
            import pystray  # noqa: F401
        except ImportError:
            return False
        return True

    def start(self) -> bool:
        if not self.available:
            return False
        import pystray
        from PIL import Image, ImageDraw

        image = Image.new("RGBA", (64, 64), "#111820")
        draw = ImageDraw.Draw(image)
        draw.arc((9, 13, 55, 59), 195, 345, fill="#50d890", width=7)
        draw.line((32, 40, 48, 24), fill="#edf3f7", width=4)
        draw.ellipse((28, 36, 36, 44), fill="#303b45")
        menu = pystray.Menu(
            pystray.MenuItem("Show Token Meter", lambda: self.show(), default=True),
            pystray.MenuItem("Interact / Move (30 sec)", lambda: self.interact()),
            pystray.MenuItem("Return to Watermark", lambda: self.passive()),
            pystray.MenuItem("Refresh", lambda: self.refresh()),
            pystray.MenuItem("Settings…", lambda: self.settings()),
            pystray.MenuItem("Quit", lambda: self.quit_app()),
        )
        self.icon = pystray.Icon("token-meter", image, "Token Meter", menu)
        threading.Thread(target=self.icon.run, name="token-meter-tray", daemon=True).start()
        return True

    def update_title(self, title: str) -> None:
        if self.icon is not None:
            self.icon.title = title

    def notify(self, title: str, message: str) -> None:
        if self.icon is not None and hasattr(self.icon, "notify"):
            self.icon.notify(message, title)

    def stop(self) -> None:
        if self.icon is not None:
            self.icon.stop()
