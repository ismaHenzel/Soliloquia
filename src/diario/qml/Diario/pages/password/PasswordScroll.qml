pragma ComponentBehavior: Bound

import QtQuick
import Diario

Item {
    id: root

    readonly property bool registering: DiaryStore.state === "first_run"

    // The key and the detail are held; the line itself is a binding on
    // `Strings.text`, so it retranslates on its own. The language picker sits
    // eight points under this red line -- assigning a finished string would
    // leave "Wrong password" standing on an otherwise Portuguese scroll.
    // The detail is the operating system's own message out of an exception,
    // and is deliberately left as it came.
    property string errorKey: ""
    property string errorDetail: ""
    readonly property string errorText: {
        if (root.errorKey === "")
            return ""
        const said = Strings.text[root.errorKey]
        return root.errorDetail === "" ? said : said + ": " + root.errorDetail
    }

    // Raised once the two rods have met. Main.qml darkens the screen and leaves.
    signal quitRequested()

    Image {
        id: backdrop

        anchors.fill: parent
        source: root.registering ? "../../../../assets/register_bg.jpg"
                                 : "../../../../assets/unlock_bg.jpg"
        sourceSize.width: root.width
        sourceSize.height: root.height
        fillMode: Image.PreserveAspectCrop
        asynchronous: true

        onStatusChanged: if (backdrop.status === Image.Error)
                             console.warn("password backdrop failed to load:",
                                          backdrop.source)
    }

    Rectangle {
        anchors.fill: parent
        color: Theme.scrim
        opacity: 0.45
    }

    Parchment {
        id: scroll

        horizontal: true
        rollProgress: 1
        closable: true
        closeDescription: Strings.text.closeAndQuit
        anchors.centerIn: parent
        width: Math.min(parent.width * 0.62, 560)

        // The fixed heights are the intended proportions; the second term only
        // takes over if the form ever outgrows them.
        height: Math.max(root.registering ? 400 : 280, form.implicitHeight + 120)
        transform: Translate { id: shakeShift }

        Component.onCompleted: unroll.start()

        // The scroll may still be opening when a rod is tapped, and both
        // animations drive the same number: the entrance has to give way.
        onCloseRequested: {
            unroll.stop()
            scroll.close()
        }
        onRolledShut: root.quitRequested()

        Column {
            id: form

            // An Enter landing mid-animation would unlock the diary and swap
            // the screen underneath, and the quit would arrive afterwards.
            enabled: !scroll.closing
            anchors.centerIn: parent
            spacing: 10

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "Diário Antigo"
                textFormat: Text.PlainText
                font: Theme.titleFont
                color: Theme.ink
            }

            Text {
                readonly property bool subtitleShown: true

                anchors.horizontalCenter: parent.horizontalCenter
                text: root.registering ? Strings.text.createPassword
                                       : Strings.text.enterPassword
                textFormat: Text.PlainText
                font: Theme.subtitleFont
                color: Theme.ink
            }

            InkField {
                id: password

                anchors.horizontalCenter: parent.horizontalCenter
                focus: true

                onAccepted: root.submit()
            }

            InkField {
                id: confirmation

                anchors.horizontalCenter: parent.horizontalCenter
                visible: root.registering
                placeholderText: Strings.text.confirmPassword
                placeholderTextColor: Theme.inkFaint

                onAccepted: root.submit()
            }

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: root.registering
                width: 280
                wrapMode: Text.WordWrap
                horizontalAlignment: Text.AlignHCenter
                text: Strings.text.noRecovery
                textFormat: Text.PlainText
                font.pixelSize: Theme.fineSize
                color: Theme.inkMuted
            }

            Text {
                readonly property bool errorShown: true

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

            LanguagePicker {
                readonly property bool languagesShown: true

                anchors.horizontalCenter: parent.horizontalCenter
            }
        }
    }

    // The scroll opens itself: arriving from a diary just closed this carries
    // that gesture through, and on a cold start it is the app's first breath.
    NumberAnimation {
        id: unroll

        target: scroll
        property: "rollProgress"
        to: 0
        duration: 700
        easing.type: Easing.OutQuad
    }

    SequentialAnimation {
        id: shake

        loops: 2

        NumberAnimation {
            target: shakeShift
            property: "x"
            from: 0
            to: -10
            duration: 40
        }
        NumberAnimation {
            target: shakeShift
            property: "x"
            from: -10
            to: 10
            duration: 80
        }
        NumberAnimation {
            target: shakeShift
            property: "x"
            from: 10
            to: 0
            duration: 40
        }
    }

    Connections {
        target: DiaryStore

        // The store reports what went wrong, not how to say it: the key is
        // kept as it came, for `errorText` to look up in whatever language is
        // in force at the moment it is read.
        function onErrorOccurred(key, detail) {
            root.errorKey = key
            root.errorDetail = detail
            password.text = ""
            confirmation.text = ""
            password.forceActiveFocus()
            shake.restart()
        }
    }

    function submit() {
        // Clearing the error means clearing the key: the line is a binding.
        root.errorKey = ""
        root.errorDetail = ""
        if (root.registering) {
            if (password.text !== confirmation.text) {
                root.errorKey = "passwordsDoNotMatch"
                confirmation.text = ""
                shake.restart()
                return
            }
            DiaryStore.createPassword(password.text)
        } else {
            DiaryStore.unlock(password.text)
        }
    }
}
