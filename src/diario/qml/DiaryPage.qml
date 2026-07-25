import QtQuick
import QtQuick.Controls.Basic
import Diario 1.0

Item {
    id: page
    property alias editor: editor

    // Desk background.
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#3a2b1a" }
            GradientStop { position: 1.0; color: "#241a10" }
        }
    }

    Parchment {
        id: parchment
        anchors.centerIn: parent
        width: Math.min(parent.width * 0.7, 760)
        height: parent.height * 0.95
    }

    Column {
        id: pageContent
        parent: parchment.contentArea
        anchors.fill: parent
        spacing: 6

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: store.currentDate
            font.family: "Tangerine"
            font.bold: true
            font.pixelSize: 44
            color: "#3a2418"
        }

        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            width: parent.width * 0.5
            height: 1
            color: "#803a2418"
        }

        Flickable {
            id: flick
            width: parent.width
            height: parent.height - y
            contentWidth: width
            contentHeight: editor.contentHeight + 20
            clip: true
            boundsBehavior: Flickable.StopAtBounds

            TextArea.flickable: TextArea {
                id: editor
                readOnly: !store.currentIsToday
                wrapMode: TextArea.Wrap
                font.family: "Tangerine"
                font.bold: true
                font.pixelSize: 30
                color: "#3a2418"
                selectionColor: "#805e4726"
                selectedTextColor: "#f0e2c4"
                selectByMouse: true
                persistentSelection: true
                background: null
                Component.onCompleted: text = store.currentText
                onTextChanged: if (!readOnly) store.setTodayText(text)
            }
        }
    }

    // Fade-and-slide page turn.
    SequentialAnimation {
        id: turnAnim
        NumberAnimation {
            target: pageContent; property: "opacity"
            from: 1; to: 0; duration: 100
        }
        ScriptAction { script: editor.text = store.currentText }
        NumberAnimation {
            target: pageContent; property: "opacity"
            from: 0; to: 1; duration: 150
        }
    }

    Connections {
        target: store
        function onCurrentPageChanged() { turnAnim.restart() }
        function onSaveFailed(message) {
            toastText.text = message
            toast.restart()
        }
    }

    HighlightMarker {
        document: editor.textDocument
        ranges: store.currentHighlights
    }

    Shortcut {
        sequence: "Ctrl+M"
        onActivated: {
            if (editor.selectionStart < editor.selectionEnd)
                store.toggleHighlight(editor.selectionStart,
                                      editor.selectionEnd)
        }
    }

    component EdgeZone: MouseArea {
        width: 80
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        hoverEnabled: true
        cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
        property alias glyph: indicator.text
        Text {
            id: indicator
            anchors.centerIn: parent
            font.pixelSize: 42
            color: "#c9a96b"
            opacity: parent.containsMouse && parent.enabled ? 0.7 : 0
            Behavior on opacity { NumberAnimation { duration: 150 } }
        }
    }

    EdgeZone {
        anchors.left: parent.left
        glyph: "❮"
        enabled: store.currentIndex > 0
        onClicked: store.goPrevious()
    }

    EdgeZone {
        anchors.right: parent.right
        glyph: "❯"
        enabled: store.currentIndex < store.pageCount - 1
        onClicked: store.goNext()
    }

    // Arrow keys turn pages whenever the cursor is not busy editing today's
    // page (read-only pages: always; today's page: after Escape unfocuses).
    Shortcut {
        sequence: "Left"
        enabled: editor.readOnly || !editor.activeFocus
        onActivated: store.goPrevious()
    }

    Shortcut {
        sequence: "Right"
        enabled: editor.readOnly || !editor.activeFocus
        onActivated: store.goNext()
    }

    Shortcut {
        sequence: "Escape"
        enabled: editor.activeFocus
        onActivated: page.forceActiveFocus()
    }

    // Discreet save-failure toast.
    Text {
        id: toastText
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 12
        color: "#c9a96b"
        font.pixelSize: 14
        opacity: 0
    }

    SequentialAnimation {
        id: toast
        NumberAnimation { target: toastText; property: "opacity"; to: 0.9; duration: 200 }
        PauseAnimation { duration: 6000 }
        NumberAnimation { target: toastText; property: "opacity"; to: 0; duration: 600 }
    }
}
