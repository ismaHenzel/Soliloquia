import QtQuick
import Diario

// A word with enough room around it to be aimed at, rather than a word.
//
// A MouseArea and not a HoverHandler, because one of its homes is the bar over
// the text field: a handler would let the field's own I-beam and its
// click-to-place-the-caret reach straight through it. Only an item that takes
// the press stops that.
Item {
    id: root

    required property string label
    required property string description

    signal activated()

    implicitWidth: caption.implicitWidth + 20
    implicitHeight: caption.implicitHeight + 12

    Accessible.role: Accessible.Button
    Accessible.name: root.description
    Accessible.onPressAction: root.activated()

    Text {
        id: caption

        anchors.centerIn: parent
        text: root.label
        textFormat: Text.PlainText
        font.pixelSize: Theme.fieldSize
        color: Theme.ink
        opacity: target.containsMouse ? 1 : 0.75

        Accessible.ignored: true

        Behavior on opacity { NumberAnimation { duration: 120 } }
    }

    MouseArea {
        id: target

        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor

        onClicked: root.activated()
    }
}
