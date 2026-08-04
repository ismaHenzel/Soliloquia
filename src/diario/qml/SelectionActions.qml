import QtQuick
import Diario

// The two things a selected passage can become, offered where the eye already
// is. Not at the foot of the page: that is where the rods are, and they close
// and lock the diary.
Item {
    id: root

    // Whether the selection is a chapter's title already. The second word then
    // becomes the way back rather than a second chapter -- one place to look,
    // whichever of the two someone needs.
    property bool chaptered: false

    signal markRequested()
    signal chapterRequested()
    signal unchapterRequested()

    implicitWidth: options.width + 16
    implicitHeight: options.height + 10

    // The bar lies over the text field, and a hover handler would let the
    // field's own I-beam and its click-to-place-the-caret reach straight
    // through it. Only an item that takes the press stops that, so every
    // target here is a MouseArea; this one covers the paper between them.
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        cursorShape: Qt.ArrowCursor
    }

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
        spacing: 8

        Option {
            label: Strings.text.mark
            description: Strings.text.markDescription

            onActivated: root.markRequested()
        }

        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: 1
            height: Theme.fieldSize + 8
            color: Theme.inkFaint
        }

        Option {
            label: root.chaptered ? Strings.text.unmarkChapter : Strings.text.createChapter
            description: root.chaptered
                         ? "Desfazer o capítulo do trecho selecionado"
                         : "Criar um capítulo com o trecho selecionado"

            onActivated: root.chaptered ? root.unchapterRequested()
                                        : root.chapterRequested()
        }
    }

    // A word with enough room around it to be aimed at, rather than a word.
    component Option: Item {
        id: option

        required property string label
        required property string description

        signal activated()

        implicitWidth: caption.implicitWidth + 20
        implicitHeight: caption.implicitHeight + 12

        Accessible.role: Accessible.Button
        Accessible.name: option.description
        Accessible.onPressAction: option.activated()

        Text {
            id: caption

            anchors.centerIn: parent
            text: option.label
            textFormat: Text.PlainText
            font.pixelSize: Theme.fieldSize
            color: Theme.ink
            opacity: target.containsMouse ? 1 : 0.75

            Accessible.ignored: true

            Behavior on opacity { NumberAnimation { duration: 120 } }
        }

        MouseArea {
            id: target

            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor

            onClicked: option.activated()
        }
    }
}
