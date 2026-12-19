"""Controlled ADB/fastboot responses flow into actionable QML connection guidance."""
from pathlib import Path
import subprocess

import pytest

from curseofdroid.device.detect import detect
from curseofdroid.transport.base import Result
from curseofdroid.platform.tools import Tools


@pytest.mark.parametrize("transport,state,code", [
    ("adb", "no permissions (user in plugdev group)", "permission"),
    ("adb", "unauthorized", "unauthorized"),
    ("adb", "offline", "offline"),
    ("adb", "bootloader", "unsupported"),
    ("fastboot", "no permissions", "permission"),
    ("fastboot", "unknown", "unsupported"),
])
def test_unavailable_device_modes_never_trigger_a_target_probe(transport, state, code):
    commands = []
    def runner(argv, timeout):
        commands.append(argv)
        assert argv in (["adb", "devices", "-l"], ["fastboot", "devices"])
        return Result(argv, 0, "SECRET-SERIAL " + state if argv[0] == transport else "", "")
    found = detect("adb", "fastboot", runner)
    assert len(found) == 1 and found[0].profile is None
    assert found[0].problem.startswith(code + ":")
    assert "SECRET-SERIAL" not in found[0].problem and len(commands) == 2


@pytest.fixture
def dashboard_model(app, monkeypatch):
    from curseofdroid.gui.dashboard import Dashboard
    monkeypatch.setattr("curseofdroid.gui.dashboard.find_tools", lambda: Tools(Path("adb"), Path("fastboot"), "PATH"))
    return Dashboard()


def wait(app, model):
    from PySide6.QtTest import QTest
    for _ in range(500):
        app.processEvents()
        if not model.busy:
            return
        QTest.qWait(5)
    pytest.fail("Discovery did not finish")


@pytest.mark.parametrize("failure,code", [
    ("permission denied SECRET-SERIAL", "permission"),
    ("device offline SECRET-SERIAL", "offline"),
    ("unauthorized SECRET-SERIAL", "unauthorized"),
    ("USB communication failed SECRET-SERIAL", "probe-failed"),
    (subprocess.TimeoutExpired(["adb", "-s", "SECRET-SERIAL"], 1), "timeout"),
    (FileNotFoundError("PRIVATE-PATH"), "tool-missing"),
    (PermissionError("PRIVATE-PATH"), "permission"),
    (OSError("PRIVATE-PATH"), "tool-error"),
    (RuntimeError("PRIVATE-PATH"), "probe-failed"),
])
def test_discovery_errors_have_typed_guidance_without_private_output(app, dashboard_model, monkeypatch, failure, code):
    model = dashboard_model
    def runner(argv, timeout):
        if isinstance(failure, Exception):
            raise failure
        return Result(argv, 1, "SECRET-SERIAL", failure)
    monkeypatch.setattr("curseofdroid.gui.dashboard.detect", lambda a, f: detect(a, f, runner))
    model.refresh()
    wait(app, model)
    assert model.diagnosticCode == code and model.state == "error" and not model.scanned
    assert "SECRET-SERIAL" not in model.error and "PRIVATE-PATH" not in model.error
    monkeypatch.setattr("curseofdroid.gui.dashboard.detect", lambda a, f: [])
    model.refresh()
    wait(app, model)
    assert model.diagnosticCode == "disconnected" and model.scanned and not model.error


@pytest.mark.parametrize("platform,installed,expected", [
    ("Windows", True, "windows-package"), ("Windows", False, "windows-missing"),
    ("Linux", True, "linux-rules"), ("Linux", False, "linux-missing"), ("macOS", True, "macos"),
])
def test_host_driver_hint_does_not_claim_usb_readiness(app, monkeypatch, platform, installed, expected):
    from curseofdroid.gui.diagnostics import driver_hint
    from curseofdroid.platform.drivers import DriverStatus
    monkeypatch.setattr("curseofdroid.gui.diagnostics.drivers.status", lambda: DriverStatus(platform, True, installed, "PRIVATE-PATH"))
    assert driver_hint() == expected


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_qml_connection_help_and_refresh_reaches_real_discovery(app, dashboard_model, monkeypatch, tmp_path, mode, capfd):
    from PySide6.QtCore import Qt, QSettings
    from PySide6.QtTest import QTest
    from curseofdroid.gui.app import Runtime
    from curseofdroid.gui.theme import ThemeManager
    from test_qml_downloads import find_item
    calls = []
    def runner(argv, timeout):
        calls.append(argv)
        if argv == ["adb", "devices", "-l"]:
            return Result(argv, 0, "PHONE-SERIAL unauthorized\n", "")
        return Result(argv, 0, "", "")
    monkeypatch.setattr("curseofdroid.gui.dashboard.detect", lambda a, f: detect(a, f, runner))
    monkeypatch.setenv("CURSEOFDROID_HOME", str(tmp_path))
    theme = ThemeManager(QSettings(str(tmp_path / "prefs.ini"), QSettings.IniFormat))
    theme.setMode(mode)
    runtime = Runtime(app, theme, dashboard_model, auto_discover=False)
    window = runtime.engine.rootObjects()[0]
    try:
        window.setProperty("currentPage", "device")
        window.resize(1260, 900)
        QTest.qWait(30)
        button = find_item(window.contentItem(), "diagnosticRefresh")
        assert button and button.isVisible()
        QTest.mouseClick(window, Qt.LeftButton, Qt.NoModifier, button.mapToScene(button.boundingRect().center()).toPoint())
        wait(app, dashboard_model)
        assert dashboard_model.diagnosticCode == "unauthorized" and calls == [["adb", "devices", "-l"], ["fastboot", "devices"]]
        advice = find_item(window.contentItem(), "connectionAdvice")
        assert "authorization prompt" in advice.property("text")
        for size in [(1260, 900), (920, 680)]:
            window.resize(*size)
            QTest.qWait(30)
            assert not window.grabWindow().isNull()
        assert "file:" not in capfd.readouterr().err
    finally:
        window.close()
        runtime.shutdown()
