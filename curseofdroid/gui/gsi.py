"""Profile-bound TrebleDroid browsing over the shared catalog and download services."""
from __future__ import annotations

import copy
import json
from dataclasses import asdict

from PySide6.QtCore import Property, Signal, Slot

from ..catalog.gsi import gsi_fit, trebledroid_builds
from .catalog import Catalog, _CODENAME


class _GsiProvider:
    name = "TrebleDroid GSI"
    kind = "gsi"
    homepage = "https://github.com/TrebleDroid/treble_experimentations"


def browsing_blocker(profile):
    """Only browse the current planner's supported ABI/layout family; never imply bootability."""
    if profile is None or not _CODENAME.fullmatch(profile.codename):
        return "Choose an identified device with a known codename."
    if profile.treble != "yes":
        return "Confirmed Treble support is required."
    if profile.abi != "arm64-v8a":
        return "Confirmed arm64-v8a ABI is required by the current GSI planning workflow."
    if profile.ab not in {"yes", "no"} or (profile.ab == "no" and profile.system_as_root != "yes"):
        return "Confirmed A/B or A-only system-as-root layout is required."
    if profile.dynamic_partitions not in {"yes", "no"}:
        return "The dynamic partition layout is unknown. Refresh the device in an identifiable mode."
    return ""


class GsiCatalog(Catalog):
    profileChanged = Signal()

    def __init__(self, dashboard, fetch=None, parent=None):
        # Reuse the catalog's worker, filters, private Build snapshots and download signal.
        super().__init__("rom", dashboard, providers=[], fetch=fetch, parent=parent)
        self.kind = "gsi"
        self._providers = [_GsiProvider]

    def _profile(self):
        d = self.dashboard.selected_device()
        if (self.dashboard.busy or not d or d.problem or not d.profile or not d.serial
                or d.profile.serial != d.serial or d.mode not in {"android", "recovery"}
                or sum(item.serial == d.serial for item in self.dashboard._found) != 1):
            return None
        return d.profile

    def _identity(self):
        profile = self._profile()
        return json.dumps(asdict(profile), sort_keys=True) if profile else None

    @Property(str, notify=profileChanged)
    def browsingBlocker(self):
        return browsing_blocker(self._profile())

    @Property("QStringList", notify=profileChanged)
    def fitNotes(self):
        profile = self._profile()
        if profile is None or self.browsingBlocker:
            return []
        return list(gsi_fit(profile).reasons)

    @Slot()
    def _device_changed(self):
        super()._device_changed()
        self.profileChanged.emit()

    @Slot(str)
    def search(self, _codename):
        self.searchSelected()

    @Slot()
    def searchSelected(self):
        if self.busy:
            return
        if self.browsingBlocker:
            self.notice.emit(self.browsingBlocker)
            return
        profile = copy.deepcopy(self._profile())

        class ProfileProvider(_GsiProvider):
            def __init__(self, fetch):
                self.fetch = fetch

            def builds(self, _codename):
                return trebledroid_builds(profile, fetch=lambda url: json.loads(self.fetch(url)))

        self._providers = [ProfileProvider]
        self._search([profile.codename], self._identity())
