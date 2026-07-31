import QtQuick

// The two things a selected passage can become, offered where the eye already
// is. Not at the foot of the page: that is where the rods are, and they close
// and lock the diary.
Item {
    id: root

    signal markRequested()
    signal chapterRequested()

    implicitWidth: options.width + 24
    implicitHeight: options.height + 12

    Rectangle {
        anchors.fill: parent
        color: Theme.paper
        border.color: Theme.inkFaint
        border.width: 1
        radius: 4
    }

    Row {
        id: options

        anchors.centerIn: parent
        spacing: 16

        Text {
            text: "Marcar"
            textFormat: Text.PlainText
            font.pixelSize: Theme.fieldSize
            color: Theme.ink

            Accessible.role: Accessible.Button
            Accessible.name: "Marcar o trecho selecionado"
            Accessible.onPressAction: root.markRequested()

            HoverHandler { id: markHover; cursorShape: Qt.PointingHandCursor }
            TapHandler { onTapped: root.markRequested() }

            opacity: markHover.hovered ? 1 : 0.75
            Behavior on opacity { NumberAnimation { duration: 120 } }
        }

        Rectangle {
            width: 1
            height: parent.height
            color: Theme.inkFaint
        }

        Text {
            text: "Criar Capítulo"
            textFormat: Text.PlainText
            font.pixelSize: Theme.fieldSize
            color: Theme.ink

            Accessible.role: Accessible.Button
            Accessible.name: "Criar um capítulo com o trecho selecionado"
            Accessible.onPressAction: root.chapterRequested()

            HoverHandler { id: chapterHover; cursorShape: Qt.PointingHandCursor }
            TapHandler { onTapped: root.chapterRequested() }

            opacity: chapterHover.hovered ? 1 : 0.75
            Behavior on opacity { NumberAnimation { duration: 120 } }
        }
    }
}
