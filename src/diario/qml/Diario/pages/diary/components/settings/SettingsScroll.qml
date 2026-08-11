pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import Diario

// How the diary looks, on the parchment opposite the one that says where to
// find things. Two edges, two subjects.
Parchment {
    id: root

    property bool open: false

    // What the tests reach for, and what the panel is: the wells on show.
    readonly property var swatchesShown: Preferences.swatches

    // What the tests reach for: the eight names down the left-hand column.
    // Typed rather than a bare `var`, so it crosses into Python as a list of
    // strings instead of an opaque handle a test has to unwrap.
    readonly property list<string> labelsShown: [
        Strings.text.light, Strings.text.hand, Strings.text.size,
        Strings.text.ink, Strings.text.parchment, Strings.text.edges,
        Strings.text.language, Strings.text.theDiary
    ]

    // The narrowest this scroll can be drawn and still hold every row: what
    // the layout says its widest row wants, plus the rod and the two margins
    // `Parchment` keeps off the sheet. Asked of the layout rather than written
    // down, the same way the label column is -- a sum written down goes stale
    // the first time a row gains a well or the diary is read in another
    // language.
    readonly property real minimumWidth: rows.implicitWidth + root.rollerSize
                                         + 2 * root.alongMargin

    // And the shortest, for the same reason and asked the same way. No rod in
    // this sum: lying down, the rods stand at the two ends of the roll and take
    // nothing off the height, so what the sheet keeps across the roll is the
    // two cross margins and nothing else.
    //
    // A floor, not a promise: a short window overrules it, and the rows roll
    // inside the sheet when it does.
    readonly property real minimumHeight: rows.implicitHeight + 2 * root.crossMargin

    // Raised for whoever can put a screen in front of the diary, which is not
    // this panel and not the page either: both end up answered by Main.qml.
    signal destroyRequested()
    signal passwordChangeRequested()

    horizontal: true

    // The rods here are inert, as on the search panel: on the diary page they
    // close and lock the diary, and one affordance must not mean two things.
    closable: false

    x: root.open ? root.parent.width - root.width : root.parent.width
    visible: root.x < root.parent.width

    Behavior on x {
        NumberAnimation { duration: 320; easing.type: Easing.OutQuad }
    }

    function toggle() {
        root.open = !root.open
    }

    function close() {
        root.open = false
    }

    function chooseMode(mode) {
        Preferences.mode = mode
    }

    function chooseEdges(torn) {
        Preferences.tornEdges = torn
    }

    // The rows roll when the sheet is too short to hold them, which since the
    // seventh row it is: six rows wanted 428 points of the 428 the sheet had at
    // the 480 `Main.qml` allows, seven wanted 478 of 432, and the diary's own
    // two words bring the eight to 597. A row that does not fit is not
    // truncated, it is painted straight across the rod, so what does not fit
    // rolls past instead.
    //
    // Clipped only while it is rolling, like the diary's own viewport: the pass
    // costs something, and a panel with room to spare has nothing to hide.
    //
    // Across as well as down, though sideways it should never happen: the width
    // floor is meant to keep the rows inside the sheet, and only a window
    // narrower than `Main.qml` allows can beat it. Improbable is not impossible,
    // and an unclipped overrun is rows painted over the rod.
    Flickable {
        id: sheet

        anchors.fill: parent
        contentWidth: rows.width
        contentHeight: rows.height
        clip: sheet.contentHeight > sheet.height
              || sheet.contentWidth > sheet.width
        boundsBehavior: Flickable.StopAtBounds

        // Two columns, so the controls of every row start on the same line
        // without anybody writing down how wide the labels are. It used to be
        // a measured constant -- 96, for "Pergaminho" in Tangerine bold 28 --
        // which held exactly as long as the diary spoke one language: a width
        // written down is a measurement of one language's glyphs, and there
        // are three of them now. A name wider than its column is painted
        // straight across the control beside it, and one narrower leaves a gap
        // nobody chose. The layout measures its own.
        GridLayout {
            id: rows

            // As wide and as tall as the rows want, and no more. Nothing in
            // here asks for spare width -- the rule below the language row
            // fills, but a layout this size has none to give it -- so a layout
            // handed the whole sheet instead would spread the spare width over
            // both columns and walk the controls away from the names it just
            // measured; and a filler row would stretch the same way down. What
            // is left over is the roll's, not the layout's.
            width: rows.implicitWidth
            height: rows.implicitHeight
            columns: 2
            columnSpacing: 12
            rowSpacing: 16

            RowLabel { text: Strings.text.light }

            Row {
                spacing: 14

                Pick {
                    label: Strings.text.lightMode
                    chosen: Preferences.mode === "light"

                    onChose: root.chooseMode("light")
                }

                Pick {
                    label: Strings.text.nightMode
                    chosen: Preferences.mode === "night"

                    onChose: root.chooseMode("night")
                }
            }

            RowLabel { text: Strings.text.hand }

            HandList {
                current: Preferences.hand

                onPicked: (handId) => Preferences.hand = handId
            }

            RowLabel { text: Strings.text.size }

            SizeStepper {
                value: Preferences.apparentFontSize
                minimum: Preferences.minApparentSize
                maximum: Preferences.maxApparentSize

                onPicked: (size) => Preferences.apparentFontSize = size
            }

            RowLabel { text: Strings.text.ink }

            SwatchRow {
                colors: Preferences.swatches.pen
                current: Preferences.penColor

                onPicked: (color) => Preferences.penColor = color
            }

            RowLabel { text: Strings.text.parchment }

            SwatchRow {
                colors: Preferences.swatches.paper
                current: Preferences.paperColor

                onPicked: (color) => Preferences.paperColor = color
            }

            RowLabel { text: Strings.text.edges }

            Row {
                spacing: 14

                Pick {
                    label: Strings.text.tornEdges
                    chosen: Preferences.tornEdges

                    onChose: root.chooseEdges(true)
                }

                Pick {
                    label: Strings.text.straightEdges
                    chosen: !Preferences.tornEdges

                    onChose: root.chooseEdges(false)
                }
            }

            RowLabel { text: Strings.text.language }

            LanguagePicker {
                // A marker of its own, not the password scroll's
                // `languagesShown`: two screens tagged the same way is a test
                // that passes by finding the wrong one.
                readonly property bool panelLanguagesShown: true
            }

            // The panel stops being about how the diary looks here. A rule
            // across both columns says so, because the two words below undo
            // the diary rather than dress it.
            Rectangle {
                color: Theme.inkFaint

                Layout.columnSpan: 2
                Layout.fillWidth: true
                Layout.topMargin: 6
                Layout.preferredHeight: 1
            }

            RowLabel { text: Strings.text.theDiary }

            Column {
                spacing: 6

                InkAction {
                    label: Strings.text.changePassword
                    description: Strings.text.changePassword

                    onActivated: root.passwordChangeRequested()
                }

                InkAction {
                    label: Strings.text.destroyDiary
                    description: Strings.text.destroyDiary

                    onActivated: root.destroyRequested()
                }
            }
        }
    }

    // A row's name, in the left-hand column.
    component RowLabel: Text {
        Layout.alignment: Qt.AlignTop
        textFormat: Text.PlainText
        font: Theme.subtitleFont
        color: Theme.ink
    }
}
