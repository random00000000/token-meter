from token_meter.app import (
    WS_EX_APPWINDOW,
    WS_EX_TOOLWINDOW,
    is_desktop_window_class,
    taskbar_hidden_exstyle,
)
from token_meter.windows_desktop import choose_desktop_host, desktop_position


def test_windows_desktop_shell_classes_are_recognized() -> None:
    assert is_desktop_window_class("Progman")
    assert is_desktop_window_class("WorkerW")


def test_normal_application_windows_are_not_desktop() -> None:
    assert not is_desktop_window_class("Chrome_WidgetWin_1")
    assert not is_desktop_window_class("CabinetWClass")
    assert not is_desktop_window_class("ApplicationFrameWindow")
    assert not is_desktop_window_class("")


def test_wallpaper_worker_is_preferred_as_desktop_host() -> None:
    assert choose_desktop_host(10, 20, 30) == 20


def test_progman_is_safe_desktop_host_fallback() -> None:
    assert choose_desktop_host(10, 0, 0) == 10


def test_missing_explorer_has_no_desktop_host() -> None:
    assert choose_desktop_host(0, 0, 0) == 0


def test_wallpaper_worker_precedes_progman_when_icon_host_missing() -> None:
    assert choose_desktop_host(10, 0, 30) == 30


def test_desktop_position_uses_explorer_logical_client_size() -> None:
    assert desktop_position(1536, 864, 210, 72, 48, 80) == (1278, 712)


def test_taskbar_hidden_style_is_toolwindow_not_appwindow() -> None:
    style = taskbar_hidden_exstyle(WS_EX_APPWINDOW)

    assert style & WS_EX_TOOLWINDOW
    assert not style & WS_EX_APPWINDOW
