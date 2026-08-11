pragma ComponentBehavior: Bound

import QtQuick
import Diario

// Giving the diary a password again, on the print of the first day, because it
// is the same act.
//
// The current password first, for the same reason the destroy screen asks: the
// diary was already open, so anyone sitting down would have got this far --
// and the new one twice, which is the registration's own rule and needs no
// third question -- nothing is erased here.
Item {
    id: root

    // Which of the two steps is on screen. Named for what it does rather than
    // for a number, so the tests read as the screen reads.
    property bool confirming: false

    // The fields' text, lifted to the root so a test can put a password in
    // without pretending to be a keyboard.
    property alias typed: current.text
    property alias fresh: chosen.text
    property alias again: repeated.text

    property string errorKey: ""
    // The operating system's own message for a failed write, carried
    // alongside the key the same way `PasswordScroll.qml` carries it --
    // `errorKey` alone says a write failed, not why the disk refused it.
    property string errorDetail: ""
    readonly property string errorText: {
        if (root.errorKey === "")
            return ""
        const said = Strings.text[root.errorKey]
        return root.errorDetail === "" ? said : said + ": " + root.errorDetail
    }

    // True only for the extent of the `DiaryStore.changePassword` call inside
    // `commit()`, not for this screen's whole life. Opening this screen does
    // not stop the diary's autosave -- only `changePassword` does, and only
    // once it runs -- so a write from an edit made moments before arriving
    // here can still be in flight on the worker thread, and a `saveFailed`
    // it raises crosses back to this screen queued, whenever it lands, with
    // nothing to do with anything typed here. `changePassword` reports its
    // own failures synchronously on the GUI thread before it returns, which
    // is what makes setting this immediately before the call and clearing it
    // immediately after enough to tell the two apart.
    property bool awaitingChangeResult: false

    // Carries the key of what to say on the diary's own footer, or "" for
    // nothing to say. `Main.qml` hands it to the page.
    signal dismissed(string noticeKey)

    function submit() {
        root.errorKey = ""
        root.errorDetail = ""
        if (!DiaryStore.verifyPassword(current.text)) {
            root.errorKey = "wrongPassword"
            current.text = ""
            current.forceActiveFocus()
            threshold.shake()
            return
        }
        root.confirming = true
    }

    // Re-checks the current password rather than trusting `submit()` to have
    // been the only way here: `confirming` is a plain writable property and
    // this function is public, so a mis-wired signal is one line away from
    // calling this directly from the first step. The field is never cleared
    // on success, so re-verifying it costs nothing on the path where it was
    // already right.
    //
    // `changePassword` returning `false` has two reachable causes -- a blank
    // new password, or a write that never reached the disk -- and they are
    // not the same sentence. Guessing "emptyPassword" for both would tell
    // someone whose password was fine and whose disk was full that the
    // password was the problem. The `Connections` below is what actually
    // answers which one happened: the store emits before this call returns,
    // so `errorKey` is already the right one by the time `commit()` reads
    // the result. `awaitingChangeResult` brackets the call so only that
    // emission is heard, not a stray one from the autosave this screen never
    // stopped.
    function commit() {
        if (!root.confirming || !DiaryStore.verifyPassword(current.text))
            return

        root.errorKey = ""
        root.errorDetail = ""
        if (chosen.text !== repeated.text) {
            root.errorKey = "passwordsDoNotMatch"
            repeated.text = ""
            repeated.forceActiveFocus()
            threshold.shake()
            return
        }

        root.awaitingChangeResult = true
        const changed = DiaryStore.changePassword(chosen.text)
        root.awaitingChangeResult = false

        if (changed)
            root.dismissed("passwordChanged")
    }

    // One step back, or out -- the same wherever you are, by Escape or by the
    // second word of the row. Clears whatever error the step being left
    // raised: a passwords-disagree message from the confirm step has nothing
    // to say about the current-password field it would otherwise be left
    // sitting under.
    function back() {
        root.errorKey = ""
        root.errorDetail = ""
        if (root.confirming)
            root.confirming = false
        else
            root.dismissed("")
    }

    Shortcut {
        sequence: "Escape"

        onActivated: root.back()
    }

    Connections {
        target: DiaryStore

        // The store reports what went wrong, not how to say it, the same way
        // `PasswordScroll.qml` reads `errorOccurred` -- `emptyPassword` comes
        // through here, `saveFailed` through the sibling signal `DiaryPage.qml`
        // listens for when it is the one on screen. Neither reaches anyone
        // while this screen is up unless this listens too: `Main.qml` is a
        // single `Loader`, and the diary page this signal was written for does
        // not exist while a threshold covers it.
        //
        // `PasswordScroll.qml` listens the same way for its whole life and
        // that is safe there, because nothing autosaves while the diary is
        // locked. It is not safe here: the diary stayed unlocked to reach
        // this screen, so a save from an edit made just before arriving can
        // still be in flight, and its answer would otherwise be shown, and
        // shaken for, as if it were about the password just typed. Guarded
        // by `awaitingChangeResult` for exactly that reason.
        function onErrorOccurred(key, detail) {
            if (!root.awaitingChangeResult)
                return
            root.errorKey = key
            root.errorDetail = detail
            threshold.shake()
        }
        function onSaveFailed(key, detail) {
            if (!root.awaitingChangeResult)
                return
            root.errorKey = key
            root.errorDetail = detail
            threshold.shake()
        }
    }

    Threshold {
        id: threshold

        anchors.fill: parent
        background: Theme.assets + "register_bg.jpg"
        sheetHeight: 380

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: Strings.text.changePasswordTitle
            textFormat: Text.PlainText
            font: Theme.titleFont
            color: Theme.ink
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: root.confirming ? Strings.text.newPassword
                                  : Strings.text.currentPasswordAsk
            textFormat: Text.PlainText
            font: Theme.subtitleFont
            color: Theme.ink
        }

        InkField {
            id: current

            anchors.horizontalCenter: parent.horizontalCenter
            visible: !root.confirming
            focus: !root.confirming

            onAccepted: root.submit()
        }

        InkField {
            id: chosen

            anchors.horizontalCenter: parent.horizontalCenter
            visible: root.confirming
            focus: root.confirming

            onAccepted: root.commit()
        }

        InkField {
            id: repeated

            anchors.horizontalCenter: parent.horizontalCenter
            visible: root.confirming
            placeholderText: Strings.text.confirmNewPassword
            placeholderTextColor: Theme.inkFaint

            onAccepted: root.commit()
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            visible: root.errorText !== ""
            width: 280
            wrapMode: Text.WordWrap
            horizontalAlignment: Text.AlignHCenter
            text: root.errorText
            textFormat: Text.PlainText
            font.pixelSize: Theme.noticeSize
            font.bold: true
            color: Theme.danger
        }

        // Which slot is bound to `commit` moves with `confirming`, same as
        // the destroy screen's two words -- but unlike there, the word that
        // lands in the slot the advance word just vacated cannot succeed by
        // reflex: `commit` re-checks the current password and refuses an
        // empty or disagreeing pair before `DiaryStore.changePassword` is
        // ever called, so an accidental second click on the same spot shakes
        // the scroll instead of resealing it.
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 18

            InkAction {
                label: root.confirming ? Strings.text.changeConfirm
                                       : Strings.text.keepGoing
                description: label

                onActivated: root.confirming ? root.commit() : root.submit()
            }

            InkAction {
                label: root.confirming ? Strings.text.goBack : Strings.text.cancel
                description: label

                onActivated: root.back()
            }
        }
    }
}
