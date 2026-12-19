"""Download selection carries catalog evidence into the existing read-only planner."""
import hashlib
import json
import zipfile

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QSettings, Qt
from PySide6.QtTest import QSignalSpy, QTest

from curseofdroid.gui.app import Runtime
from curseofdroid.gui.dashboard import Dashboard
from curseofdroid.gui.downloads import DownloadManager
from curseofdroid.gui.theme import ThemeManager
from test_qml_downloads import build, find_item, manager, wait
from test_qml_installation import device
from test_downloads import Response, respond, URL


def queue_file(app, manager, monkeypatch, tmp_path, kind="rom", **changes):
    filename = "rom.zip" if kind == "rom" else "recovery.img"
    path = tmp_path / filename
    if kind == "rom":
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("payload.bin", b"controlled OTA")
            archive.writestr("META-INF/com/android/metadata", "pre-device=lavender\n")
    else:
        path.write_bytes(b"controlled recovery")
    body = path.read_bytes()
    source = build(filename)
    source.kind, source.codename = kind, "lavender"
    source.main.size = len(body)
    source.main.hashes = {"sha256": hashlib.sha256(body).hexdigest()}
    for key, value in changes.items():
        setattr(source.main, key, value)
    respond(monkeypatch, Response(body, Content_Length=str(len(body))))
    manager.enqueue(source)
    wait(app, lambda: not manager.busy)
    item = manager._items[-1]
    assert item["state"] == "complete"
    return item["id"], manager._path(item)


@pytest.fixture
def runtime(app, manager, tmp_path, monkeypatch):
    def forbidden(*args, **kwargs): pytest.fail("Preview attempted a physical device operation")
    monkeypatch.setattr("curseofdroid.transport.base.Tool.run", forbidden)
    monkeypatch.setattr("curseofdroid.flash.executor.Executor.run", forbidden)
    dashboard = Dashboard()
    dashboard._detected([device()])
    theme = ThemeManager(QSettings(str(tmp_path / "prefs.ini"), QSettings.IniFormat))
    theme.setAnimations(False)
    controller = Runtime(app, theme, dashboard, auto_discover=False, downloads=manager)
    yield controller
    controller.installation.cancel()
    wait(app, lambda: not controller.installation.busy)
    controller.engine.rootObjects()[0].close()
    controller.shutdown()


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_download_button_imports_and_real_preview_rechecks(app, manager, runtime, tmp_path, monkeypatch, artifact_manifest, mode, capfd):
    identifier, path = queue_file(app, manager, monkeypatch, tmp_path)
    window = runtime.engine.rootObjects()[0]
    runtime.theme.setMode(mode)
    window.setProperty("currentPage", "downloads")
    window.resize(1260, 900)
    QTest.qWait(50)
    button = find_item(window.contentItem(), "plan-" + identifier)
    assert button and button.isVisible()
    QTest.mouseClick(window, Qt.LeftButton, Qt.NoModifier, button.mapToScene(button.boundingRect().center()).toPoint())
    preview = runtime.installation
    assert window.property("currentPage") == "install"
    assert preview.paths["main"] == str(path) and preview.state == "draft"
    assert preview.downloadSources[0]["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    # Import is neither verification nor automatic generation of a trusted reference.
    assert not path.with_name(path.name + ".manifest.json").exists()
    preview.verify()
    wait(app, lambda: not preview.busy)
    assert preview.state == "error" and not preview.steps
    artifact_manifest(path)
    preview.verify()
    wait(app, lambda: not preview.busy)
    assert preview.state == "complete" and preview.blockers
    assert "file:" not in capfd.readouterr().err
    # Reimport deliberately invalidates the existing verdict.
    manager.preparePlan(identifier)
    assert preview.state == "draft" and not preview.planText
    preview.setPath("main", "")
    assert not preview.downloadSources


def test_recovery_import_keeps_rom_and_source_evidence(app, manager, runtime, tmp_path, monkeypatch, artifact_manifest):
    rom_id, rom = queue_file(app, manager, monkeypatch, tmp_path)
    recovery_id, recovery = queue_file(app, manager, monkeypatch, tmp_path, "recovery")
    manager.preparePlan(rom_id)
    manager.preparePlan(recovery_id)
    preview = runtime.installation
    assert preview.paths == {"main": str(rom), "recovery": str(recovery), "addon": ""}
    assert {s["role"] for s in preview.downloadSources} == {"main", "recovery"}
    artifact_manifest(rom)
    artifact_manifest(recovery, "recovery")
    preview.verify()
    wait(app, lambda: not preview.busy)
    assert preview.state == "complete" and {f["kind"] for f in preview.files} == {"rom", "recovery"}
    preview.setKind("gsi")
    assert not preview.downloadSources and not any(preview.paths.values())


@pytest.mark.parametrize("change", ["tampered", "wrong-target", "conflicting-reference"])
def test_catalog_evidence_cannot_be_overridden_by_matching_local_reference(app, manager, runtime, tmp_path, monkeypatch, artifact_manifest, change):
    identifier, path = queue_file(app, manager, monkeypatch, tmp_path)
    if change == "wrong-target":
        runtime.dashboard._detected([device(codenames=["oriole"])])
    manager.preparePlan(identifier)
    if change == "tampered":
        body = path.read_bytes()
        # Rebuild the ZIP with valid CRCs and different bytes of the same length.
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("payload.bin", b"different OTA!")
            archive.writestr("META-INF/com/android/metadata", "pre-device=lavender\n")
        assert len(path.read_bytes()) == len(body)
    data = artifact_manifest(path, devices=["oriole"] if change == "wrong-target" else ["lavender"])
    if change == "conflicting-reference":
        data["sha256"] = "0" * 64
        path.with_name(path.name + ".manifest.json").write_text(json.dumps(data))
    preview = runtime.installation
    preview.verify()
    wait(app, lambda: not preview.busy)
    assert preview.state == "error" and not preview.files and not preview.planText
    expected = "Catalog download target" if change == "wrong-target" else "conflicts with catalog"
    assert expected in preview.message


def test_ineligible_restore_and_missing_file_never_emit_plan(app, manager, tmp_path, monkeypatch):
    identifier, path = queue_file(app, manager, monkeypatch, tmp_path)
    spy = QSignalSpy(manager.planRequested)
    manager.preparePlan("arbitrary-path")
    assert spy.count() == 0
    manager.close()
    restored = DownloadManager()
    try:
        restored_spy = QSignalSpy(restored.planRequested)
        assert not restored.rows[0]["canPlan"]
        restored.preparePlan(identifier)
        assert restored_spy.count() == 0
        restored.recheck(identifier)
        wait(app, lambda: not restored.busy)
        assert restored.rows[0]["canPlan"]
        path.unlink()
        restored.preparePlan(identifier)
        assert restored_spy.count() == 0 and restored.rows[0]["state"] == "needs-check"
    finally:
        restored.close()


def test_no_checksum_import_stays_explicit_and_private_headers_are_not_exposed(app, manager, runtime, tmp_path, monkeypatch, artifact_manifest):
    identifier, path = queue_file(app, manager, monkeypatch, tmp_path, hashes={}, size=None,
                                  url=URL + "?private-query=value", headers={"Referer": URL + ".html"})
    manager.preparePlan(identifier)
    preview = runtime.installation
    source = preview.downloadSources[0]
    assert source["sha256"] == "" and "no publisher checksum" in source["integrity"]
    assert source["url"] == URL and "private-query" not in str(source) and "headers" not in source
    artifact_manifest(path)
    preview.verify()
    wait(app, lambda: not preview.busy)
    assert preview.state == "complete"
