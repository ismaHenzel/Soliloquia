pragma ComponentBehavior: Bound

import QtQuick

// A scrollable column of "name, rule, and a quieter line under it". Both the
// word search and the chapter list are that shape, so both use this.
ListView {
    id: root

    // Shown after the last row when the search stopped short of the truth.
    property string footerText: ""

    clip: true
    spacing: 14
    boundsBehavior: Flickable.StopAtBounds

    signal activated(var item)

    delegate: Column {
        id: row

        required property var modelData

        readonly property string secondary: row.modelData.snippet !== undefined
                                            ? row.modelData.snippet
                                            : (row.modelData.dateLabel !== undefined
                                               ? row.modelData.dateLabel : "")

        width: root.width
        spacing: 4

        Text {
            width: parent.width
            text: row.modelData.label !== undefined ? row.modelData.label
                                                    : row.modelData.title
            textFormat: Text.PlainText
            elide: Text.ElideRight
            font: Theme.subtitleFont
            color: Theme.ink
            opacity: hover.hovered ? 1 : 0.85

            Behavior on opacity { NumberAnimation { duration: 120 } }
        }

        Rectangle {
            width: parent.width
            height: 1
            color: Theme.inkFaint
        }

        Text {
            width: parent.width
            visible: row.secondary !== ""
            text: row.secondary
            textFormat: Text.PlainText
            wrapMode: Text.WordWrap
            maximumLineCount: 2
            elide: Text.ElideRight
            font.pixelSize: Theme.noticeSize
            color: Theme.inkMuted
        }

        HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
        TapHandler { onTapped: root.activated(row.modelData) }

        Accessible.role: Accessible.Link
        Accessible.name: row.modelData.label !== undefined ? row.modelData.label
                                                           : row.modelData.title
        Accessible.onPressAction: root.activated(row.modelData)
    }

    footer: Text {
        width: root.width
        visible: root.footerText !== ""
        topPadding: root.footerText !== "" ? 12 : 0
        text: root.footerText
        textFormat: Text.PlainText
        horizontalAlignment: Text.AlignHCenter
        font.pixelSize: Theme.fineSize
        color: Theme.inkMuted
    }
}
