from __future__ import annotations

import ctypes
from ctypes import wintypes
from dataclasses import dataclass

WM_SPAWN_WORKER = 0x052C
SMTO_NORMAL = 0
GA_ROOT = 2
GWL_STYLE = -16
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040
GW_HWNDPREV = 3


def choose_desktop_host(progman: int, workerw_with_defview: int, workerw_after_defview: int) -> int:
    """Prefer Explorer's visible icon layer, then wallpaper WorkerW and Progman."""
    return workerw_with_defview or workerw_after_defview or progman


def desktop_position(
    host_width: int,
    host_height: int,
    width: int,
    height: int,
    right_margin: int,
    bottom_margin: int,
) -> tuple[int, int]:
    """Position a top-level tool window in Explorer's logical client coordinates."""
    return (
        host_width - width - right_margin,
        host_height - height - bottom_margin,
    )


@dataclass
class DesktopLayerManager:
    """Keep a native tool window immediately above Explorer and below apps."""

    window_id: int
    original_parent: int = 0
    original_style: int = 0
    host: int = 0

    def __post_init__(self) -> None:
        user32 = vars(ctypes)["windll"].user32
        root = int(user32.GetAncestor(self.window_id, GA_ROOT))
        self.window_id = root or self.window_id
        self.original_parent = int(user32.GetParent(self.window_id))
        self.original_style = int(user32.GetWindowLongW(self.window_id, GWL_STYLE))

    def _find_host(self) -> int:
        user32 = vars(ctypes)["windll"].user32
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
        callback_type = vars(ctypes)["WINFUNCTYPE"](wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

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
        width: int,
        height: int,
        right_margin: int = 48,
        bottom_margin: int = 80,
    ) -> bool:
        user32 = vars(ctypes)["windll"].user32
        host = self._find_host()
        if not host:
            return False
        client = wintypes.RECT()
        if not user32.GetClientRect(host, ctypes.byref(client)):
            return False
        x, y = desktop_position(
            client.right - client.left,
            client.bottom - client.top,
            width,
            height,
            right_margin,
            bottom_margin,
        )
        if user32.GetParent(self.window_id) != self.original_parent:
            user32.SetParent(self.window_id, self.original_parent)
        user32.SetWindowLongW(self.window_id, GWL_STYLE, self.original_style)
        window_above_desktop = int(user32.GetWindow(host, GW_HWNDPREV))
        if window_above_desktop == self.window_id:
            window_above_desktop = int(user32.GetWindow(window_above_desktop, GW_HWNDPREV))
        insert_after = window_above_desktop or host
        user32.SetWindowPos(
            self.window_id,
            insert_after,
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
        self.host = 0

    def is_attached(self) -> bool:
        # Reassert Z-order on each lifecycle poll because app windows come and go.
        return False
