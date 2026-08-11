pragma ComponentBehavior: Bound

import QtQuick
import Diario

// Giving the diary a password again, on the print of the first day, because it
// is the same act.
Item {
    id: root

    // Carries the key of what to say on the diary's own footer, or "" for
    // nothing to say. `Main.qml` hands it to the page.
    signal dismissed(string noticeKey)

    Threshold {
        id: threshold

        anchors.fill: parent
        background: Theme.assets + "register_bg.jpg"
        sheetHeight: 360

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: Strings.text.changePasswordTitle
            textFormat: Text.PlainText
            font: Theme.titleFont
            color: Theme.ink
        }

        InkAction {
            anchors.horizontalCenter: parent.horizontalCenter
            label: Strings.text.cancel
            description: Strings.text.cancel

            onActivated: root.dismissed("")
        }
    }
}
