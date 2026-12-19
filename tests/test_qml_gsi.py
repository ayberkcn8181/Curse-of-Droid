"""Profile-constrained GSI catalog uses the shared backend and download queue."""
import json
import threading

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QSettings, Qt
from PySide6.QtTest import QSignalSpy, QTest

from curseofdroid.catalog.gsi import RELEASES
from curseofdroid.gui.app import Runtime
from curseofdroid.gui.dashboard import Dashboard
from curseofdroid.gui.gsi import GsiCatalog, browsing_blocker
from curseofdroid.gui.theme import ThemeManager
from test_qml_installation import device
from test_qml_downloads import find_item, manager, wait
from test_downloads import BODY, Response, respond, URL


def releases(url):
    assert url == RELEASES
    return json.dumps([dict(tag_name="test-release", published_at="2026-10-01T00:00:00Z", html_url="https://github.com/TrebleDroid/treble_experimentations/releases/tag/test-release", assets=[
        dict(name="system-td-arm64-vanilla.img.xz", browser_download_url=URL, size=len(BODY)),
        dict(name="system-td-arm64-gapps.img.xz", browser_download_url=URL + "?flavour=gapps", size=len(BODY)),
        dict(name="system-td-arm32_binder64-vanilla.img.xz", browser_download_url=URL, size=len(BODY))])])


@pytest.fixture
def dashboard(app):
    model = Dashboard()
    model._detected([device()])
    return model


@pytest.mark.parametrize("changes", [dict(treble="unknown"), dict(treble="no"), dict(abi="armeabi-v7a"), dict(ab="unknown"), dict(ab="no", system_as_root="unknown"), dict(dynamic_partitions="unknown")])
def test_unknown_or_unsupported_layout_never_queries_provider(app, dashboard, changes):
    dashboard._detected([device(**changes)])
    catalog = GsiCatalog(dashboard, fetch=lambda _: pytest.fail("Unsupported profile started network request"))
    assert catalog.browsingBlocker
    catalog.searchSelected()
    assert not catalog.busy and not catalog.rows


def test_gsi_uses_profile_and_filters_only_matching_releases(app, dashboard):
    catalog = GsiCatalog(dashboard, fetch=releases)
    assert not catalog.browsingBlocker
    # Arbitrary codename cannot replace the selected profile.
    catalog.search("other-phone")
    wait(app, lambda: not catalog.busy)
    assert catalog.state == "ready" and catalog.totalCount == 2 and catalog.query == "lavender"
    assert all(r["kind"] == "gsi" and "arm64" in r["filename"] and not r["hashes"] for r in catalog.rows)
    catalog.setFilters("vanilla", "", "", "", "newest")
    assert len(catalog.rows) == 1
    catalog.select(catalog.rows[0]["id"])
    spy = QSignalSpy(catalog.downloadRequested)
    dashboard._found[0].profile.abi = "armeabi-v7a"
    dashboard.changed.emit()
    assert catalog.state == "invalidated" and not catalog.rows and not catalog.selected
    catalog.queueSelected()
    assert spy.count() == 0


def test_device_change_during_provider_fetch_cannot_publish_stale_results(app, dashboard):
    entered, release = threading.Event(), threading.Event()
    def fetch(url):
        entered.set()
        release.wait(3)
        return releases(url)
    catalog = GsiCatalog(dashboard, fetch=fetch)
    catalog.searchSelected()
    wait(app, entered.is_set)
    try:
        dashboard._detected([])
        assert not catalog.rows and catalog.state == "invalidated"
    finally:
        release.set()
        wait(app, lambda: not catalog.busy)
    assert catalog.state == "invalidated" and not catalog.rows


@pytest.mark.parametrize("mode", ["dark", "light"])
def test_qml_gsi_search_download_and_local_plan(app, dashboard, manager, tmp_path, monkeypatch, mode, capfd):
    catalog = GsiCatalog(dashboard, fetch=releases)
    theme = ThemeManager(QSettings(str(tmp_path / "prefs.ini"), QSettings.IniFormat))
    theme.setMode(mode)
    theme.setAnimations(False)
    runtime = Runtime(app, theme, dashboard, auto_discover=False, downloads=manager, gsi_catalog=catalog)
    window = runtime.engine.rootObjects()[0]
    def click(name):
        QTest.qWait(30)
        button = find_item(window.contentItem(), name)
        assert button and button.isVisible() and button.isEnabled(), name
        QTest.mouseClick(window, Qt.LeftButton, Qt.NoModifier, button.mapToScene(button.boundingRect().center()).toPoint())
    try:
        window.setProperty("currentPage", "gsi")
        window.resize(1260, 900)
        click("searchGsi")
        wait(app, lambda: not catalog.busy)
        assert catalog.totalCount == 2
        click("build-details-" + str(catalog.rows[0]["id"]))
        respond(monkeypatch, Response(Content_Length=str(len(BODY))))
        click("queueSelectedDownload")
        wait(app, lambda: not manager.busy and manager.completedCount == 1)
        assert window.property("currentPage") == "downloads"
        assert manager.rows[0]["filename"].endswith(".img.xz") and "no publisher checksum" in manager.rows[0]["integrity"]
        window.setProperty("currentPage", "gsi")
        click("openGsiPlan")
        assert window.property("currentPage") == "install" and runtime.installation.kind == "gsi"
        assert not runtime.installation.paths["main"] and not runtime.installation.busy
        for size in [(1260,900), (920,680)]:
            window.setProperty("currentPage", "gsi")
            window.resize(*size)
            QTest.qWait(30)
            assert not window.grabWindow().isNull()
        assert "file:" not in capfd.readouterr().err
    finally:
        wait(app, lambda: not catalog.busy and not manager.busy)
        window.close()
        runtime.shutdown()
