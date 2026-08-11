// The diary page reaches the lock animation below by id, from inside the
// Component that defines it: bound scope is what makes that legal.
pragma ComponentBehavior: Bound

import QtQuick
import Diario

Window {
    id: root

    // Which threshold is open, or "" for none. The two of them are modes of an
    // unlocked session and not states of the store, so they cannot be read off
    // `DiaryStore.state` -- it says "unlocked" the whole time either is up.
    // A threshold outranks the state: that is what lets `destroy()` set the
    // state to first_run without the screen changing under the hand that
    // called it.
    property string threshold: ""

    // What the diary should say on its footer once it is back on screen. Held
    // here because the page that shows it does not exist yet at the moment the
    // threshold closes.
    property string pendingNotice: ""

    width: 1000
    height: 800
    minimumWidth: 640
    minimumHeight: 480
    visible: true
    title: "Diário Antigo"
    color: Theme.desk

    Loader {
        id: screen

        anchors.fill: parent
        sourceComponent: {
            if (root.threshold === "destroy")
                return destroyScreen
            if (root.threshold === "changePassword")
                return changePasswordScreen
            return DiaryStore.state === "unlocked" ? diaryPage : passwordScreen
        }

        // The open threshold names the screen when there is one: the store
        // would say "unlocked" for a destroy screen that failed to load.
        onStatusChanged: if (screen.status === Loader.Error)
                             console.error("could not load the",
                                           root.threshold || DiaryStore.state,
                                           "screen")
    }

    // Over the Loader on purpose: inside DiaryPage this would be destroyed
    // along with the very page it is there to hide during the swap.
    Rectangle {
        id: veil

        anchors.fill: parent
        color: Theme.scrim
        opacity: 0
        visible: veil.opacity > 0
    }

    // The diary is put away behind the dark, and the password scroll unrolls
    // into the light again.
    SequentialAnimation {
        id: putAway

        NumberAnimation {
            target: veil
            property: "opacity"
            to: 1
            duration: 260
        }
        ScriptAction { script: DiaryStore.lock() }
        NumberAnimation {
            target: veil
            property: "opacity"
            to: 0
            duration: 450
        }
    }

    // The same veil, ending at the door instead of the lock.
    SequentialAnimation {
        id: leave

        NumberAnimation {
            target: veil
            property: "opacity"
            to: 1
            duration: 260
        }
        ScriptAction { script: Qt.quit() }
    }

    Component {
        id: passwordScreen

        PasswordScroll {
            onQuitRequested: leave.start()
        }
    }

    Component {
        id: diaryPage

        DiaryPage {
            id: page

            // The notice is handed over here rather than bound: the page that
            // has to say it is built after the threshold that asked for it is
            // gone, and a binding would go on speaking for the next one too.
            Component.onCompleted: {
                if (root.pendingNotice !== "") {
                    page.toastKey = root.pendingNotice
                    root.pendingNotice = ""
                }
            }

            onLockRequested: putAway.start()
            onDestroyRequested: root.threshold = "destroy"
            onPasswordChangeRequested: root.threshold = "changePassword"
        }
    }

    Component {
        id: destroyScreen

        DestroyScroll {
            onDismissed: root.threshold = ""
        }
    }

    Component {
        id: changePasswordScreen

        ChangePasswordScroll {
            onDismissed: (noticeKey) => {
                root.threshold = ""
                root.pendingNotice = noticeKey
            }
        }
    }
}
