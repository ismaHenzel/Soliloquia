pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import Diario

// The search panel: the same parchment as the password screen, lying on its
// side and coming out of the left edge of the desk.
Parchment {
    id: root

    property bool open: false

    // 0 Dates, 1 Words, 2 Chapters.
    property int view: 0

    readonly property var viewNames: [Strings.text.viewDates,
                                      Strings.text.viewWords,
                                      Strings.text.viewChapters]

    // Something in the panel was chosen; the page below decides what that means.
    signal picked()

    horizontal: true

    // The rods here are inert. On the diary page they close and lock the
    // diary, and one affordance must not mean two things.
    closable: false

    // Open, the panel comes to rest flush against the left edge: a rod cut in
    // half by the screen reads as a drawing error, not as depth. Where that
    // puts the panel over the page, it is a panel lying on the page.
    x: root.open ? 0 : -root.width
    visible: root.x > -root.width

    Behavior on x {
        NumberAnimation { duration: 320; easing.type: Easing.OutQuad }
    }

    function toggle() {
        root.open = !root.open
    }

    function close() {
        root.open = false
    }

    function step(delta) {
        root.view = (root.view + delta + root.viewNames.length)
                    % root.viewNames.length
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 14

        Row {
            id: header

            Layout.alignment: Qt.AlignHCenter
            spacing: 14

            Repeater {
                model: root.viewNames

                Column {
                    id: tab

                    required property int index
                    required property string modelData

                    spacing: 3

                    Text {
                        text: tab.modelData
                        textFormat: Text.PlainText
                        font: Theme.subtitleFont
                        color: Theme.ink
                        opacity: tab.index === root.view ? 1
                                                         : (tabHover.hovered ? 0.8 : 0.5)

                        Behavior on opacity { NumberAnimation { duration: 120 } }
                    }

                    Rectangle {
                        width: parent.width
                        height: 1
                        color: Theme.ink
                        opacity: tab.index === root.view ? 0.8 : 0
                    }

                    HoverHandler { id: tabHover; cursorShape: Qt.PointingHandCursor }
                    TapHandler { onTapped: root.view = tab.index }

                    Accessible.role: Accessible.PageTab
                    Accessible.name: tab.modelData
                    Accessible.onPressAction: root.view = tab.index
                }
            }
        }

        StackLayout {
            // A StackLayout, not a Loader: switching tabs must not throw away
            // what was already typed in the other one.
            currentIndex: root.view

            Layout.fillWidth: true
            Layout.fillHeight: true

            CalendarPane {
                onPicked: root.picked()
            }

            SearchPane {
                onPicked: root.picked()
            }

            ChapterPane {
                onPicked: root.picked()
            }
        }
    }
}
