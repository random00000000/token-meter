from token_meter.app import is_desktop_window_class


def test_windows_desktop_shell_classes_are_recognized() -> None:
    assert is_desktop_window_class("Progman")
    assert is_desktop_window_class("WorkerW")


def test_normal_application_windows_are_not_desktop() -> None:
    assert not is_desktop_window_class("Chrome_WidgetWin_1")
    assert not is_desktop_window_class("CabinetWClass")
    assert not is_desktop_window_class("ApplicationFrameWindow")
    assert not is_desktop_window_class("")
