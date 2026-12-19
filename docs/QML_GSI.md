# QML GSI library

The GSI library uses the existing TrebleDroid release parser, Catalog worker/filter infrastructure,
and persistent DownloadManager. It only searches for the current identified device in Android or
recovery mode. A unique matching device serial, known codename, confirmed Treble, arm64-v8a ABI,
A/B or A-only system-as-root layout and known dynamic partition status are required for browsing.
These are conservative browsing prerequisites for the existing planner's supported family, not a
bootability verdict. An unlocked bootloader is still required for actual planning; locked devices
can research images. The existing backend reports unlock and old-vendor caveats.

Click Find GSI builds to query the existing release source. Matching compressed images are filtered
by ABI, and the existing catalog text/date/project filters and build details can be used. The shared
Downloads queue receives the selected compressed artifact. TrebleDroid results currently contain
published size, not a publisher checksum. Changing a relevant device profile or losing the selected
identity clears results and invalidates pending worker delivery. Closing waits for active GSI catalog
requests using the same shell guard as the ROM/recovery catalogs; cancel waits for the current read.

Local image plan opens the existing GSI preview. Compressed downloads must be unpacked separately
and matched to an independently reviewed manifest for the raw image. This stage does not unpack
images, derive a SHA-256 reference from the downloaded bytes, modify a device or launch installation.
The existing full artifact and target validation remains mandatory. No device-specific compatibility
or hardware certification is claimed.

Tests use controlled release JSON and actual queue bytes, profile changes, unsupported properties,
late worker delivery, QML search/download/plan events and rendering in both themes. Real publisher
availability and actual phone bootability are separate integration/hardware checks.
