# Connection diagnostics

Dashboard's Connection help opens My device even when nothing is identified. The page presents
state-specific guidance from the same read-only discovery used throughout Qt Quick. Refresh discovery
runs the existing ADB/fastboot listing and profile probes in a worker; it does not add USB commands.

Supported conditions include missing tools, no reported devices, explicit selection among multiple
phones, unauthorized or offline ADB, denied USB permissions, unsupported modes, limited sideload
identity, probe failures, subprocess timeouts and missing/unstartable executables. A successful empty
listing is distinct from failure. Known unavailable modes do not trigger per-device shell/getvar probes.
The discovery path never forwards subprocess argument lists, raw output or exception paths to QML.

The card also checks existing host-side USB setup indicators: the downloaded Google driver package on
Windows, Android udev rules on Linux, and normal macOS USB requirements. These are hints, not evidence
of an active driver binding or usable USB access. The user can explicitly install/reinstall Google
platform-tools via the existing backend. No elevated commands, system permission changes or driver
installation are performed by this page.

## Validation and limits

Tests use controlled transport responses to exercise actual discovery, error classification, redacted
failure handling, refresh recovery, host hints and the live QML refresh button in both themes. They do
not simulate a successful physical USB connection. No phone write or reboot is performed. Native
hardware, cable/USB enumeration, driver binding and permission verification remain to be tested on
real devices; the application does not claim to identify every OS-specific transport failure.
