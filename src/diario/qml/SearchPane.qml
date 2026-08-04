pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import Diario

Item {
    id: root

    signal picked()

    property var results: []

    readonly property bool truncated: root.results.length > DiaryStore.searchLimit

    ColumnLayout {
        anchors.fill: parent
        spacing: 10

        InkField {
            id: query

            Layout.alignment: Qt.AlignHCenter

            echoMode: TextInput.Normal
            placeholderText: Strings.text.searchWord
            placeholderTextColor: Theme.inkFaint

            // Searching walks every page's text. It is milliseconds, but not
            // on every keystroke.
            onTextChanged: debounce.restart()
        }

        Text {
            Layout.fillWidth: true

            visible: root.results.length > 0
            text: Strings.text.foundIn
            textFormat: Text.PlainText
            font.pixelSize: Theme.noticeSize
            color: Theme.inkMuted
        }

        Text {
            Layout.fillWidth: true

            visible: query.text.trim() !== "" && root.results.length === 0
            horizontalAlignment: Text.AlignHCenter
            text: Strings.text.nothingFound
            textFormat: Text.PlainText
            font.pixelSize: Theme.noticeSize
            color: Theme.inkMuted
        }

        ResultList {
            Layout.fillWidth: true
            Layout.fillHeight: true

            model: root.truncated ? root.results.slice(0, DiaryStore.searchLimit)
                                  : root.results
            footerText: root.truncated ? Strings.text.moreResults : ""

            onActivated: (item) => {
                DiaryStore.reveal(item.date, item.start, item.end)
                root.picked()
            }
        }
    }

    Timer {
        id: debounce

        interval: 150

        onTriggered: root.results = DiaryStore.findText(query.text)
    }
}
