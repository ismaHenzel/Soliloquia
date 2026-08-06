import QtQuick
import Diario

// A page-turn target down one edge of the desk: invisible until pointed at,
// when the chevron fades in.
Item {
    id: root

    required property string glyph
    required property string description

    // Reaching the page turn by mouse, keyboard or screen reader all ends up
    // here, rather than each caller wiring input internals.
    signal activated()

    width: 80
    anchors.top: parent.top
    anchors.bottom: parent.bottom

    Accessible.role: Accessible.Button
    Accessible.name: root.description

    Accessible.onPressAction: root.activated()

    HoverHandler {
        id: hover

        cursorShape: Qt.PointingHandCursor
    }

    TapHandler {
        onTapped: root.activated()
    }

    Text {
        anchors.centerIn: parent
        text: root.glyph
        textFormat: Text.PlainText
        font.pixelSize: Theme.glyphSize
        color: Theme.gold
        opacity: hover.hovered ? 0.7 : 0

        Accessible.ignored: true

        Behavior on opacity {
            NumberAnimation { duration: 150 }
        }
    }
}
