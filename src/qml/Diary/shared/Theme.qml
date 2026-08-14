pragma Singleton

import QtQuick
import Diary

// The scroll's palette and lettering in one place. The colours are no longer
// written here: they are derived from the paper and the pen someone chose
// (see theme.py), and this file is the vocabulary the screens read them by.
QtObject {
    id: root

    // Where the images are. Resolved here, once: assets/ sits beside the QML
    // module rather than inside it (Python loads the fonts from there), and
    // without this every file would carry its own count of "..".
    readonly property url assets: Qt.resolvedUrl("../../../assets/")

    readonly property string handFont: Preferences.handFamily

    readonly property color ink: Preferences.palette.ink
    readonly property color inkMuted: Preferences.palette.inkMuted
    readonly property color inkFaint: Preferences.palette.inkFaint
    readonly property color rollLine: Preferences.palette.rollLine
    readonly property color gold: Preferences.palette.gold
    readonly property color roll: Preferences.palette.roll
    readonly property color paper: Preferences.palette.paper
    readonly property color selection: Preferences.palette.selection
    readonly property color danger: Preferences.palette.danger
    readonly property color handwriting: Preferences.palette.handwriting

    readonly property color desk: Preferences.palette.desk
    readonly property color deskTint: Preferences.palette.deskTint
    readonly property color scrim: Preferences.palette.scrim
    readonly property color fieldFill: Preferences.palette.fieldFill
    readonly property color castShadow: Preferences.palette.castShadow

    // Interface lettering, in the system's font: not the diary's hand, and so
    // not scaled by it.
    readonly property int fieldSize: 18
    readonly property int toastSize: 14
    readonly property int noticeSize: 13
    readonly property int fineSize: 12

    // Written by hand, and therefore in the hand's own units. The numbers were
    // chosen for Tangerine; another hand at the same number would tower.
    readonly property real handScale: Preferences.handPixelSize
                                      / Math.max(1, Preferences.fontSize)
    readonly property int titleSize: Math.round(44 * root.handScale)
    readonly property int subtitleSize: Math.round(28 * root.handScale)
    readonly property int glyphSize: 42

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
