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

    // The narrowest this scroll can be drawn and still hold every row: what
    // the layout says its widest row wants, plus the rod and the two margins
    // `Parchment` keeps off the sheet. Asked of the layout rather than written
    // down the way the label column's 96 is -- that one is one glyph run and
    // this is the sum of six rows, and a sum written down goes stale the
    // first time a row gains a well.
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

    // The rows roll when the sheet is too short to hold them, which today it
    // never quite is: at the 480 `Main.qml` allows, the floor makes the panel
    // 476 tall and the six rows want exactly the 428 that leaves them. Four
    // points of daylight is not a design -- a row that does not fit is not
    // truncated, it is painted straight across the rod -- so this is where the
    // seventh setting goes instead of over the edge.
    //
    // Clipped only while it is rolling, like the diary's own viewport: the pass
    // costs something, and a panel with room to spare has nothing to hide.
    Flickable {
        id: sheet

        anchors.fill: parent
        contentWidth: rows.width
        contentHeight: rows.height
        clip: sheet.contentHeight > sheet.height
        boundsBehavior: Flickable.StopAtBounds

        // No filler row under these: the column is exactly as tall as its rows,
        // so what is left over is the roll's, not a stretch inside the layout.
        ColumnLayout {
            id: rows

            width: sheet.width
            height: rows.implicitHeight
            spacing: 16

            SettingRow {
                label: "Luz"

                Row {
                    spacing: 14

                    Pick {
                        label: "Claro"
                        chosen: Preferences.mode === "light"

                        onChose: root.chooseMode("light")
                    }

                    Pick {
                        label: "Noturno"
                        chosen: Preferences.mode === "night"

                        onChose: root.chooseMode("night")
                    }
                }
            }

            SettingRow {
                label: "Mão"

                HandList {
                    current: Preferences.hand

                    onPicked: (handId) => Preferences.hand = handId
                }
            }

            SettingRow {
                label: "Tamanho"

                SizeStepper {
                    value: Preferences.apparentFontSize
                    minimum: Preferences.minApparentSize
                    maximum: Preferences.maxApparentSize

                    onPicked: (size) => Preferences.apparentFontSize = size
                }
            }

            SettingRow {
                label: "Tinta"

                SwatchRow {
                    colors: Preferences.swatches.pen
                    current: Preferences.penColor

                    onPicked: (color) => Preferences.penColor = color
                }
            }

            SettingRow {
                label: "Pergaminho"

                SwatchRow {
                    colors: Preferences.swatches.paper
                    current: Preferences.paperColor

                    onPicked: (color) => Preferences.paperColor = color
                }
            }

            SettingRow {
                label: "Bordas"

                Row {
                    spacing: 14

                    Pick {
                        label: "Recortadas"
                        chosen: Preferences.tornEdges

                        onChose: root.chooseEdges(true)
                    }

                    Pick {
                        label: "Retas"
                        chosen: !Preferences.tornEdges

                        onChose: root.chooseEdges(false)
                    }
                }
            }
        }
    }

    // A label and whatever it names, side by side.
    component SettingRow: RowLayout {
        id: settingRow

        required property string label
        default property alias control: holder.data

        Layout.fillWidth: true
        spacing: 12

        Text {
            Layout.alignment: Qt.AlignTop

            // Measured, not chosen: in Tangerine bold at 28 the longest of the
            // five, "Pergaminho", is 94.2 points wide. The column is the same
            // for every row so the controls start on one line -- which is also
            // why it is a constant and not the widest label's own width.
            Layout.preferredWidth: 96
            text: settingRow.label
            textFormat: Text.PlainText
            font: Theme.subtitleFont
            color: Theme.ink
        }

        Item {
            id: holder

            Layout.fillWidth: true

            // Both, not just the height: a layout never told how wide the
            // control wants to be cannot know when it is squeezing one.
            implicitWidth: holder.children.length > 0
                           ? holder.children[0].implicitWidth : 0
            implicitHeight: holder.children.length > 0
                            ? holder.children[0].implicitHeight : 0
        }
    }

    // One of a pair of named choices, underlined while it is the one in force.
    // A choice, not a view: it looks like the search panel's tabs and
    // deliberately is not one -- Accessible.RadioButton against PageTab.
    //
    // What it stands for is the caller's business, which is what lets the light
    // and the edges -- a string on one side, a flag on the other -- be offered
    // by the same control instead of by two that drift apart.
    component Pick: Column {
        id: pick

        required property string label
        required property bool chosen

        signal chose()

        spacing: 3

        Accessible.role: Accessible.RadioButton
        Accessible.name: pick.label
        Accessible.checked: pick.chosen
        Accessible.onPressAction: pick.chose()

        Text {
            text: pick.label
            textFormat: Text.PlainText
            font: Theme.subtitleFont
            color: Theme.ink
            opacity: pick.chosen ? 1 : (pickHover.hovered ? 0.8 : 0.5)

            Behavior on opacity { NumberAnimation { duration: 120 } }
        }

        Rectangle {
            width: parent.width
            height: 1
            color: Theme.ink
            opacity: pick.chosen ? 0.8 : 0
        }

        HoverHandler { id: pickHover; cursorShape: Qt.PointingHandCursor }
        TapHandler { onTapped: pick.chose() }
    }
}
