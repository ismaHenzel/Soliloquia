import QtQuick
import QtQuick.Controls.Basic

// A password field written in ink on the parchment rather than in a widget.
TextField {
    id: root

    echoMode: TextField.Password
    horizontalAlignment: TextInput.AlignHCenter
    implicitWidth: 260
    font.pixelSize: Theme.fieldSize
    color: Theme.ink

    background: Rectangle {
        color: Theme.fieldFill
        border.color: Theme.ink
        border.width: 1
        radius: 4
    }
}
