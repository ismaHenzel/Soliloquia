pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import Diario

Item {
    id: root

    signal picked()

    property var chapters: []

    // The list opens showing everything, which is the point of having it.
    Component.onCompleted: root.refresh()

    function refresh() {
        root.chapters = DiaryStore.listChapters(query.text)
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 10

        InkField {
            id: query

            Layout.alignment: Qt.AlignHCenter

            echoMode: TextInput.Normal
            placeholderText: Strings.text.searchChapter
            placeholderTextColor: Theme.inkFaint

            onTextChanged: debounce.restart()
        }

        Text {
            Layout.fillWidth: true

            visible: root.chapters.length === 0
            horizontalAlignment: Text.AlignHCenter
            text: query.text.trim() === "" ? "Nenhum capítulo ainda"
                                           : "Nenhum capítulo com esse nome"
            textFormat: Text.PlainText
            font.pixelSize: Theme.noticeSize
            color: Theme.inkMuted
        }

        ResultList {
            Layout.fillWidth: true
            Layout.fillHeight: true

            model: root.chapters

            onActivated: (item) => {
                DiaryStore.reveal(item.date, item.start, item.end)
                root.picked()
            }
        }
    }

    Timer {
        id: debounce

        interval: 150

        onTriggered: root.refresh()
    }

    // A chapter created or renamed on the page has to reach the list.
    Connections {
        target: DiaryStore

        function onChaptersChanged() { root.refresh() }
    }
}
