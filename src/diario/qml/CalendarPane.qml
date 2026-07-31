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

            Text {
                text: "‹"
                textFormat: Text.PlainText
                font: Theme.subtitleFont
                color: Theme.ink
                opacity: backHover.hovered ? 1 : 0.6

                Accessible.role: Accessible.Button
                Accessible.name: "Mês anterior"
                Accessible.onPressAction: root.stepMonth(-1)

                HoverHandler { id: backHover; cursorShape: Qt.PointingHandCursor }
                TapHandler { onTapped: root.stepMonth(-1) }
            }

            Text {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                text: Qt.locale("pt_BR").standaloneMonthName(root.shownMonth)
                      + " " + root.shownYear
                textFormat: Text.PlainText
                font: Theme.subtitleFont
                color: Theme.ink
            }

            Text {
                text: "›"
                textFormat: Text.PlainText
                font: Theme.subtitleFont
                color: Theme.ink
                opacity: forwardHover.hovered ? 1 : 0.6

                Accessible.role: Accessible.Button
                Accessible.name: "Próximo mês"
                Accessible.onPressAction: root.stepMonth(1)

                HoverHandler { id: forwardHover; cursorShape: Qt.PointingHandCursor }
                TapHandler { onTapped: root.stepMonth(1) }
            }
        }

        DayOfWeekRow {
            Layout.fillWidth: true
            locale: Qt.locale("pt_BR")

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

            Layout.fillWidth: true
            Layout.fillHeight: true

            month: root.shownMonth
            year: root.shownYear
            locale: Qt.locale("pt_BR")

            delegate: Item {
                id: cell

                required property var model

                readonly property string iso: root.isoOf(cell.model.date)
                readonly property bool inMonth: cell.model.month === grid.month
                readonly property bool written: cell.inMonth
                                                && root.writtenSet[cell.iso] === true

                Rectangle {
                    anchors.centerIn: parent
                    width: Math.min(cell.width, cell.height)
                    height: width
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
                    color: cell.written ? Theme.ink : Theme.inkFaint
                    opacity: cell.inMonth ? (cell.written && dayHover.hovered ? 1 : 0.9)
                                          : 0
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
                Accessible.name: cell.model.day + " — ir para esta página"
                Accessible.onPressAction: {
                    DiaryStore.goToDate(cell.iso)
                    root.picked()
                }
            }
        }
    }
}
