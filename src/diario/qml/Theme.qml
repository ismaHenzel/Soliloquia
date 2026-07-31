pragma Singleton

import QtQuick

// The scroll's palette and lettering in one place: sepia ink on aged paper,
// gold for the furniture. Every value here was previously repeated across the
// screens.
QtObject {
    id: root

    readonly property string handFont: "Tangerine"

    readonly property color ink: "#3a2418"
    readonly property color inkMuted: "#5e4726"
    readonly property color inkFaint: "#803a2418"
    readonly property color rollLine: "#663a2418"
    readonly property color gold: "#c9a96b"
    readonly property color roll: "#c2a163"
    readonly property color paper: "#f0e2c4"
    readonly property color selection: "#805e4726"
    readonly property color danger: "#7a1f1f"

    // Handwriting is true black: the parchment shader already warms it.
    readonly property color handwriting: "#000000"

    readonly property color desk: "#241a10"
    readonly property color deskTint: "#1a1206"
    readonly property color scrim: "#000000"
    readonly property color fieldFill: "#30ffffff"
    readonly property color castShadow: "#33000000"

    readonly property int titleSize: 44
    readonly property int subtitleSize: 28
    readonly property int glyphSize: 42
    readonly property int fieldSize: 18
    readonly property int toastSize: 14
    readonly property int noticeSize: 13
    readonly property int fineSize: 12

    readonly property font titleFont: Qt.font({
        family: root.handFont, bold: true, pixelSize: root.titleSize
    })
    readonly property font subtitleFont: Qt.font({
        family: root.handFont, bold: true, pixelSize: root.subtitleSize
    })

    // The diary's own hand, at whatever size the reader has zoomed to.
    function handwritingFont(pixelSize: int): font {
        return Qt.font({
            family: root.handFont, bold: true, pixelSize: pixelSize
        })
    }
}
