import QtQuick
import QtQuick.Layouts

InfoCard {
    id: card
    objectName: "connectionDiagnostics"
    readonly property string code: backend.diagnosticCode
    readonly property var guidance: ({
        "idle": [qsTr("Discovery has not run"), qsTr("Connect your device with a data-capable USB cable, then refresh discovery.")],
        "missing": [qsTr("Platform-tools missing"), qsTr("Install Google platform-tools using the button below, then reconnect and refresh.")],
        "working": [qsTr("Checking connection"), qsTr("Wait for the current read-only discovery or tool installation to finish.")],
        "disconnected": [qsTr("No devices reported"), qsTr("Try a data-capable cable and another USB port. Unlock the screen, enable USB debugging and refresh. If using the bootloader, check the host USB access guidance below.")],
        "selection": [qsTr("Multiple devices detected"), qsTr("Select your intended device above before reviewing its connection or installation plan.")],
        "unauthorized": [qsTr("ADB authorization needed"), qsTr("Unlock the intended phone and accept its USB debugging authorization prompt if you trust this computer. Then refresh.")],
        "offline": [qsTr("Device offline"), qsTr("Reconnect the cable, unlock the phone and wait for Android or recovery to finish starting. Then refresh.")],
        "permission": [qsTr("USB or executable access denied"), qsTr("Check operating system USB permissions, drivers and executable access. Use the host guidance below, then refresh.")],
        "unsupported": [qsTr("Unsupported connection mode"), qsTr("The device did not report a supported ADB or fastboot mode. Consult its official connection instructions and refresh when ready.")],
        "sideload": [qsTr("Recovery sideload has limited identity"), qsTr("Sideload mode does not provide full device properties. Return manually to an identifiable Android or recovery mode before preparing an installation plan.")],
        "timeout": [qsTr("Discovery timed out"), qsTr("Check the cable, USB port and phone state. Wait for the device to finish starting before retrying.")],
        "tool-missing": [qsTr("Executable missing"), qsTr("Check that adb and fastboot are still installed, or reinstall platform-tools.")],
        "tool-error": [qsTr("Platform-tools operation failed"), qsTr("Check executable permissions, installation files, available disk space and network access for tool downloads.")],
        "probe-failed": [qsTr("Device probe failed"), qsTr("Review the reported error, verify USB authorization and reconnect. A failed probe does not mean there are no devices.")],
        "connected": [qsTr("Device reported by discovery"), qsTr("Review the identity below. Discovery is a snapshot and does not certify installation compatibility.")]
    })
    readonly property var advice: guidance[code] || guidance["probe-failed"]
    readonly property var hostGuidance: ({
        "windows-package": qsTr("Google USB driver files are present. This does not confirm that Windows has bound the correct driver; check Device Manager and the phone manufacturer's driver instructions."),
        "windows-missing": qsTr("Check Device Manager and the official driver for your phone. The Google USB driver package was not found in the app data folder."),
        "linux-rules": qsTr("Android udev rule files were found. Check that your session has access to the device; rule presence alone does not prove permission."),
        "linux-missing": qsTr("Android udev rule files were not found in the checked directories. Consult your distribution's Android USB/udev setup instructions."),
        "macos": qsTr("macOS normally needs no additional Android USB driver. Check the cable, port and any accessory authorization prompt.")
    })
    padding: 18
    contentItem: ColumnLayout {
        spacing: 10
        UiText { text: qsTr("Connection diagnostics"); font.pixelSize: 19 * theme.scale; font.weight: Font.DemiBold; Layout.fillWidth: true }
        UiText { text: card.advice[0]; color: card.code === "connected" ? theme.colors.success : theme.colors.warning; font.weight: Font.DemiBold; Layout.fillWidth: true }
        UiText { objectName: "connectionAdvice"; text: card.advice[1]; Layout.fillWidth: true }
        UiText { visible: !!backend.error; text: backend.error; color: theme.colors.warning; font.pixelSize: 12 * theme.scale; Layout.fillWidth: true }
        FieldRow { label: qsTr("Platform-tools"); value: backend.toolsReady ? backend.toolsSource : qsTr("Missing"); Layout.fillWidth: true }
        UiText { text: card.hostGuidance[backend.driverHint] || qsTr("Host USB setup was not determined."); secondary: true; Layout.fillWidth: true; font.pixelSize: 12 * theme.scale }
        Flow {
            Layout.fillWidth: true
            spacing: 8
            AppButton { objectName: "diagnosticRefresh"; text: qsTr("Refresh discovery"); iconName: "refresh"; enabled: !backend.busy; kind: "primary"; onClicked: backend.refresh() }
            AppButton { objectName: "diagnosticInstallTools"; visible: !backend.toolsReady || ["tool-missing", "tool-error"].indexOf(card.code) >= 0; text: qsTr("Install platform-tools"); enabled: !backend.busy; onClicked: backend.installTools() }
        }
        UiText { text: qsTr("These checks do not install USB drivers, change system permissions or send write commands to your device."); secondary: true; font.pixelSize: 11 * theme.scale; Layout.fillWidth: true }
    }
}
