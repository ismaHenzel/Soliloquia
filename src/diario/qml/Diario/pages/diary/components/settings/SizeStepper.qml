import QtQuick
import QtQuick.Controls.Basic
import Diario

// A number with a hand's worth of target on either side. The number is the one
// people know from other programs; what the disk keeps is another (see
// theme.stored_to_apparent), and this component never learns the difference.
Item {
    id: root

    required property int value
    required property int minimum
    required property int maximum

    signal picked(int size)

    implicitWidth: row.implicitWidth
    implicitHeight: 40

    // Assigned rather than bound: typing in a TextField overwrites the binding
    // on `text`, and a broken binding is worse than an honest assignment.
    onValueChanged: field.text = root.value
    Component.onCompleted: field.text = root.value

    Row {
        id: row

        anchors.centerIn: parent
        spacing: 4

        Galley {
            glyph: "❮"
            description: Strings.text.smaller
            enabled: root.value > root.minimum

            onActivated: root.picked(root.value - 1)
        }

        TextField {
            id: field

            anchors.verticalCenter: parent.verticalCenter
            width: 52
            horizontalAlignment: TextInput.AlignHCenter
            font.pixelSize: Theme.fieldSize
            color: Theme.ink
            inputMethodHints: Qt.ImhDigitsOnly
            validator: IntValidator { bottom: root.minimum; top: root.maximum }

            background: Rectangle {
                color: Theme.fieldFill
                border.color: Theme.inkFaint
                border.width: 1
                radius: 4
            }

            // `editingFinished` also fires on focus loss, where the validator
            // does not gate it, which is why `acceptableInput` is checked
            // explicitly. Either way the field is resynced to `root.value`,
            // so it never keeps showing a number the parent did not adopt
            // (rejected, clamped, or simply never emitted).
            onEditingFinished: {
                if (field.acceptableInput)
                    root.picked(parseInt(field.text))
                field.text = root.value
            }

            // Whatever was left half-typed goes back to the truth on the way out.
            onActiveFocusChanged: if (!field.activeFocus) field.text = root.value
        }

        Galley {
            glyph: "❯"
            description: Strings.text.larger
            enabled: root.value < root.maximum

            onActivated: root.picked(root.value + 1)
        }
    }

    component Galley: Item {
        id: galley

        required property string glyph
        required property string description

        signal activated()

        implicitWidth: 36
        implicitHeight: 36

        Accessible.role: Accessible.Button
        Accessible.name: galley.description
        Accessible.onPressAction: if (galley.enabled) galley.activated()

        Text {
            anchors.centerIn: parent
            text: galley.glyph
            textFormat: Text.PlainText
            font.pixelSize: Theme.fieldSize
            color: Theme.ink
            opacity: !galley.enabled ? 0.25 : (hover.hovered ? 1 : 0.55)

            Accessible.ignored: true

            Behavior on opacity { NumberAnimation { duration: 120 } }
        }

        HoverHandler {
            id: hover

            enabled: galley.enabled
            cursorShape: Qt.PointingHandCursor
        }

        TapHandler {
            enabled: galley.enabled

            onTapped: galley.activated()
        }
    }
}
