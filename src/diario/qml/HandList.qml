pragma ComponentBehavior: Bound

import QtQuick
import Diario

// The hands, each name written in its own hand. Nobody should have to imagine
// what they are choosing.
//
// The list rolls rather than grows: a row that gets taller with every hand
// added would in time push the other four settings off the sheet.
Flickable {
    id: root

    required property string current

    // Three names and a sliver of the fourth. The fraction is the point: there
    // is no bar down the side of this list, so the name cut in half is the only
    // thing that says there is more of it below.
    readonly property real rowsShown: 3.4

    // What one name and the gap under it come to. Measured off the column
    // rather than off the font, which is what keeps the cap honest when the
    // hands are lettered at some other size: `count` names carry `count - 1`
    // gaps, so the column with one gap added divides evenly.
    readonly property real rowPitch: hands.count > 0
                                     ? (names.implicitHeight + names.spacing)
                                       / hands.count
                                     : 0

    signal picked(string handId)

    implicitWidth: names.implicitWidth
    implicitHeight: Math.min(names.implicitHeight,
                             Math.max(0, root.rowsShown * root.rowPitch
                                         - names.spacing))

    contentWidth: names.width
    contentHeight: names.height
    clip: true
    boundsBehavior: Flickable.StopAtBounds

    // Both, and not `Component.onCompleted`: at completion the column has not
    // been laid out and the pitch is still zero, so the first honest chance to
    // roll is the moment it stops being.
    onRowPitchChanged: root.revealCurrent()
    onCurrentChanged: root.revealCurrent()

    // A hand chosen and then left off the list is a hand someone will choose
    // twice, so the current one is always brought where it can be seen.
    function revealCurrent() {
        const index = Preferences.hands.findIndex((hand) => hand.id === root.current)
        if (index < 0 || root.rowPitch <= 0 || root.height <= 0)
            return

        const top = index * root.rowPitch
        const bottom = top + root.rowPitch - names.spacing

        if (top < root.contentY)
            root.contentY = top
        else if (bottom > root.contentY + root.height)
            root.contentY = bottom - root.height
    }

    Column {
        id: names

        spacing: 4

        Repeater {
            id: hands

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
}
