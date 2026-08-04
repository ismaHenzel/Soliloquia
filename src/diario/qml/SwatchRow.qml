pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic
import Diario

// The wells, and a field for the person who wants an exact tone. The wells are
// discs rather than words on purpose: whatever someone does to the ink, they
// stay visible, and one of them is always the way back.
Column {
    id: root

    required property var colors
    required property string current

    signal picked(string color)

    spacing: 8

    Row {
        spacing: 10

        Repeater {
            model: root.colors

            Item {
                id: well

                required property string modelData

                readonly property bool chosen: well.modelData === root.current

                width: 26
                height: 26

                Accessible.role: Accessible.RadioButton
                Accessible.name: Strings.text.colorNamed + " " + well.modelData
                Accessible.checked: well.chosen
                Accessible.onPressAction: root.picked(well.modelData)

                Rectangle {
                    anchors.fill: parent
                    radius: width / 2
                    color: well.modelData
                    border.color: Theme.ink
                    border.width: well.chosen ? 2 : 1
                    opacity: well.chosen || hover.hovered ? 1 : 0.75

                    Behavior on opacity { NumberAnimation { duration: 120 } }
                }

                HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
                TapHandler { onTapped: root.picked(well.modelData) }
            }
        }
    }

    TextField {
        id: field

        width: 110
        horizontalAlignment: TextInput.AlignHCenter
        font.pixelSize: Theme.noticeSize
        color: Theme.ink
        placeholderText: "#rrggbb"

        // Intermediate input is allowed while typing; `editingFinished` waits
        // for the whole colour, so the page does not flicker letter by letter.
        validator: RegularExpressionValidator {
            regularExpression: /#?[0-9A-Fa-f]{6}/
        }

        background: Rectangle {
            color: Theme.fieldFill
            border.color: Theme.inkFaint
            border.width: 1
            radius: 4
        }

        Accessible.name: Strings.text.exactColor

        onEditingFinished: root.picked(
            field.text.startsWith("#") ? field.text.toLowerCase()
                                       : "#" + field.text.toLowerCase())
        onActiveFocusChanged: if (!field.activeFocus) field.text = root.current
    }

    onCurrentChanged: field.text = root.current
    Component.onCompleted: field.text = root.current
}
