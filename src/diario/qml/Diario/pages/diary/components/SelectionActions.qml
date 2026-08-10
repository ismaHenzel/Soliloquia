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

        InkAction {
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

        InkAction {
            label: root.chaptered ? Strings.text.unmarkChapter : Strings.text.createChapter
            description: root.chaptered
                         ? Strings.text.unmarkChapterDescription
                         : Strings.text.createChapterDescription

            onActivated: root.chaptered ? root.unchapterRequested()
                                        : root.chapterRequested()
        }
    }
}
