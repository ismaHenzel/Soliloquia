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

    // Re-checks the password rather than trusting `submit()` to have been the
    // only way here: `asking` is a plain writable property and this function
    // is public, so a mis-wired signal is one line away from calling this
    // directly from step one. The field is never cleared on success, so
    // re-verifying it costs nothing on the path where it was already right.
    function confirm() {
        if (root.asking || !DiaryStore.verifyPassword(password.text))
            return
        DiaryStore.destroy()
        root.dismissed()
    }

    // One step back, or out. Escape reaches this, and so does one of the two
    // words of the row -- which one moves between steps, see the row below.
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

        // The question swaps which side is destructive: on step one the
        // first word advances (keepGoing) and the second cancels. A
        // reflexive second click lands at the same spot, not on the same
        // word -- so if the destroy word took the first slot on step two, it
        // would land there instead. Here the first slot steps back (goBack)
        // and only the second word, destroyConfirm, erases anything.
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 18

            InkAction {
                label: root.asking ? Strings.text.keepGoing : Strings.text.goBack
                description: label

                onActivated: root.asking ? root.submit() : root.back()
            }

            InkAction {
                label: root.asking ? Strings.text.cancel : Strings.text.destroyConfirm
                description: label

                onActivated: root.asking ? root.back() : root.confirm()
            }
        }
    }
}
