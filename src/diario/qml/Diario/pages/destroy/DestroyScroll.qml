pragma ComponentBehavior: Bound

import QtQuick
import Diario

// Ending the diary, on a print of a man ending himself. The image carries the
// warning: no sentence here says as much as it does.
//
// Two steps and not one. The password proves who is at the keyboard -- the
// diary was already open, so anyone sitting down would have got this far --
// and the question after it is the one that asks whether this was meant.
Item {
    id: root

    // Which of the two steps is on screen. Named for what it does rather than
    // for a number, so the tests read as the screen reads.
    property bool asking: true

    // The field's text, lifted to the root so a test can put a password in
    // without pretending to be a keyboard.
    property alias typed: password.text

    property string errorKey: ""
    readonly property string errorText: root.errorKey === ""
                                        ? "" : Strings.text[root.errorKey]

    signal dismissed()

    function submit() {
        root.errorKey = ""
        if (!DiaryStore.verifyPassword(password.text)) {
            root.errorKey = "wrongPassword"
            password.text = ""
            threshold.shake()
            return
        }
        root.asking = false
    }

    function confirm() {
        DiaryStore.destroy()
        root.dismissed()
    }

    // One step back, or out. Escape reaches this, and so does the second word
    // of the row, so both mean the same thing wherever you are.
    function back() {
        if (root.asking)
            root.dismissed()
        else
            root.asking = true
    }

    Shortcut {
        sequence: "Escape"

        onActivated: root.back()
    }

    Threshold {
        id: threshold

        anchors.fill: parent
        background: Theme.assets + "destroy_bg.jpg"
        sheetHeight: 340

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: Strings.text.destroyTitle
            textFormat: Text.PlainText
            font: Theme.titleFont
            color: Theme.ink
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            width: 320
            wrapMode: Text.WordWrap
            horizontalAlignment: Text.AlignHCenter
            text: root.asking ? Strings.text.destroyAsk : Strings.text.destroySure
            textFormat: Text.PlainText
            font.pixelSize: root.asking ? Theme.fineSize : Theme.noticeSize
            font.bold: !root.asking
            color: root.asking ? Theme.inkMuted : Theme.danger
        }

        InkField {
            id: password

            anchors.horizontalCenter: parent.horizontalCenter
            visible: root.asking
            focus: true

            onAccepted: root.submit()
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            visible: root.errorText !== ""
            text: root.errorText
            textFormat: Text.PlainText
            font.pixelSize: Theme.noticeSize
            font.bold: true
            color: Theme.danger
        }

        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 18

            InkAction {
                label: root.asking ? Strings.text.keepGoing
                                   : Strings.text.destroyConfirm
                description: label

                onActivated: root.asking ? root.submit() : root.confirm()
            }

            InkAction {
                label: root.asking ? Strings.text.cancel : Strings.text.goBack
                description: label

                onActivated: root.back()
            }
        }
    }
}
