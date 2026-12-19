"""The registry describes fixture observations, never a compatible-install verdict."""
from pathlib import Path

import pytest

from curseofdroid.device.profile import DeviceProfile, from_props, from_fastboot
from curseofdroid.device.support import RECORDS, match_record, reference_rows
from curseofdroid.transport.adb import parse_getprop
from curseofdroid.transport.fastboot import parse_getvar_all


@pytest.mark.parametrize("record", RECORDS)
def test_registry_observations_match_actual_repository_fixture(record):
    raw = (Path("tests/fixtures") / record.evidence).read_text()
    profile = from_props(parse_getprop(raw)) if record.evidence.endswith("getprop.txt") else from_fastboot(parse_getvar_all(raw))
    assert match_record(record, profile) == ("model-match" if profile.model else "codename-only")
    for field, expected in record.observed:
        assert getattr(profile, field) == expected
    data = next(r for r in reference_rows(profile) if r["key"] == record.key)
    assert all(field["comparison"] == "same" for field in data["properties"])


@pytest.mark.parametrize("profile,expected", [
    (None, "not-selected"),
    (DeviceProfile(brand="Huawei", model="ATU-L21", codenames=["ATU_L21"]), "model-match"),
    (DeviceProfile(codenames=["atu_l21"]), "codename-only"),
    (DeviceProfile(brand="Other", model="ATU-L21", codenames=["atu_l21"]), "conflict"),
    (DeviceProfile(brand="Huawei", model="ATU-L01", codenames=["atu_l21"]), "conflict"),
    (DeviceProfile(brand="Huawei", model="ATU-L21", codenames=["msm8937_64"]), "no-match"),
])
def test_model_and_codename_evidence_are_separate(profile, expected):
    assert match_record(RECORDS[0], profile) == expected
    row = reference_rows(profile)[0]
    assert row["match"] == expected
    if expected not in {"model-match", "codename-only"}:
        assert all(not item["actual"] for item in row["properties"])


def test_current_firmware_difference_and_unknown_are_preserved():
    profile = DeviceProfile(brand="Huawei", model="ATU-L21", codenames=["atu_l21"], android_version="11", ab="unknown")
    data = {item["field"]: item for item in reference_rows(profile)[0]["properties"]}
    assert data["android_version"]["comparison"] == "different" and data["android_version"]["sample"] == "10"
    assert data["ab"]["comparison"] == "unknown" and profile.ab == "unknown"


def test_qml_registry_browsing_and_live_device_comparison(app, tmp_path, monkeypatch, capfd):
    from PySide6.QtCore import QSettings
    from PySide6.QtTest import QTest
    from curseofdroid.device.detect import Detected
    from curseofdroid.gui.app import Runtime
    from curseofdroid.gui.dashboard import Dashboard
    from curseofdroid.gui.theme import ThemeManager
    from test_qml_downloads import find_item
    monkeypatch.setenv("CURSEOFDROID_HOME", str(tmp_path))
    monkeypatch.setattr("curseofdroid.transport.base.Tool.run", lambda *args, **kw: pytest.fail("Profile browsing must not probe a phone"))
    dashboard = Dashboard()
    theme = ThemeManager(QSettings(str(tmp_path / "prefs.ini"), QSettings.IniFormat))
    runtime = Runtime(app, theme, dashboard, auto_discover=False)
    window = runtime.engine.rootObjects()[0]
    try:
        window.setProperty("currentPage", "device")
        QTest.qWait(30)
        card = find_item(window.contentItem(), "supportProfiles")
        assert card and len(dashboard.supportProfiles) == 3
        card.setProperty("selectedProfile", 1)
        profile = from_props(parse_getprop((Path("tests/fixtures") / RECORDS[1].evidence).read_text()), serial="TEST")
        dashboard._detected([Detected("TEST", "android", profile)])
        QTest.qWait(30)
        assert find_item(card, "supportMatch").property("text") == "Reported model, brand and codename match"
        dashboard._detected([])
        QTest.qWait(30)
        assert find_item(card, "supportMatch").property("text") == "No identified device selected"
        assert "file:" not in capfd.readouterr().err
    finally:
        window.close()
        runtime.shutdown()
