import QtQuick
import QtQuick.Layouts

InfoCard {
    id: card
    objectName: "supportProfiles"
    readonly property var profiles: backend.supportProfiles
    property int selectedProfile: 0
    readonly property var entry: profiles[selectedProfile] || ({})
    readonly property var labels: ({"android_version": qsTr("Android version"), "abi": qsTr("CPU architecture"),
        "ab": qsTr("A/B slots"), "dynamic_partitions": qsTr("Dynamic partitions"), "virtual_ab": qsTr("Virtual A/B"),
        "system_as_root": qsTr("System-as-root"), "treble": qsTr("Treble"), "vndk_version": qsTr("VNDK version")})
    readonly property var matches: ({"not-selected": qsTr("No identified device selected"), "no-match": qsTr("Selected device does not match this record"),
        "conflict": qsTr("Codename overlaps, but model or brand differs"), "codename-only": qsTr("Codename matches; exact model not confirmed"),
        "model-match": qsTr("Reported model, brand and codename match")})
    function display(value) { return value === "yes" ? qsTr("Yes") : (value === "no" ? qsTr("No") : value && value !== "unknown" ? value : qsTr("Unknown")) }
    contentItem: ColumnLayout {
        spacing: 14
        UiText { text: qsTr("Device support profiles"); font.pixelSize: 19 * theme.scale; font.weight: Font.DemiBold; Layout.fillWidth: true }
        UiText { text: qsTr("Browse recorded parser evidence and compare it with your connected device. Sample values are not compatibility rules."); secondary: true; Layout.fillWidth: true }
        AppComboBox {
            objectName: "supportProfileSelector"
            Layout.fillWidth: true
            model: card.profiles
            textRole: "name"
            currentIndex: card.selectedProfile
            onActivated: card.selectedProfile = currentIndex
            Accessible.name: qsTr("Reference device profile")
        }
        UiText { objectName: "supportMatch"; text: card.matches[card.entry.match] || ""; color: theme.colors.warning; font.weight: Font.DemiBold; Layout.fillWidth: true }
        FieldRow { label: qsTr("Model identifiers"); value: card.entry.models || ""; Layout.fillWidth: true }
        FieldRow { label: qsTr("Codenames"); value: card.entry.codenames || ""; Layout.fillWidth: true }
        FieldRow { label: qsTr("Detection evidence"); value: qsTr("Parser fixture only"); Layout.fillWidth: true }
        FieldRow { label: qsTr("Planning support"); value: qsTr("Device-specific method not validated"); Layout.fillWidth: true }
        FieldRow { label: qsTr("Hardware tested"); value: qsTr("No installation test recorded"); Layout.fillWidth: true }
        UiText { text: qsTr("Recorded sample / current device"); font.weight: Font.DemiBold; Layout.fillWidth: true }
        Repeater {
            model: card.entry.properties || []
            FieldRow {
                required property var modelData
                Layout.fillWidth: true
                label: card.labels[modelData.field] || modelData.field
                value: card.display(modelData.sample) + " / " + card.display(modelData.actual)
                       + (modelData.comparison === "different" ? qsTr(" · differs") : "")
            }
        }
        UiText { text: card.entry.notes || ""; secondary: true; Layout.fillWidth: true }
        UiText { text: qsTr("Evidence file: ") + (card.entry.fixture || ""); secondary: true; font.pixelSize: 11 * theme.scale; Layout.fillWidth: true; wrapMode: Text.WrapAnywhere }
    }
}
