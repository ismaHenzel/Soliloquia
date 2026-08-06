pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Diario

// The month, with the days that were written on standing out. A day with no
// page is inert: it does not exist as a page, and offering it would promise
// something the diary cannot give.
Item {
    id: root

    signal picked()

    property int shownYear: new Date().getFullYear()
    property int shownMonth: new Date().getMonth()

    readonly property var writtenSet: {
        // A set built once per change, rather than a linear scan in each of
        // the 42 cells the grid lays out.
        const set = ({})
        for (const date of DiaryStore.writtenDates)
            set[date] = true
        return set
    }

    // Local getters, not toISOString(): that converts to UTC first and would
    // name the wrong day for anyone west of Greenwich.
    function isoOf(date) {
        const month = String(date.getMonth() + 1).padStart(2, "0")
        const day = String(date.getDate()).padStart(2, "0")
        return `${date.getFullYear()}-${month}-${day}`
    }

    function stepMonth(delta) {
        const moved = new Date(root.shownYear, root.shownMonth + delta, 1)
        root.shownYear = moved.getFullYear()
        root.shownMonth = moved.getMonth()
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 8

        RowLayout {
            Layout.fillWidth: true

            MonthStep {
                glyph: "❮"
                description: Strings.text.previousMonth

                onActivated: root.stepMonth(-1)
            }

            Text {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                text: Qt.locale(Preferences.locale).standaloneMonthName(root.shownMonth)
                      + " " + root.shownYear
                textFormat: Text.PlainText
                font: Theme.subtitleFont
                color: Theme.ink
            }

            MonthStep {
                glyph: "❯"
                description: Strings.text.nextMonth

                onActivated: root.stepMonth(1)
            }
        }

        DayOfWeekRow {
            Layout.fillWidth: true
            locale: Qt.locale(Preferences.locale)

            delegate: Text {
                required property string shortName

                horizontalAlignment: Text.AlignHCenter
                text: shortName
                textFormat: Text.PlainText
                font.pixelSize: Theme.noticeSize
                color: Theme.inkMuted
            }
        }

        MonthGrid {
            id: grid

            // The grid sizes its own cells to whatever height it is given, so
            // filling the pane is what spreads the numbers out. Asking for six
            // rows of a stated height keeps the month reading as a month.
            readonly property int rowHeight: Math.round(Theme.fieldSize * 1.8)

            Layout.fillWidth: true
            Layout.preferredHeight: 6 * grid.rowHeight + 5 * grid.spacing
                                    + grid.topPadding + grid.bottomPadding

            month: root.shownMonth
            year: root.shownYear
            locale: Qt.locale(Preferences.locale)

            delegate: Item {
                id: cell

                required property var model

                readonly property string iso: root.isoOf(cell.model.date)
                readonly property bool inMonth: cell.model.month === grid.month
                readonly property bool written: cell.inMonth
                                                && root.writtenSet[cell.iso] === true

                readonly property real disc: Math.min(cell.width, cell.height)

                // A day that has a page carries a disc of gold. It is the only
                // thing in the month that answers to the pointer, so it is the
                // only thing that is drawn at all.
                Rectangle {
                    anchors.centerIn: parent
                    width: cell.disc
                    height: cell.disc
                    radius: width / 2
                    color: Theme.gold
                    opacity: dayHover.hovered ? 0.55 : 0.3
                    visible: cell.written

                    Behavior on opacity { NumberAnimation { duration: 120 } }
                }

                Rectangle {
                    anchors.centerIn: parent
                    width: cell.disc
                    height: cell.disc
                    radius: width / 2
                    color: "transparent"
                    border.color: Theme.gold
                    border.width: 1
                    visible: cell.inMonth && cell.model.today
                }

                Text {
                    anchors.centerIn: parent
                    text: cell.model.day
                    textFormat: Text.PlainText
                    font.pixelSize: Theme.fieldSize
                    font.bold: cell.written
                    color: cell.written ? Theme.ink : Theme.inkFaint
                    opacity: cell.inMonth ? (cell.written ? 1 : 0.75) : 0
                }

                HoverHandler {
                    id: dayHover

                    enabled: cell.written
                    cursorShape: Qt.PointingHandCursor
                }

                TapHandler {
                    enabled: cell.written

                    onTapped: {
                        DiaryStore.goToDate(cell.iso)
                        root.picked()
                    }
                }

                Accessible.role: Accessible.Button
                Accessible.ignored: !cell.written
                Accessible.name: cell.model.day + " — " + Strings.text.goToThisPage
                Accessible.onPressAction: {
                    DiaryStore.goToDate(cell.iso)
                    root.picked()
                }
            }
        }

        // The month keeps its own height; the pane's spare room stays below it.
        Item { Layout.fillHeight: true }
    }

    // A chevron with a hand's worth of target around it: the glyph alone was
    // a few pixels of ink, and a month one can barely hit is a month one does
    // not visit.
    component MonthStep: Item {
        id: step

        required property string glyph
        required property string description

        signal activated()

        implicitWidth: 40
        implicitHeight: 40

        Accessible.role: Accessible.Button
        Accessible.name: step.description
        Accessible.onPressAction: step.activated()

        Text {
            anchors.centerIn: parent
            text: step.glyph
            textFormat: Text.PlainText
            font.pixelSize: Theme.fieldSize
            color: Theme.ink
            opacity: stepHover.hovered ? 1 : 0.55

            Accessible.ignored: true

            Behavior on opacity { NumberAnimation { duration: 120 } }
        }

        HoverHandler { id: stepHover; cursorShape: Qt.PointingHandCursor }
        TapHandler { onTapped: step.activated() }
    }
}
