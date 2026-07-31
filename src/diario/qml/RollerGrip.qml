import QtQuick

// The invisible half of a rolled end: what makes the rod a button. Like the
// page-turn zones, it announces itself only by the cursor.
Item {
    id: root

    required property string description

    // Pointer, keyboard and screen reader all arrive here, rather than each
    // caller wiring input internals.
    signal activated()

    Accessible.role: Accessible.Button
    Accessible.name: root.description

    Accessible.onPressAction: root.activated()

    HoverHandler {
        cursorShape: Qt.PointingHandCursor
    }

    TapHandler {
        onTapped: root.activated()
    }
}
