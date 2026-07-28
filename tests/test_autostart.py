from token_meter.autostart import should_auto_configure


def test_only_packaged_windows_app_auto_configures_startup() -> None:
    assert should_auto_configure("Windows", True, True)
    assert not should_auto_configure("Windows", False, True)
    assert not should_auto_configure("Linux", True, True)
    assert not should_auto_configure("Windows", True, False)
