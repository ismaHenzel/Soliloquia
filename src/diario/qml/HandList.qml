pragma ComponentBehavior: Bound

import QtQuick
import Diario

// The hands, each name written in its own hand. Nobody should have to imagine
// what they are choosing.
Column {
    id: root

    required property string current

    signal picked(string handId)

    spacing: 4

    Repeater {
        model: Preferences.hands

        Text {
            id: sample

            required property var modelData

            readonly property bool chosen: sample.modelData.id === root.current

            text: sample.modelData.name
            textFormat: Text.PlainText
            font.family: sample.modelData.family
            font.bold: true
            font.pixelSize: Theme.fieldSize + 6
            color: Theme.ink
            opacity: sample.chosen ? 1 : (hover.hovered ? 0.8 : 0.5)

            Accessible.role: Accessible.RadioButton
            Accessible.name: sample.modelData.name
            Accessible.checked: sample.chosen
            Accessible.onPressAction: root.picked(sample.modelData.id)

            Behavior on opacity { NumberAnimation { duration: 120 } }

            HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
            TapHandler { onTapped: root.picked(sample.modelData.id) }

            Rectangle {
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.bottom
                height: 1
                color: Theme.ink
                opacity: sample.chosen ? 0.8 : 0
            }
        }
    }
}
