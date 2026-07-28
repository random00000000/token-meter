from __future__ import annotations

import ctypes
from ctypes import wintypes
from dataclasses import dataclass

WM_SPAWN_WORKER = 0x052C
SMTO_NORMAL = 0
GA_ROOT = 2
GWL_STYLE = -16
WS_CHILD = 0x40000000
WS_POPUP = 0x80000000
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040


def choose_desktop_host(progman: int, workerw_with_defview: int, workerw_after_defview: int) -> int:
    """Prefer Explorer's visible icon layer, then wallpaper WorkerW and Progman."""
    return workerw_with_defview or workerw_after_defview or progman


def scaled_desktop_position(
    screen_width: int,
    screen_height: int,
    width: int,
    height: int,
    right_margin: int,
    bottom_margin: int,
    dpi_scale: float,
) -> tuple[int, int]:
    """Return SetWindowPos coordinates adjusted for cross-process DPI virtualization."""
    return (
        round(screen_width * dpi_scale) - width - right_margin,
        round(screen_height * dpi_scale) - height - bottom_margin,
    )


@dataclass
class DesktopLayerManager:
    """Best-effort parent for a native window in Explorer's desktop layer."""

    window_id: int
    original_parent: int = 0
    original_style: int = 0
    host: int = 0

    def __post_init__(self) -> None:
        user32 = ctypes.windll.user32
        root = int(user32.GetAncestor(self.window_id, GA_ROOT))
        self.window_id = root or self.window_id
        self.original_parent = int(user32.GetParent(self.window_id))
        self.original_style = int(user32.GetWindowLongW(self.window_id, GWL_STYLE))

    def _find_host(self) -> int:
        user32 = ctypes.windll.user32
        progman = int(user32.FindWindowW("Progman", None))
        if not progman:
            return 0
        result = ctypes.c_size_t()
        user32.SendMessageTimeoutW(
            progman,
            WM_SPAWN_WORKER,
            0,
            0,
            SMTO_NORMAL,
            1000,
            ctypes.byref(result),
        )
        icon_host = 0
        wallpaper_host = 0
        callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def inspect(top: int, _extra: int) -> bool:
            nonlocal icon_host, wallpaper_host
            defview = user32.FindWindowExW(top, 0, "SHELLDLL_DefView", None)
            if defview:
                icon_host = int(top)
                wallpaper_host = int(user32.FindWindowExW(0, top, "WorkerW", None))
                return False
            return True

        user32.EnumWindows(callback_type(inspect), 0)
        return choose_desktop_host(progman, icon_host, wallpaper_host)

    def attach(
        self,
        screen_width: int,
        screen_height: int,
        width: int,
        height: int,
        right_margin: int = 16,
        bottom_margin: int = 48,
    ) -> bool:
        user32 = ctypes.windll.user32
        host = self._find_host()
        if not host:
            return False
        try:
            dpi_scale = float(user32.GetDpiForWindow(host)) / 96.0
        except AttributeError:
            dpi_scale = 1.0
        if dpi_scale <= 0:
            dpi_scale = 1.0
        x, y = scaled_desktop_position(
            screen_width,
            screen_height,
            width,
            height,
            right_margin,
            bottom_margin,
            dpi_scale,
        )
        style_bits = (self.original_style & 0xFFFFFFFF) | WS_CHILD
        style = ctypes.c_long(style_bits & ~WS_POPUP).value
        user32.SetWindowLongW(self.window_id, GWL_STYLE, style)
        ctypes.set_last_error(0)
        previous_parent = user32.SetParent(self.window_id, host)
        if not previous_parent and ctypes.get_last_error():
            user32.SetWindowLongW(self.window_id, GWL_STYLE, self.original_style)
            return False
        user32.SetWindowPos(
            self.window_id,
            0,
            x,
            y,
            width,
            height,
            SWP_NOACTIVATE | SWP_SHOWWINDOW,
        )
        self.host = host
        return True

    def detach(self) -> None:
        if not self.host:
            return
        user32 = ctypes.windll.user32
        user32.SetParent(self.window_id, self.original_parent)
        user32.SetWindowLongW(self.window_id, GWL_STYLE, self.original_style)
        self.host = 0

    def is_attached(self) -> bool:
        if not self.host:
            return False
        user32 = ctypes.windll.user32
        return (
            bool(user32.IsWindow(self.host)) and int(user32.GetParent(self.window_id)) == self.host
        )
