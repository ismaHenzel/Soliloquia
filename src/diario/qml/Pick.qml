pragma ComponentBehavior: Bound

import QtQuick

// One of a set of named choices, underlined while it is the one in force.
// A choice, not a view: it looks like the search panel's tabs and
// deliberately is not one -- Accessible.RadioButton against PageTab.
//
// What it stands for is the caller's business, which is what lets the light,
// the edges and the language -- a string, a flag and a string again -- be
// offered by the same control instead of by three that drift apart.
//
// Its own file rather than the appearance panel's inner component, because
// the password scroll offers the language too and a control declared inside
// one screen cannot be reached from the other.
Column {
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
