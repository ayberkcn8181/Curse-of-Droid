# Device support

Detection support is not installation support. The code parses ADB properties and fastboot variables;
fixtures describe Huawei ATU-L21 (A-only), OPPO CPH2801 (virtual A/B) and Pixel partition variables.
These fixtures do not certify flashing on those devices. No real device was attached for this audit.

Automated vendor unlock plans exist for Google, OnePlus, Nothing and Motorola; Xiaomi/Samsung/Sony
have guided procedures, and unsupported official methods are reported. Device/region/firmware-specific
eligibility still must be checked with the vendor. Huawei/OPPO profiles can report an already unlocked
bootloader without claiming a supported official unlock route.

ROM/recovery/GSI discovery is informational until exact device variant, firmware, artifact provenance,
partition layout and documented installation method are verified.

## QML reference profiles

My device now includes a browsable reference registry even when no phone is connected. The initial
three references correspond directly to the checked-in parser fixtures. Each record carries model and
codename identifiers, observed software/partition properties, caveats and the evidence filename.
The live selected device is compared without filling in any missing properties or changing its profile.
Shared platform-like aliases are not sufficient evidence of a match. Brand/model disagreement is
shown separately from codename-only recognition; reported firmware differences and unknowns remain visible.

All three entries have parser-fixture evidence only. Device-specific planning methods and physical
installation tests are explicitly unvalidated. A matching reference cannot authorize flashing, unlock
a device or replace runtime preflight. Further records should include exact variant/firmware provenance,
reviewed official procedure links and recorded hardware validation before claiming installation support.
The registry is intentionally a small, versioned Python data set; no unreviewed remote data modifies
planning behavior. The existing catalog and installation validators remain independent.
