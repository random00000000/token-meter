from __future__ import annotations

import platform
import queue
import threading
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from token_meter.autostart import AutoStart, configure_packaged_startup
from token_meter.gauge import FuelGauge, GaugeSkin, small_ui_font
from token_meter.models import UsageMeter, UsageSnapshot, parse_datetime
from token_meter.providers import ClaudeCodeProvider, CodexProvider
from token_meter.providers.base import UsageProvider
from token_meter.storage import Settings, Store
from token_meter.tray import TrayController
from token_meter.windows_desktop import DesktopLayerManager

PANEL = "#111820"
SURFACE = "#18222c"
BORDER = "#303b45"
TEXT = "#edf3f7"
MUTED = "#82909b"
GOOD = "#50d890"
WARN = "#f3b64c"
BAD = "#f05b61"
IDLE_SIZE = (210, 72)
OPENLAB_IDLE_SIZE = (286, 126)
DETAIL_SIZE = (250, 132)
IDLE_OPACITY = 0.70
INTERACTION_SECONDS = 30
MIN_RATE_INTERVAL_SECONDS = 5 * 60
DESKTOP_WINDOW_CLASSES = frozenset({"Progman", "WorkerW"})
GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020


def format_number(value: float | None, unit: str) -> str:
    if value is None:
        return "Unknown"
    if unit == "percent":
        return f"{value:.0f}%"
    if unit == "tokens":
        return f"{value:,.0f} tokens"
    return f"{value:,.1f} {unit}"


def format_reset(value: str | None) -> str:
    moment = parse_datetime(value)
    if moment is None:
        return "Reset not reported"
    return "Resets " + moment.astimezone().strftime("%a %b %d, %I:%M %p")


def meter_remaining_percent(meter: UsageMeter) -> float | None:
    if meter.remaining is not None and meter.limit not in (None, 0):
        return 100.0 * meter.remaining / meter.limit
    if meter.used is not None and meter.limit not in (None, 0):
        return 100.0 * max(0.0, meter.limit - meter.used) / meter.limit
    return None


def meter_percent_used_per_hour(
    previous_snapshot: UsageSnapshot,
    previous_meter: UsageMeter,
    current_snapshot: UsageSnapshot,
    current_meter: UsageMeter,
) -> float | None:
    """Calculate an observed quota burn rate from comparable provider samples."""
    if (
        previous_snapshot.provider_id != current_snapshot.provider_id
        or previous_meter.id != current_meter.id
        or previous_meter.reset_at is None
        or previous_meter.reset_at != current_meter.reset_at
    ):
        return None
    previous_at = parse_datetime(previous_snapshot.collected_at)
    current_at = parse_datetime(current_snapshot.collected_at)
    previous_remaining = meter_remaining_percent(previous_meter)
    current_remaining = meter_remaining_percent(current_meter)
    if (
        previous_at is None
        or current_at is None
        or previous_remaining is None
        or current_remaining is None
    ):
        return None
    elapsed_seconds = (current_at - previous_at).total_seconds()
    used_percent = previous_remaining - current_remaining
    if elapsed_seconds < MIN_RATE_INTERVAL_SECONDS or used_percent < 0:
        return None
    return used_percent * 3600 / elapsed_seconds


def format_usage_rate(rate: float | None) -> str:
    if rate is None:
        return "RATE LEARNING"
    if rate < 0.05:
        return "<0.1% USED/H"
    return f"{rate:.1f}% USED/H"


def is_desktop_window_class(class_name: str) -> bool:
    return class_name in DESKTOP_WINDOW_CLASSES


def taskbar_hidden_exstyle(style: int) -> int:
    """Return a Windows extended style that stays out of the taskbar."""
    return (style | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW


def select_primary_usage(
    snapshots: tuple[UsageSnapshot, ...], preferred_provider_id: str = "auto"
) -> tuple[UsageSnapshot | None, UsageMeter | None]:
    if preferred_provider_id != "auto":
        preferred = next(
            (item for item in snapshots if item.provider_id == preferred_provider_id), None
        )
        if preferred is not None:
            meter = next(
                (item for item in preferred.meters if meter_remaining_percent(item) is not None),
                preferred.meters[0] if preferred.meters else None,
            )
            return preferred, meter
    for snapshot in snapshots:
        meter = next(
            (item for item in snapshot.meters if meter_remaining_percent(item) is not None),
            None,
        )
        if snapshot.status == "connected" and meter is not None:
            return snapshot, meter
    for snapshot in snapshots:
        if snapshot.meters:
            return snapshot, snapshot.meters[0]
    return (snapshots[0], None) if snapshots else (None, None)


class TokenMeterApp:
    def __init__(
        self,
        root: tk.Tk,
        providers: tuple[UsageProvider, ...] | None = None,
        store: Store | None = None,
    ) -> None:
        self.root = root
        self.providers = providers or (CodexProvider(), ClaudeCodeProvider())
        self.store = store or Store()
        self.settings = self.store.load_settings()
        try:
            configure_packaged_startup(self.settings.launch_at_login)
        except OSError:
            pass
        self.snapshots: tuple[UsageSnapshot, ...] = self.store.load_cache()
        self._rate_baselines: dict[
            tuple[str, str], tuple[UsageSnapshot, UsageMeter]
        ] = {
            (snapshot.provider_id, meter.id): (snapshot, meter)
            for snapshot in self.snapshots
            for meter in snapshot.meters
        }
        self._usage_rates: dict[tuple[str, str], float] = {}
        self.result_queue: queue.Queue[tuple[UsageSnapshot, ...]] = queue.Queue()
        self.refreshing = False
        self.expanded = False
        self.selected_key: tuple[str, str] | None = None
        self.threshold_notified: set[tuple[str, str, str | None]] = set()
        self._drag_origin = (0, 0)
        self._interaction_timer: str | None = None
        self._desktop_layer: DesktopLayerManager | None = None

        self.root.title("Token Meter")
        self.root.withdraw()
        self.root.update_idletasks()
        idle_width, idle_height = self._idle_size()
        x = max(0, self.root.winfo_screenwidth() - idle_width - 16)
        y = max(0, self.root.winfo_screenheight() - idle_height - 48)
        self.root.geometry(f"{idle_width}x{idle_height}+{x}+{y}")
        self.root.overrideredirect(True)
        self.root.configure(bg=PANEL)
        self.root.attributes("-topmost", False)
        self.root.attributes("-alpha", IDLE_OPACITY)
        self.root.bind("<Escape>", lambda _event: self.set_expanded(False))

        self._configure_styles()
        self._build_ui()
        self._apply_theme()
        self.tray = TrayController(
            self._threadsafe_interact,
            self._threadsafe_interact,
            self._threadsafe_passive,
            self._threadsafe_refresh,
            self._threadsafe_settings,
            self._threadsafe_quit,
        )
        self.tray_active = self.tray.start()
        self._set_toolwindow()
        self._initialize_desktop_layer()
        self.end_interaction()
        self._sync_desktop_visibility()
        if self.snapshots:
            self._render()
        self.refresh()
        self.root.after(200, self._poll_results)
        self.root.after(200, self._poll_desktop_visibility)

    def _configure_styles(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("Instrument.TButton", background=BORDER, foreground=TEXT, borderwidth=0)

    def _build_ui(self) -> None:
        gauge_frame = tk.Frame(self.root, bg=PANEL)
        gauge_frame.pack(fill="x", padx=2, pady=(2, 0))
        self.gauge = FuelGauge(gauge_frame, GaugeSkin())
        self.gauge.pack(fill="both", expand=True)
        self.gauge.bind("<Button-1>", lambda _event: self.set_expanded(not self.expanded))

        self.status_row = tk.Frame(self.root, bg=PANEL)
        self.status_row.pack(fill="x", padx=8, pady=(2, 5))
        self.status_hint = tk.Label(
            self.status_row,
            text="PASSIVE WATERMARK",
            bg=PANEL,
            fg=GOOD,
            font=small_ui_font(9, "bold", self.gauge.ui_family),
        )
        self.status_hint.pack(side="left")
        self.updated_label = tk.Label(
            self.status_row,
            text="WAIT",
            bg=PANEL,
            fg=MUTED,
            font=small_ui_font(8, family=self.gauge.ui_family),
        )
        self.updated_label.pack(side="right")
        for widget in (self.status_row, self.status_hint, self.updated_label):
            widget.bind("<ButtonPress-1>", self._start_drag)
            widget.bind("<B1-Motion>", self._drag)
            widget.bind("<Double-Button-1>", lambda _event: self.set_expanded(not self.expanded))

        self.details = tk.Frame(self.root, bg=PANEL)
        self.detail_status = tk.Label(
            self.details,
            bg=PANEL,
            fg=TEXT,
            anchor="w",
            font=small_ui_font(9, "bold", self.gauge.ui_family),
        )
        self.detail_status.pack(fill="x", padx=8, pady=(4, 1))
        self.detail_source = tk.Label(
            self.details,
            bg=PANEL,
            fg=MUTED,
            anchor="w",
            font=small_ui_font(8, family=self.gauge.ui_family),
        )
        self.detail_source.pack(fill="x", padx=8)
        self.footer = tk.Label(
            self.root,
            text="Esc to return • Settings in tray",
            bg=PANEL,
            fg=MUTED,
            font=("TkDefaultFont", 8),
        )

    def _apply_theme(self) -> None:
        if self.settings.theme == "openlab-console":
            skin = GaugeSkin(
                mode="openlab-console",
                panel="#071218",
                bezel="#213641",
                track="#213641",
                safe="#efb96d",
                caution="#efb96d",
                danger="#ff6f61",
                text="#efb96d",
                muted="#71848c",
                needle="#efb96d",
            )
            transparent_color = "#010203"
        else:
            skin = GaugeSkin(
                text="#f2f5f7",
                muted="#d3dbe0",
                safe="#8ed8bc",
                caution="#e7bd77",
                danger="#ec8b90",
                track="#a7b2b9",
            )
            transparent_color = PANEL
        self.gauge.set_skin(skin)
        if platform.system() == "Windows":
            try:
                self.root.attributes("-transparentcolor", transparent_color)
            except tk.TclError:
                pass

    def _idle_size(self) -> tuple[int, int]:
        return OPENLAB_IDLE_SIZE if self.settings.theme == "openlab-console" else IDLE_SIZE

    def _desktop_luminance(self) -> float | None:
        if platform.system() != "Windows":
            return None
        try:
            from PIL import ImageGrab, ImageStat

            idle_width, idle_height = self._idle_size()
            x = max(0, self.root.winfo_screenwidth() - idle_width - 16)
            y = max(0, self.root.winfo_screenheight() - idle_height - 48)
            image = ImageGrab.grab(
                bbox=(x, y, x + idle_width, y + idle_height),
                all_screens=True,
            ).convert("L")
            return float(ImageStat.Stat(image.resize((32, 12))).mean[0])
        except (ImportError, OSError):
            return None

    def refresh(self) -> None:
        if self.refreshing:
            return
        self.refreshing = True
        self.updated_label.configure(text="SCANNING")

        def collect() -> None:
            snapshots: list[UsageSnapshot] = []
            for provider in self.providers:
                try:
                    snapshots.append(provider.collect_usage())
                except Exception:
                    snapshots.append(
                        UsageSnapshot(
                            provider.id,
                            provider.display_name,
                            "error",
                            datetime.now().astimezone().isoformat(),
                            "local-file",
                            message="The provider adapter failed safely.",
                        )
                    )
            self.result_queue.put(tuple(snapshots))

        threading.Thread(target=collect, name="token-meter-refresh", daemon=True).start()

    def _poll_results(self) -> None:
        try:
            snapshots = self.result_queue.get_nowait()
        except queue.Empty:
            pass
        else:
            self._update_usage_rates(snapshots)
            self.snapshots = snapshots
            self.store.save_cache(snapshots)
            self.refreshing = False
            self._render()
            self._notify_thresholds()
        self.root.after(250, self._poll_results)

    def _update_usage_rates(self, snapshots: tuple[UsageSnapshot, ...]) -> None:
        current_keys: set[tuple[str, str]] = set()
        for snapshot in snapshots:
            for meter in snapshot.meters:
                key = (snapshot.provider_id, meter.id)
                current_keys.add(key)
                baseline = self._rate_baselines.get(key)
                if baseline is None:
                    self._rate_baselines[key] = (snapshot, meter)
                    continue
                previous_snapshot, previous_meter = baseline
                rate = meter_percent_used_per_hour(
                    previous_snapshot,
                    previous_meter,
                    snapshot,
                    meter,
                )
                previous_at = parse_datetime(previous_snapshot.collected_at)
                current_at = parse_datetime(snapshot.collected_at)
                previous_remaining = meter_remaining_percent(previous_meter)
                current_remaining = meter_remaining_percent(meter)
                if rate is not None:
                    self._usage_rates[key] = rate
                    self._rate_baselines[key] = (snapshot, meter)
                elif current_at is not None and (
                    previous_at is None
                    or current_at > previous_at
                    and (
                        previous_meter.reset_at != meter.reset_at
                        or previous_remaining is None
                        or current_remaining is None
                        or current_remaining > previous_remaining
                    )
                ):
                    self._usage_rates.pop(key, None)
                    self._rate_baselines[key] = (snapshot, meter)
        for key in set(self._usage_rates) - current_keys:
            self._usage_rates.pop(key, None)

    def _render(self) -> None:
        snapshot, meter = select_primary_usage(self.snapshots, self.settings.active_provider_id)
        if snapshot is not None and meter is not None:
            self._select_meter(snapshot, meter)
            state = snapshot.status.replace("-", " ").upper()
            if snapshot.stale:
                state += " • CACHED"
            self.detail_status.configure(text=f"{snapshot.provider_name}  {state}")
            source = snapshot.message or snapshot.account_label or f"Source: {snapshot.source}"
            self.detail_source.configure(text=source[:48])
        elif snapshot is not None:
            self.gauge.set_value(
                None, snapshot.provider_name, snapshot.message or "Quota unavailable"
            )
            self.detail_status.configure(
                text=f"{snapshot.provider_name}  {snapshot.status.replace('-', ' ').upper()}"
            )
            self.detail_source.configure(text=(snapshot.message or "No local quota data")[:48])
        else:
            self.gauge.set_value(None, "No supported quota", "Connect a supported local provider")
            self.detail_status.configure(text="NO ACTIVE PROVIDER")
            self.detail_source.configure(text="Choose a provider in Settings")
        freshest = max((snapshot.collected_at for snapshot in self.snapshots), default="")
        moment = parse_datetime(freshest)
        self.updated_label.configure(
            text=moment.astimezone().strftime("%H:%M") if moment else "NOW"
        )
        connected = snapshot is not None and snapshot.status == "connected"
        rate = (
            self._usage_rates.get((snapshot.provider_id, meter.id))
            if snapshot is not None and meter is not None
            else None
        )
        self.status_hint.configure(
            text=f"LIVE · {format_usage_rate(rate)}" if connected else "NO DATA",
            fg=GOOD if connected else WARN,
        )

    def _select_meter(self, snapshot: UsageSnapshot, meter: UsageMeter) -> None:
        self.selected_key = (snapshot.provider_id, meter.id)
        remaining = meter_remaining_percent(meter)
        subtitle = format_reset(meter.reset_at)
        if remaining is None:
            subtitle = meter.detail or "Activity only; no quota was reported"
        self.gauge.set_value(remaining, snapshot.provider_name, subtitle)
        tray_value = "quota unavailable" if remaining is None else f"{remaining:.0f}% remaining"
        self.tray.update_title(f"Token Meter — {snapshot.provider_name}: {tray_value}")

    def set_expanded(self, expanded: bool) -> None:
        if self.settings.click_through and self._interaction_timer is None:
            return
        self.expanded = expanded
        x, y = self.root.winfo_x(), self.root.winfo_y()
        if expanded:
            self.root.geometry(f"{DETAIL_SIZE[0]}x{DETAIL_SIZE[1]}+{x}+{y}")
            self.details.pack(fill="x")
            self.footer.pack(pady=(5, 8))
        else:
            self.details.pack_forget()
            self.footer.pack_forget()
            idle_width, idle_height = self._idle_size()
            self.root.geometry(f"{idle_width}x{idle_height}+{x}+{y}")

    def _start_drag(self, event: tk.Event[tk.Misc]) -> None:
        if not self.settings.click_through or self._interaction_timer is not None:
            self._drag_origin = (
                event.x_root - self.root.winfo_x(),
                event.y_root - self.root.winfo_y(),
            )

    def _drag(self, event: tk.Event[tk.Misc]) -> None:
        if self.settings.click_through and self._interaction_timer is None:
            return
        self.root.geometry(
            f"+{event.x_root - self._drag_origin[0]}+{event.y_root - self._drag_origin[1]}"
        )

    def _set_toolwindow(self) -> None:
        if platform.system() != "Windows":
            return
        try:
            import ctypes

            self.root.update_idletasks()
            child_hwnd = self.root.winfo_id()
            windll = vars(ctypes)["windll"]
            user32 = windll.user32
            wrapper_hwnd = user32.GetParent(child_hwnd)
            hwnd = wrapper_hwnd or child_hwnd
            style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, taskbar_hidden_exstyle(style))
            user32.SetWindowPos(
                hwnd,
                0,
                0,
                0,
                0,
                0,
                SWP_NOMOVE
                | SWP_NOSIZE
                | SWP_NOZORDER
                | SWP_NOACTIVATE
                | SWP_FRAMECHANGED,
            )
            try:
                policy = ctypes.c_int(1)
                windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, 2, ctypes.byref(policy), ctypes.sizeof(policy)
                )
            except AttributeError:
                pass
        except (AttributeError, OSError):
            pass

    def _apply_click_through(self, enabled: bool) -> None:
        if platform.system() != "Windows":
            return
        try:
            import ctypes

            hwnd = self.root.winfo_id()
            windll = vars(ctypes)["windll"]
            get_style = windll.user32.GetWindowLongW
            set_style = windll.user32.SetWindowLongW
            style = get_style(hwnd, -20)
            style = style | 0x20 if enabled else style & ~0x20
            set_style(hwnd, -20, style)
        except (AttributeError, OSError):
            pass

    def _foreground_is_desktop(self) -> bool:
        if platform.system() != "Windows":
            return True
        try:
            import ctypes

            user32 = vars(ctypes)["windll"].user32
            hwnd = user32.GetForegroundWindow()
            class_name = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(hwnd, class_name, len(class_name))
            return is_desktop_window_class(class_name.value)
        except (AttributeError, OSError):
            return False

    def _initialize_desktop_layer(self) -> None:
        if platform.system() != "Windows":
            return
        try:
            self.root.update_idletasks()
            self._desktop_layer = DesktopLayerManager(self.root.winfo_id())
        except (AttributeError, OSError):
            self._desktop_layer = None

    def _attach_desktop_layer(self) -> bool:
        if self._desktop_layer is None:
            return False
        if self._desktop_layer.is_attached():
            return True
        self.root.update_idletasks()
        width, height = self._idle_size()
        try:
            return self._desktop_layer.attach(
                width,
                height,
            )
        except (AttributeError, OSError):
            return False

    def _sync_desktop_visibility(self) -> None:
        if self._interaction_timer is not None:
            self.root.deiconify()
            self._set_toolwindow()
            return
        if platform.system() == "Windows":
            if self._attach_desktop_layer():
                if not self.root.winfo_viewable():
                    self.root.deiconify()
                    self._set_toolwindow()
                    self._attach_desktop_layer()
            elif not self._foreground_is_desktop():
                self.root.withdraw()
            else:
                if not self.root.winfo_viewable():
                    self.root.deiconify()
                    self._set_toolwindow()
        else:
            self.root.deiconify()

    def _poll_desktop_visibility(self) -> None:
        self._sync_desktop_visibility()
        self.root.after(200, self._poll_desktop_visibility)

    def begin_interaction(self) -> None:
        if self._interaction_timer is not None:
            self.root.after_cancel(self._interaction_timer)
        if self._desktop_layer is not None:
            self._desktop_layer.detach()
        self._apply_click_through(False)
        self.root.attributes("-topmost", self.settings.always_on_top)
        self.root.attributes("-alpha", 1.0)
        self._interaction_timer = self.root.after(INTERACTION_SECONDS * 1000, self.end_interaction)
        self.set_expanded(True)
        self.status_hint.configure(text="INTERACTION MODE / 30 SEC", fg=WARN)
        self.show()

    def end_interaction(self) -> None:
        if self._interaction_timer is not None:
            self.root.after_cancel(self._interaction_timer)
            self._interaction_timer = None
        was_click_through = self.settings.click_through
        self.settings.click_through = False
        self.set_expanded(False)
        self.settings.click_through = was_click_through
        self.root.attributes("-alpha", IDLE_OPACITY)
        self.root.attributes("-topmost", False)
        if self.settings.theme == "watermark":
            self._apply_theme()
        self._apply_click_through(self.settings.click_through)
        snapshot, _meter = select_primary_usage(self.snapshots, self.settings.active_provider_id)
        connected = snapshot is not None and snapshot.status == "connected"
        rate = (
            self._usage_rates.get((snapshot.provider_id, _meter.id))
            if snapshot is not None and _meter is not None
            else None
        )
        self.status_hint.configure(
            text=f"LIVE · {format_usage_rate(rate)}" if connected else "NO DATA",
            fg=GOOD if connected else WARN,
        )
        self._sync_desktop_visibility()

    def _notify_thresholds(self) -> None:
        if not self.settings.notifications:
            return
        for snapshot in self.snapshots:
            for meter in snapshot.meters:
                remaining = meter_remaining_percent(meter)
                if remaining is None or remaining > 15:
                    continue
                key = (snapshot.provider_id, meter.id, meter.reset_at)
                if key not in self.threshold_notified:
                    self.threshold_notified.add(key)
                    self.tray.notify(
                        f"{snapshot.provider_name} usage low",
                        f"{remaining:.0f}% remains for {meter.label}.",
                    )

    def open_settings(self) -> None:
        self.root.deiconify()
        self._set_toolwindow()
        window = tk.Toplevel(self.root)
        window.title("Token Meter Settings")
        window.geometry("350x360")
        window.configure(bg=PANEL)
        window.transient(self.root)
        window.attributes("-topmost", True)
        window.grab_set()
        launch = tk.BooleanVar(value=self.settings.launch_at_login)
        notifications = tk.BooleanVar(value=self.settings.notifications)
        topmost = tk.BooleanVar(value=self.settings.always_on_top)
        click_through = tk.BooleanVar(value=self.settings.click_through)
        theme = tk.StringVar(value=self.settings.theme)
        provider_ids = ["auto", *(item.id for item in self.providers)]
        provider_names = {
            "auto": "Automatic (available provider)",
            **{item.id: item.display_name for item in self.providers},
        }
        provider = tk.StringVar(
            value=provider_names.get(self.settings.active_provider_id, provider_names["auto"])
        )
        refresh = tk.IntVar(value=self.settings.refresh_minutes)
        for text, variable in (
            ("Launch at login", launch),
            ("Notify when 15% remains", notifications),
            ("Keep widget above other windows", topmost),
        ):
            tk.Checkbutton(
                window,
                text=text,
                variable=variable,
                bg=PANEL,
                fg=TEXT,
                selectcolor=SURFACE,
                activebackground=PANEL,
                activeforeground=TEXT,
                anchor="w",
            ).pack(fill="x", padx=18, pady=7)
        tk.Checkbutton(
            window,
            text="Idle watermark is click-through (Windows)",
            variable=click_through,
            bg=PANEL,
            fg=TEXT,
            selectcolor=SURFACE,
            activebackground=PANEL,
            activeforeground=TEXT,
            anchor="w",
            state="normal" if platform.system() == "Windows" else "disabled",
        ).pack(fill="x", padx=18, pady=7)
        theme_row = tk.Frame(window, bg=PANEL)
        theme_row.pack(fill="x", padx=18, pady=7)
        tk.Label(theme_row, text="Visual mode", bg=PANEL, fg=TEXT).pack(side="left")
        ttk.Combobox(
            theme_row,
            textvariable=theme,
            values=("watermark", "openlab-console"),
            state="readonly",
            width=18,
        ).pack(side="right")
        provider_row = tk.Frame(window, bg=PANEL)
        provider_row.pack(fill="x", padx=18, pady=7)
        tk.Label(provider_row, text="Active provider", bg=PANEL, fg=TEXT).pack(side="left")
        ttk.Combobox(
            provider_row,
            textvariable=provider,
            values=tuple(provider_names[item] for item in provider_ids),
            state="readonly",
            width=24,
        ).pack(side="right")
        row = tk.Frame(window, bg=PANEL)
        row.pack(fill="x", padx=18, pady=8)
        tk.Label(row, text="Refresh every", bg=PANEL, fg=TEXT).pack(side="left")
        tk.Spinbox(row, from_=1, to=60, width=4, textvariable=refresh).pack(side="left", padx=8)
        tk.Label(row, text="minutes", bg=PANEL, fg=MUTED).pack(side="left")

        def save() -> None:
            prior_launch = self.settings.launch_at_login
            self.settings = Settings(
                max(1, min(60, refresh.get())),
                launch.get(),
                notifications.get(),
                topmost.get(),
                click_through.get() if platform.system() == "Windows" else False,
                theme.get(),
                next(
                    (item for item, name in provider_names.items() if name == provider.get()),
                    "auto",
                ),
            )
            if prior_launch != self.settings.launch_at_login:
                try:
                    AutoStart().set_enabled(self.settings.launch_at_login)
                except OSError as error:
                    messagebox.showerror("Launch at login", f"Could not update startup: {error}")
                    return
            self.store.save_settings(self.settings)
            self.root.attributes("-topmost", self.settings.always_on_top)
            self._apply_theme()
            self.set_expanded(False)
            self.end_interaction()
            window.destroy()

        ttk.Button(window, text="SAVE SETTINGS", command=save, style="Instrument.TButton").pack(
            pady=12
        )

    def _threadsafe_show(self) -> None:
        self.root.after(0, self.begin_interaction)

    def _threadsafe_interact(self) -> None:
        self.root.after(0, self.begin_interaction)

    def _threadsafe_passive(self) -> None:
        self.root.after(0, self.end_interaction)

    def _threadsafe_refresh(self) -> None:
        self.root.after(0, self.refresh)

    def _threadsafe_settings(self) -> None:
        self.root.after(0, self.open_settings)

    def _threadsafe_quit(self) -> None:
        self.root.after(0, self.quit)

    def show(self) -> None:
        self.root.deiconify()
        self._set_toolwindow()
        self.root.lift()

    def quit(self) -> None:
        self.tray.stop()
        self.root.destroy()

    def schedule_refresh(self) -> None:
        self.refresh()
        self.root.after(self.settings.refresh_minutes * 60_000, self.schedule_refresh)


def main() -> None:
    root = tk.Tk()
    app = TokenMeterApp(root)
    root.after(app.settings.refresh_minutes * 60_000, app.schedule_refresh)
    root.mainloop()


if __name__ == "__main__":
    main()
