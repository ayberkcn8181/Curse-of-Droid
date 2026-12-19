"""Small, evidence-based device reference registry. Never supplies execution authorization."""
from __future__ import annotations

from dataclasses import dataclass

from .profile import DeviceProfile


@dataclass(frozen=True)
class SupportRecord:
    key: str
    name: str
    brands: tuple[str, ...]
    models: tuple[str, ...]
    codenames: tuple[str, ...]
    evidence: str
    observed: tuple[tuple[str, str], ...]
    notes: str


# Values describe the repository's specific recorded samples, not every retail/firmware variant.
RECORDS = (
    SupportRecord("huawei-atu-l21", "Huawei ATU-L21", ("huawei",), ("atu-l21",), ("atu_l21",),
                  "huawei_atu_l21_lineage17_getprop.txt",
                  (("android_version", "10"), ("abi", "arm64-v8a"), ("ab", "no"),
                   ("system_as_root", "no"), ("treble", "yes"), ("vndk_version", "26")),
                  "A-only sample with an Android 10 ROM and older vendor. The current GSI planner requires system-as-root. Exact firmware and recovery instructions remain unverified."),
    SupportRecord("oppo-cph2801", "OPPO CPH2801", ("oppo",), ("cph2801",), ("op628fl1", "cph2801tr"),
                  "oppo_cph2801_android16_getprop.txt",
                  (("android_version", "16"), ("abi", "arm64-v8a"), ("ab", "yes"),
                   ("dynamic_partitions", "yes"), ("virtual_ab", "yes"), ("treble", "yes")),
                  "Android 16 sample reported virtual A/B and dynamic partitions. Its bootloader was reported locked; no supported device-specific unlock or install route is established."),
    SupportRecord("pixel-oriole", "Pixel family (oriole)", ("google",), ("pixel 6",), ("oriole",),
                  "pixel_ab_dynamic_getvar.txt",
                  (("ab", "yes"), ("dynamic_partitions", "yes")),
                  "Fastboot sample reports product oriole and a super partition. Exact retail variant, firmware and recovery procedure remain unverified."),
)


def match_record(record: SupportRecord, profile: DeviceProfile | None) -> str:
    if profile is None:
        return "not-selected"
    names = {name.strip().casefold() for name in profile.codenames}
    if not names.intersection(record.codenames):
        return "no-match"
    brands = {profile.brand.strip().casefold(), profile.manufacturer.strip().casefold()} - {""}
    model = profile.model.strip().casefold()
    if (brands and not brands.intersection(record.brands)) or (model and model not in record.models):
        return "conflict"
    if model in record.models and brands.intersection(record.brands):
        return "model-match"
    return "codename-only"


def reference_rows(profile: DeviceProfile | None = None) -> list[dict]:
    rows = []
    for record in RECORDS:
        match = match_record(record, profile)
        compare = profile is not None and match in {"model-match", "codename-only"}
        properties = []
        for field, expected in record.observed:
            current = getattr(profile, field) if compare else ""
            verdict = "unknown" if not current or current == "unknown" else ("same" if current == expected else "different")
            properties.append(dict(field=field, sample=expected, actual=current, comparison=verdict))
        rows.append(dict(key=record.key, name=record.name, models=", ".join(record.models),
                         codenames=", ".join(record.codenames), fixture=record.evidence,
                         match=match, properties=properties, notes=record.notes))
    return rows
