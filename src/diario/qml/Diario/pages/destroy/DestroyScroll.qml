pragma ComponentBehavior: Bound

import QtQuick
import Diario

// Ending the diary, on a print of a man ending himself. The image is the whole
// of the warning: no sentence on this screen says as much as it does.
Item {
    id: root

    // Raised when this screen is done with, whatever the reason: `Main.qml`
    // puts the threshold away and the state below decides what shows.
    signal dismissed()

    Threshold {
        id: threshold

        anchors.fill: parent
        background: Theme.assets + "destroy_bg.jpg"
        sheetHeight: 320

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: Strings.text.destroyTitle
            textFormat: Text.PlainText
            font: Theme.titleFont
            color: Theme.ink
        }

        InkAction {
            anchors.horizontalCenter: parent.horizontalCenter
            label: Strings.text.cancel
            description: Strings.text.cancel

            onActivated: root.dismissed()
        }
    }
}
