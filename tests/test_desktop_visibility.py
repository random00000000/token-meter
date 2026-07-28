from token_meter.app import is_desktop_window_class
from token_meter.windows_desktop import choose_desktop_host, scaled_desktop_position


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


def test_desktop_position_compensates_for_dpi_virtualization() -> None:
    assert scaled_desktop_position(1536, 864, 210, 72, 16, 48, 1.25) == (1694, 960)
