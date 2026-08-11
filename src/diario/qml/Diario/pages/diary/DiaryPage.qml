pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Diario

Item {
    id: root

    property alias editor: editor

    // Handwriting size: owned by Preferences so Ctrl+/Ctrl- outlives the
    // session. What arrives here is already in the chosen hand's units.
    readonly property int fontSize: Preferences.handPixelSize

    // The key and the detail are held; the message itself is a binding on
    // `Strings.text`, so a toast still on screen when the language changes
    // follows it. The detail is the operating system's own message out of an
    // exception, and is deliberately left as it came.
    property string toastKey: ""
    property string toastDetail: ""
    readonly property string toastMessage: {
        if (root.toastKey === "")
            return ""
        const said = Strings.text[root.toastKey]
        return root.toastDetail === "" ? said : said + ": " + root.toastDetail
    }

    // While the scroll winds itself shut, nothing else may move the page.
    readonly property bool closing: parchment.closing

    // Either panel covers the page-turn zones; neither is a place to read.
    readonly property bool browsing: filters.open || settings.open

    // A passage the panel asked for, held until the page turn has swapped the
    // text: revealing sooner would scroll the page that is fading out.
    property var pendingReveal: null

    // How far the desk tools sit from the corner, and how much room the
    // page-turn strips leave them. The margin is what keeps them off the sheet:
    // at the 640 `Main.qml` allows, the desk beside the scroll is 44.8 points
    // wide, and a 40-point tool set 4 in reaches 44 of them. The tool grew and
    // the margin paid for it -- that 44.8 is the whole budget, and
    // `test_the_tools_stay_off_the_sheet_at_the_narrowest_window` spends it.
    readonly property real toolMargin: 4
    readonly property real toolRoom: 56

    // Raised once the two rods have met. Main.qml darkens the screen and locks.
    signal lockRequested()

    // Both are answered by Main.qml, which is the only thing that can put a
    // screen in front of this one. The panel raises them without knowing that.
    signal destroyRequested()
    signal passwordChangeRequested()

    // Bare desk, and nothing standing on it. A tap is delivered to every
    // handler beneath it and not only to the topmost, so anything that does
    // not hold an exclusive grab -- the gap between two tabs, the padding of a
    // row, the margin around a swatch -- would otherwise reach the dismissal
    // underneath and put the panel away mid-use. Asking where the point landed
    // is the only answer that does not depend on who grabbed what.
    //
    // `mapFromScene` is C++ only; from QML the scene is the null item.
    function onBareDesk(scenePoint) {
        const on = (item) => item.contains(item.mapFromItem(null, scenePoint))

        return !on(glassesTool)
               && !on(quillTool)
               && !on(parchment)
               && !(filters.open && on(filters))
               && !(settings.open && on(settings))
    }

    // Desk background: Hokusai's Great Wave, dimmed so the scroll stays
    // the brightest thing on screen.
    Image {
        id: desk

        anchors.fill: parent
        source: Theme.assets + "diary_bg.jpg"
        sourceSize.width: root.width
        sourceSize.height: root.height
        fillMode: Image.PreserveAspectCrop
        asynchronous: true

        onStatusChanged: if (desk.status === Image.Error)
                             console.warn("desk background failed to load:", desk.source)
    }

    Rectangle {
        anchors.fill: parent
        color: Theme.deskTint
    }

    // The desk puts an open panel away. Every other way out has to be known
    // before it can be used -- the shortcut, Escape, the tool it came from,
    // picking a result -- and clicking off a thing is what the hand tries
    // before it remembers any of them.
    //
    // Under the sheet on purpose: the wood is what dismisses. Over it, this
    // would sit between the nib and the paper and take the writing's clicks.
    Item {
        anchors.fill: parent
        enabled: root.browsing

        TapHandler {
            onTapped: (point) => {
                if (!root.onBareDesk(point.scenePosition))
                    return

                filters.close()
                settings.close()
            }
        }
    }

    Parchment {
        id: parchment

        anchors.centerIn: parent
        width: Math.min(parent.width * 0.86, 980)
        height: parent.height * 0.95
        shadow: false

        // The one sheet the setting speaks for: the panels stay torn, being
        // furniture of the desk rather than the page being written on.
        tornEdges: Preferences.tornEdges
        closable: true
        closeDescription: Strings.text.closeAndLock

        onCloseRequested: {
            root.forceActiveFocus()  // no cursor blinking on a page being put away
            parchment.close()
        }
        onRolledShut: root.lockRequested()

        ColumnLayout {
            id: pageContent

            anchors.fill: parent
            spacing: 6

            Text {
                text: Strings.dateOf(DiaryStore.currentDate, Preferences.language)
                textFormat: Text.PlainText
                font: Theme.titleFont
                color: Theme.ink

                Layout.alignment: Qt.AlignHCenter
            }

            Rectangle {
                color: Theme.inkFaint

                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: pageContent.width * 0.5
                Layout.preferredHeight: 1
            }

            Flickable {
                id: flick

                contentWidth: flick.width
                contentHeight: editor.contentHeight + 20
                clip: true
                boundsBehavior: Flickable.StopAtBounds

                Layout.fillWidth: true
                Layout.fillHeight: true

                TextArea.flickable: TextArea {
                    id: editor

                    // Assigning `text` from code — at construction, on unlock and
                    // on every page turn — also fires onTextChanged, and the
                    // signal can arrive well after the assignment. Remembering
                    // the value we pushed in lets us recognise those echoes no
                    // matter when they land; a momentary "syncing" flag would
                    // already be off. Without this the store takes the echo for
                    // real typing and overwrites today's page (empty string at
                    // startup, the previous page's text after navigating back).
                    //
                    // Typing updates it too: the chapter highlighter's
                    // rehighlight changes formatting only, yet still fires
                    // onTextChanged, and on a page turn that echo carries the
                    // outgoing page's text into the page just opened.
                    property string syncedText: ""

                    wrapMode: TextArea.Wrap
                    font: Theme.handwritingFont(root.fontSize)
                    color: Theme.handwriting
                    selectionColor: Theme.selection
                    selectedTextColor: Theme.paper
                    selectByMouse: true
                    persistentSelection: true
                    background: null

                    Component.onCompleted: editor.showStoreText()
                    onTextChanged: {
                        if (editor.text === editor.syncedText)
                            return

                        editor.syncedText = editor.text
                        DiaryStore.setCurrentText(editor.text)
                    }

                    // Painted beneath the glyphs, in the document's own
                    // coordinates: the origin has to match where the editor
                    // lays the document out, which is its top-left padding.
                    // Only ever as tall as the viewport -- see documentY.
                    HighlightMarker {
                        z: -1
                        x: editor.leftPadding
                        y: editor.topPadding + flick.contentY
                        width: editor.width - editor.leftPadding - editor.rightPadding
                        height: Math.min(flick.height, Math.max(editor.contentHeight, 1))
                        documentY: flick.contentY
                        document: editor.textDocument
                        ranges: DiaryStore.currentHighlights
                    }

                    // The chapter titles' sepia rule: the same marker the
                    // Ctrl+M underline uses, pointed at the title spans. The
                    // pen is proportional to line height, so a title's rule
                    // comes out heavier on its own.
                    HighlightMarker {
                        z: -1
                        x: editor.leftPadding
                        y: editor.topPadding + flick.contentY
                        width: editor.width - editor.leftPadding - editor.rightPadding
                        height: Math.min(flick.height, Math.max(editor.contentHeight, 1))
                        documentY: flick.contentY
                        document: editor.textDocument
                        ranges: DiaryStore.currentChapterTitles
                    }

                    // Formatting that never enters the document: see
                    // chapter_formatter.py.
                    ChapterFormatter {
                        document: editor.textDocument
                        ranges: DiaryStore.currentChapterTitles
                        baseSize: root.fontSize
                    }

                    // One item, because one is all the page has to offer here.
                    Menu {
                        id: pageMenu

                        MenuItem {
                            text: Strings.text.endChapter
                            enabled: DiaryStore.canFinishChapter(editor.cursorPosition)

                            onTriggered: DiaryStore.finishChapter(editor.cursorPosition)
                        }
                    }

                    TapHandler {
                        acceptedButtons: Qt.RightButton

                        onTapped: (event) => {
                            editor.cursorPosition = editor.positionAt(event.position.x,
                                                                      event.position.y)
                            pageMenu.popup()
                        }
                    }

                    function showStoreText() {
                        editor.syncedText = DiaryStore.currentText
                        editor.text = editor.syncedText
                    }
                }

                // Follows the end of the selection, kept inside the visible
                // strip so a selection near the bottom does not push it out.
                SelectionActions {
                    id: actions

                    readonly property rect caret: editor.positionToRectangle(
                                                      editor.selectionEnd)

                    // Above the editor for good: `TextArea.flickable` reparents
                    // the field into the flickable when its binding runs, which
                    // is after this bar was already a child, and a bar behind
                    // the field is a bar the field answers for.
                    z: 1

                    visible: !root.closing
                             && editor.selectionStart < editor.selectionEnd
                    x: Math.max(0, Math.min(flick.width - actions.width,
                                            actions.caret.x - actions.width / 2))
                    y: Math.min(actions.caret.y + actions.caret.height + 6,
                                flick.contentY + flick.height - actions.height)

                    // Whether the selection touches a title, worked out here
                    // rather than asked of the store: the word on the bar has
                    // to change the moment a chapter comes or goes, and only a
                    // property that announces itself makes a binding re-run --
                    // `currentChapterTitles` does, a slot call does not. The
                    // rule is `titled_at`'s, which is what removeChapter obeys.
                    chaptered: DiaryStore.currentChapterTitles.some(
                                   (title) => title[0] < editor.selectionEnd
                                              && editor.selectionStart < title[1])

                    onMarkRequested: DiaryStore.toggleHighlight(
                                         editor.selectionStart, editor.selectionEnd)
                    onChapterRequested: DiaryStore.createChapter(
                                            editor.selectionStart, editor.selectionEnd)
                    onUnchapterRequested: DiaryStore.removeChapter(
                                              editor.selectionStart, editor.selectionEnd)
                }
            }
        }
    }

    FilterScroll {
        id: filters

        anchors.verticalCenter: parent.verticalCenter
        height: parent.height * 0.8
        width: Math.min(parent.width * 0.44, 480)

        onPicked: filters.close()

        // Only one panel at a time, and the rule lives here rather than in
        // either panel: neither has any business knowing the other exists,
        // and put here it holds however the panel was opened -- shortcut,
        // accessibility action or test.
        onOpenChanged: if (filters.open) settings.close()
    }

    SettingsScroll {
        id: settings

        anchors.verticalCenter: parent.verticalCenter

        // The same 80% the search panel takes, floored the same way the width
        // below is: below roughly 660 the share alone is shorter than the eight
        // rows, and what does not fit rolls inside the sheet instead of being
        // shown. At the 480 `Main.qml` allows even the floor is more than the
        // window has, so the panel takes the whole of it and the rows roll.
        height: Math.min(parent.height,
                         Math.max(settings.minimumHeight, parent.height * 0.8))

        // The same 44% of the window the search panel takes, but floored at
        // what the rows actually need: below roughly 1040 the share alone is
        // narrower than the widest row, and the sheet would have to be rolled
        // sideways to reach the end of it. Roughly, because the floor is
        // measured off the labels and moves with the language -- 1040 is
        // Portuguese, the widest of the three. At the 640 the window can be
        // dragged to, the floor makes the panel 72% of it.
        width: Math.min(parent.width,
                        Math.max(settings.minimumWidth,
                                 Math.min(parent.width * 0.44, 480)))

        onOpenChanged: if (settings.open) filters.close()

        // The panel is put away first, so that whichever screen answers the
        // request is not laid over a panel still open behind it -- and so the
        // diary comes back the way it was left when the screen is cancelled.
        onPasswordChangeRequested: {
            settings.close()
            root.passwordChangeRequested()
        }
        onDestroyRequested: {
            settings.close()
            root.destroyRequested()
        }
    }

    Shortcut {
        sequences: ["Ctrl+P"]
        enabled: !root.closing
        onActivated: filters.toggle()
    }

    Shortcut {
        sequences: ["Ctrl+,"]
        enabled: !root.closing
        onActivated: settings.toggle()
    }

    // Fade-and-slide page turn.
    SequentialAnimation {
        id: turnAnim

        NumberAnimation {
            target: pageContent
            property: "opacity"
            from: 1
            to: 0
            duration: 100
        }
        ScriptAction {
            script: {
                editor.showStoreText()
                root.applyReveal()
            }
        }
        NumberAnimation {
            target: pageContent
            property: "opacity"
            from: 0
            to: 1
            duration: 150
        }
    }

    Connections {
        target: DiaryStore

        // Locking clears every page, which lands here as a page turn: without
        // the guard the turn animation would restart over the rolled-up scroll.
        function onCurrentPageChanged() { if (!root.closing) turnAnim.restart() }
        // The store reports what went wrong, not how to say it: the key is
        // kept as it came, for `toastMessage` to look up in whatever language
        // is in force at the moment it is read.
        function onSaveFailed(key, detail) { root.say(key, detail) }

        // A reveal onto the page already on screen turns nothing, so no
        // animation will come along to apply it.
        function onRevealRequested(start, end) {
            root.pendingReveal = [start, end]
            if (!turnAnim.running)
                root.applyReveal()
        }
    }

    // Ctrl+= and Ctrl+Shift+= cover keyboards where "+" needs a modifier.
    Shortcut {
        sequences: ["Ctrl++", "Ctrl+=", "Ctrl+Shift+="]
        enabled: !root.closing
        onActivated: Preferences.fontSize = Preferences.fontSize + Preferences.fontSizeStep
    }

    Shortcut {
        sequences: ["Ctrl+-", "Ctrl+_"]
        enabled: !root.closing
        onActivated: Preferences.fontSize = Preferences.fontSize - Preferences.fontSizeStep
    }

    Shortcut {
        sequence: "Ctrl+M"
        enabled: !root.closing && !root.browsing
        onActivated: {
            if (editor.selectionStart < editor.selectionEnd)
                DiaryStore.toggleHighlight(editor.selectionStart,
                                           editor.selectionEnd)
        }
    }

    // The page-turn strips stop short of the desk tools below them: they run
    // the height of the window, and a strip that reached the corner would take
    // the tool's click and turn the page instead of opening the panel.
    EdgeZone {
        anchors.left: parent.left
        anchors.bottomMargin: root.toolRoom
        glyph: "❮"
        description: Strings.text.previousPage
        enabled: !root.closing && !root.browsing && DiaryStore.currentIndex > 0

        onActivated: DiaryStore.goPrevious()
    }

    EdgeZone {
        anchors.right: parent.right
        anchors.bottomMargin: root.toolRoom
        glyph: "❯"
        description: Strings.text.nextPage
        enabled: !root.closing && !root.browsing
                 && DiaryStore.currentIndex < DiaryStore.pageCount - 1

        onActivated: DiaryStore.goNext()
    }

    // Reachable by mouse at last: both panels have only ever had a shortcut.
    DeskTool {
        id: glassesTool

        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.margins: root.toolMargin
        source: Theme.assets + "glasses.png"
        description: Strings.text.openSearch
        enabled: !root.closing

        onActivated: filters.toggle()
    }

    DeskTool {
        id: quillTool

        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: root.toolMargin
        source: Theme.assets + "quill.png"
        description: Strings.text.openAppearance
        enabled: !root.closing

        onActivated: settings.toggle()
    }

    // Arrow keys turn pages whenever the cursor is not busy in the text --
    // every page takes writing now, so Escape is what hands the arrows back.
    Shortcut {
        sequence: "Left"
        enabled: !root.closing && !editor.activeFocus && !settings.open
        onActivated: filters.open ? filters.step(-1) : DiaryStore.goPrevious()
    }

    Shortcut {
        sequence: "Right"
        enabled: !root.closing && !editor.activeFocus && !settings.open
        onActivated: filters.open ? filters.step(1) : DiaryStore.goNext()
    }

    Shortcut {
        sequence: "Escape"
        enabled: root.browsing || editor.activeFocus
        onActivated: {
            if (root.browsing) {
                filters.close()
                settings.close()
            } else {
                root.forceActiveFocus()
            }
        }
    }

    // The one way the diary says anything for itself, and deliberately the
    // only one: the words are painted at nought opacity and it is this
    // animation that brings them up, so a key set on its own is a message
    // nobody ever sees. Both the store's failures and a notice left behind by
    // a screen just closed come through here.
    function say(key, detail) {
        root.toastKey = key
        root.toastDetail = detail
        toast.restart()
    }

    // Discreet toast: what failed to save, and what a threshold left to say.
    Text {
        id: toastText

        text: root.toastMessage
        textFormat: Text.PlainText
        color: Theme.gold
        font.pixelSize: Theme.toastSize
        opacity: 0
        anchors {
            horizontalCenter: parent.horizontalCenter
            bottom: parent.bottom
            bottomMargin: 12
        }
    }

    SequentialAnimation {
        id: toast

        NumberAnimation {
            target: toastText
            property: "opacity"
            to: 0.9
            duration: 200
        }
        PauseAnimation { duration: 6000 }
        NumberAnimation {
            target: toastText
            property: "opacity"
            to: 0
            duration: 600
        }
    }

    function applyReveal() {
        if (root.pendingReveal === null)
            return

        const start = root.pendingReveal[0]
        const end = root.pendingReveal[1]
        root.pendingReveal = null

        editor.select(start, end)
        editor.forceActiveFocus()
        flick.contentY = Math.max(0, editor.positionToRectangle(start).y
                                     - flick.height / 3)
    }
}
