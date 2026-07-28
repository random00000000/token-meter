from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from dataclasses import dataclass
from platform import system


def resolve_ui_family(master: tk.Misc) -> str:
    installed = set(tkfont.families(master))
    platform_fallbacks = {
        "Windows": ("Segoe UI", "Arial"),
        "Darwin": ("SF Pro Text", "Helvetica Neue", "Helvetica"),
        "Linux": ("DejaVu Sans", "Noto Sans", "Liberation Sans"),
    }.get(system(), ("TkDefaultFont",))
    preferred = platform_fallbacks if system() == "Windows" else ("Manrope", *platform_fallbacks)
    return next((family for family in preferred if family in installed), "TkDefaultFont")


def small_ui_font(
    size: int, weight: str = "normal", family: str | None = None
) -> tuple[str, int, str]:
    return (family or "TkDefaultFont", size, weight)


@dataclass(frozen=True)
class GaugeSkin:
    mode: str = "watermark"
    panel: str = "#111820"
    bezel: str = "#303b45"
    track: str = "#26313a"
    safe: str = "#50d890"
    caution: str = "#f3b64c"
    danger: str = "#f05b61"
    text: str = "#edf3f7"
    muted: str = "#82909b"
    needle: str = "#f4f7f9"


class FuelGauge(tk.Canvas):
    """Code-drawn desktop readout; replace this view to add future visual skins."""

    def __init__(self, master: tk.Misc, skin: GaugeSkin | None = None) -> None:
        self.skin = skin or GaugeSkin()
        self.ui_family = resolve_ui_family(master)
        super().__init__(
            master,
            width=200,
            height=46,
            bg=self.skin.panel,
            highlightthickness=0,
        )
        self._remaining: float | None = None
        self._title = "SELECT A LIMIT"
        self._subtitle = "No provider quota available"
        self.bind("<Configure>", lambda _event: self._draw())

    def set_value(self, remaining_percent: float | None, title: str, subtitle: str = "") -> None:
        self._remaining = (
            None if remaining_percent is None else min(100.0, max(0.0, remaining_percent))
        )
        self._title = title
        self._subtitle = subtitle
        self._draw()

    def set_skin(self, skin: GaugeSkin) -> None:
        self.skin = skin
        self.configure(bg=skin.panel)
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        width = max(self.winfo_width(), 190)
        height = max(self.winfo_height(), 44)
        if self.skin.mode == "openlab-console":
            self._draw_console(width, height)
            return
        left, right = 8, width - 8
        self.create_text(
            left + 1,
            7,
            anchor="nw",
            text=self._title.upper(),
            fill="#101419",
            font=small_ui_font(8, family=self.ui_family),
        )
        self.create_text(
            left,
            6,
            anchor="nw",
            text=self._title.upper(),
            fill=self.skin.text,
            font=small_ui_font(8, family=self.ui_family),
        )
        value = "UNAVAILABLE" if self._remaining is None else f"{self._remaining:.0f}% REMAINING"
        self.create_text(
            right + 1,
            7,
            anchor="ne",
            text=value,
            fill="#101419",
            font=small_ui_font(9, "bold", self.ui_family),
        )
        self.create_text(
            right,
            6,
            anchor="ne",
            text=value,
            fill=self.skin.text,
            font=small_ui_font(9, "bold", self.ui_family),
        )
        bar_y = 25
        self.create_rectangle(left, bar_y + 1, right, bar_y + 3, fill="#101419", outline="")
        self.create_rectangle(left, bar_y, right, bar_y + 2, fill=self.skin.track, outline="")
        if self._remaining is not None:
            color = (
                self.skin.danger
                if self._remaining <= 15
                else self.skin.caution
                if self._remaining <= 30
                else self.skin.safe
            )
            self.create_rectangle(
                left,
                bar_y,
                left + (right - left) * self._remaining / 100,
                bar_y + 2,
                fill=color,
                outline="",
            )
        self.create_text(
            left + 1,
            41,
            anchor="sw",
            text=self._subtitle,
            fill="#101419",
            font=small_ui_font(8, family=self.ui_family),
        )
        self.create_text(
            left,
            40,
            anchor="sw",
            text=self._subtitle,
            fill=self.skin.muted,
            font=small_ui_font(8, family=self.ui_family),
        )

    def _draw_console(self, width: int, height: int) -> None:
        remaining = self._remaining
        self.create_rectangle(7, 7, width - 7, height - 7, outline=self.skin.safe, width=2)
        self.create_text(
            18,
            18,
            anchor="nw",
            text=("TOKEN METER // " + self._title).upper(),
            fill=self.skin.safe,
            font=("TkFixedFont", 8, "bold"),
        )
        value = "REMAINING UNKNOWN" if remaining is None else f"{remaining:.0f}% REMAIN"
        self.create_text(
            18,
            45,
            anchor="nw",
            text=value,
            fill=self.skin.safe,
            font=("TkFixedFont", 18, "bold"),
        )
        x, y, bar_width = 18, 78, width - 36
        self.create_rectangle(x, y, x + bar_width, y + 8, fill=self.skin.track, outline="")
        if remaining is not None:
            self.create_rectangle(
                x,
                y,
                x + bar_width * remaining / 100,
                y + 8,
                fill=self.skin.safe,
                outline="",
            )
        self.create_text(
            18,
            99,
            anchor="nw",
            text=self._subtitle.upper(),
            fill=self.skin.muted,
            font=("TkFixedFont", 8, "bold"),
        )
