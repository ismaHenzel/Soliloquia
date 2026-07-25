import QtQuick
import QtQuick.Controls.Basic

Item {
    id: root
    readonly property bool registering: store.state === "first_run"
    property string errorText: ""

    Image {
        anchors.fill: parent
        source: root.registering ? "../assets/register_bg.jpg"
                                 : "../assets/unlock_bg.jpg"
        fillMode: Image.PreserveAspectCrop
    }

    Rectangle {
        anchors.fill: parent
        color: "#000000"
        opacity: 0.45
    }

    component InkField: TextField {
        echoMode: TextField.Password
        horizontalAlignment: TextInput.AlignHCenter
        width: 260
        font.pixelSize: 18
        color: "#3a2418"
        background: Rectangle {
            color: "#30ffffff"
            border.color: "#3a2418"
            border.width: 1
            radius: 4
        }
        onAccepted: root.submit()
    }

    Parchment {
        id: scroll
        horizontal: true
        anchors.centerIn: parent
        width: Math.min(parent.width * 0.62, 560)
        height: root.registering ? 400 : 280

        transform: Translate { id: shakeShift }

        SequentialAnimation {
            id: shake
            loops: 2
            NumberAnimation { target: shakeShift; property: "x"; from: 0; to: -10; duration: 40 }
            NumberAnimation { target: shakeShift; property: "x"; from: -10; to: 10; duration: 80 }
            NumberAnimation { target: shakeShift; property: "x"; from: 10; to: 0; duration: 40 }
        }

        Column {
            parent: scroll.contentArea
            anchors.centerIn: parent
            spacing: 10

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "Diário Antigo"
                font.family: "Tangerine"
                font.bold: true
                font.pixelSize: 44
                color: "#3a2418"
            }

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: root.registering ? "Crie a senha do seu diário"
                                       : "Informe a senha"
                font.family: "Tangerine"
                font.bold: true
                font.pixelSize: 28
                color: "#3a2418"
            }

            InkField {
                id: password
                anchors.horizontalCenter: parent.horizontalCenter
                focus: true
            }

            InkField {
                id: confirmation
                anchors.horizontalCenter: parent.horizontalCenter
                visible: root.registering
                placeholderText: "confirme a senha"
                placeholderTextColor: "#803a2418"
            }

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: root.registering
                width: 280
                wrapMode: Text.WordWrap
                horizontalAlignment: Text.AlignHCenter
                text: "Não há recuperação. Se esquecer a senha, "
                      + "o diário estará perdido para sempre."
                font.pixelSize: 12
                color: "#5e4726"
            }

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: root.errorText !== ""
                width: 280
                wrapMode: Text.WordWrap
                horizontalAlignment: Text.AlignHCenter
                text: root.errorText
                font.pixelSize: 13
                font.bold: true
                color: "#7a1f1f"
            }
        }
    }

    Connections {
        target: store
        function onErrorOccurred(message) {
            root.errorText = message
            password.text = ""
            confirmation.text = ""
            password.forceActiveFocus()
            shake.restart()
        }
    }

    function submit() {
        errorText = ""
        if (registering) {
            if (password.text !== confirmation.text) {
                errorText = "As senhas não coincidem"
                confirmation.text = ""
                shake.restart()
                return
            }
            store.createPassword(password.text)
        } else {
            store.unlock(password.text)
        }
    }
}
