// The diary page reaches the lock animation below by id, from inside the
// Component that defines it: bound scope is what makes that legal.
pragma ComponentBehavior: Bound

import QtQuick
import Diario

Window {
    id: root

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
        sourceComponent: DiaryStore.state === "unlocked" ? diaryPage : passwordScreen

        onStatusChanged: if (screen.status === Loader.Error)
                             console.error("could not load the",
                                           DiaryStore.state, "screen")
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
            onLockRequested: putAway.start()
        }
    }
}
