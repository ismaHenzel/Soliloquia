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

    Threshold {
        id: threshold

        anchors.fill: parent
        background: root.registering ? Theme.assets + "register_bg.jpg"
                                     : Theme.assets + "unlock_bg.jpg"
        sheetHeight: root.registering ? 400 : 280
        closable: true
        closeDescription: Strings.text.closeAndQuit

        onRolledShut: root.quitRequested()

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
            threshold.shake()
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
                threshold.shake()
                return
            }
            DiaryStore.createPassword(password.text)
        } else {
            DiaryStore.unlock(password.text)
        }
    }
}
