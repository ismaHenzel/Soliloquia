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
        sourceComponent: store.state === "unlocked" ? diaryPage
                                                    : passwordScreen
    }

    Component {
        id: passwordScreen
        PasswordScroll {}
    }

    Component {
        id: diaryPage
        DiaryPage {}
    }
}
