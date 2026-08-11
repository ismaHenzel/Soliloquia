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
    // The operating system's own message for a refused delete, carried
    // alongside the key the same way `ChangePasswordScroll.qml` and
    // `PasswordScroll.qml` carry it. `errorKey` alone says the diary could not
    // be erased; the detail is the half that says a read-only folder, or a
    // file held open elsewhere, and it is the half that can be acted on.
    property string errorDetail: ""
    readonly property string errorText: {
        if (root.errorKey === "")
            return ""
        const said = Strings.text[root.errorKey]
        return root.errorDetail === "" ? said : said + ": " + root.errorDetail
    }

    signal dismissed()

    function submit() {
        root.errorKey = ""
        root.errorDetail = ""
        if (!DiaryStore.verifyPassword(password.text)) {
            root.errorKey = "wrongPassword"
            password.text = ""
            password.forceActiveFocus()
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
    //
    // `destroy()` can refuse -- a read-only data folder, a file held open --
    // and its answer is the only thing that says so. Leaving on `false` shut
    // this screen onto "create your diary's password" over a diary.enc that
    // was still there and still opened with the old password; the reader,
    // doing what that screen asked, then rotated the real diary into the .bak
    // and overwrote that too. Only `true` leaves; the `Connections` below is
    // what puts the store's reason on screen, and the store emits it before
    // this call returns.
    function confirm() {
        if (root.asking || !DiaryStore.verifyPassword(password.text))
            return

        root.errorKey = ""
        root.errorDetail = ""
        if (DiaryStore.destroy())
            root.dismissed()
    }

    // One step back, or out. Escape reaches this, and so does one of the two
    // words of the row -- which one moves between steps, see the row below.
    //
    // Clears whatever the step being left raised: "the diary could not be
    // erased" belongs to the question, and one step back it would be left
    // sitting under the password field as if the password had been refused.
    function back() {
        root.errorKey = ""
        root.errorDetail = ""
        if (root.asking)
            root.dismissed()
        else
            root.asking = true
    }

    Shortcut {
        sequence: "Escape"

        onActivated: root.back()
    }

    Connections {
        target: DiaryStore

        // The store reports what went wrong, not how to say it, the same way
        // `PasswordScroll.qml` reads `errorOccurred`. Nothing reaches anyone
        // while this screen is up unless this listens: `Main.qml` is a single
        // `Loader`, and the diary page this signal was written for does not
        // exist while a threshold covers it.
        //
        // Unguarded, unlike the change screen's, and on purpose. The stray
        // answer that one brackets against is an autosave from an edit made
        // just before arriving here, and an autosave reports on `saveFailed`,
        // which this screen does not listen for -- nothing here saves. The
        // only thing that emits `errorOccurred` while this screen is up is
        // `confirm()`'s own `destroy()`, synchronously, on this thread, which
        // is why it needs no bracket to tell its answer from anyone else's.
        function onErrorOccurred(key, detail) {
            root.errorKey = key
            root.errorDetail = detail
            threshold.shake()
        }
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
            // Bound to the step rather than a constant `true`, the way the
            // change screen's fields are: a constant cannot be re-asserted
            // when the step comes back from the question.
            focus: root.asking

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
