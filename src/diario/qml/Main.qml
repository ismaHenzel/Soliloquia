import QtQuick

Window {
    id: root
    width: 1000
    height: 800
    minimumWidth: 640
    minimumHeight: 480
    visible: true
    title: "Diário Antigo"
    color: "#241a10"

    Loader {
        id: screen
        anchors.fill: parent
        sourceComponent: store.state === "unlocked" ? diaryPlaceholder
                                                    : passwordScreen
    }

    Component {
        id: passwordScreen
        PasswordScroll {}
    }

    Component {
        id: diaryPlaceholder
        Rectangle {
            color: "#241a10"
            Text {
                anchors.centerIn: parent
                text: "diário — " + store.currentDate
                color: "#c9a96b"
            }
        }
    }
}
