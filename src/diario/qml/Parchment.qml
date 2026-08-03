import QtQuick

// A hanging scroll: a shader-painted sheet of parchment closed top and bottom
// (or left and right, when `horizontal`) by a rolled end. The sheet can wind
// itself up between the two ends -- see `rollProgress`.
Item {
    id: root

    property bool horizontal: false
    property int rollerSize: 46
    property bool shadow: true

    // The sheet's own colours. Public here rather than only on the shader
    // below: a caller tinting a scroll should not have to know there is one.
    property color paperColor: Theme.paper
    property color edgeColor: Theme.ink

    // Torn down the sides, or cut straight. Same reasoning as the colours,
    // and the same default as the shader's: this is the sheet as drawn since
    // the beginning, and a scroll that says nothing gets it.
    property bool tornEdges: true

    // 0 open, 1 rolled shut, when the travelling rod comes to rest against the
    // fixed one. Left writable: `close()` drives it shut, and a screen that
    // wants to make an entrance drives it the other way at its own pace.
    property real rollProgress: 0

    // Both rods become close buttons when `closable`.
    property bool closable: false
    property string closeDescription: ""

    // Set from `close()` on, so a second tap on a rod cannot restart the
    // gesture halfway. The screens read it to hold still while it runs.
    property bool closing: false

    // A rod was tapped. Deliberately not wired to `close()` here: what a tap
    // means -- and whether anything has to happen first -- belongs to a screen.
    signal closeRequested()

    // The two rods have met.
    signal rolledShut()

    // Children land on the paper, inside the rollers and the margin.
    default property alias content: paperContent.data

    implicitWidth: 600
    implicitHeight: 760

    // Along the roll, and across it. The two arrangements were given different
    // margins from the start; only the names are new.
    readonly property real alongMargin: root.horizontal ? 34 : 42
    readonly property real crossMargin: root.horizontal ? 24 : 34

    readonly property real rollLength: root.horizontal ? root.width : root.height
    readonly property real rollShift: (root.rollLength - 2 * root.rollerSize)
                                      * root.rollProgress

    // What the content measures along the roll while the scroll is open, and
    // goes on measuring after it is not: the sheet is meant to disappear under
    // the rod, not to squeeze the text on its way.
    readonly property real openContentLength: root.rollLength - root.rollerSize
                                              - 2 * root.alongMargin

    // A rod, and where the travelling one has got to. Hoisted because the rods
    // and their grips are four items over the same two rectangles.
    readonly property real rodWidth: root.horizontal ? root.rollerSize : root.width
    readonly property real rodHeight: root.horizontal ? root.height : root.rollerSize
    readonly property real travellingX: root.horizontal
                                        ? root.width - root.rollerSize - root.rollShift
                                        : 0
    readonly property real travellingY: root.horizontal
                                        ? 0
                                        : root.height - root.rollerSize - root.rollShift

    // A flat offset impression rather than a cast shadow: it separates the
    // scroll from a busy background without implying a lit 3D object.
    Rectangle {
        visible: root.shadow
        x: paper.x + 5
        y: paper.y + 6
        width: paper.width
        height: paper.height
        color: Theme.castShadow
    }

    ShaderEffect {
        id: paper

        // Named to match the uniform block members: that is how ShaderEffect
        // binds a QML property to a shader uniform.
        property color paperColor: root.paperColor
        property color edgeColor: root.edgeColor

        // The uniform is a float; the look is a yes or a no.
        property real tornEdges: root.tornEdges ? 1 : 0

        fragmentShader: "parchment.frag.qsb"
        anchors {
            fill: parent
            topMargin: root.horizontal ? 0 : root.rollerSize / 2
            bottomMargin: root.horizontal ? 0 : root.rollerSize / 2 + root.rollShift
            leftMargin: root.horizontal ? root.rollerSize / 2 : 0
            rightMargin: root.horizontal ? root.rollerSize / 2 + root.rollShift : 0
        }
    }

    // Paper is opaque to clicks as well as to light. A scroll laid over another
    // screen -- the two panels are -- is otherwise only paint: nothing here
    // takes a press, so one aimed at its blank sheet goes straight through to
    // whatever is behind, and behind the panels are the diary's own rods, which
    // shut the diary and ask for the password again.
    //
    // Here rather than in each panel because a panel cannot reach this far: the
    // default property drops its children inside the viewport, which stops at
    // the margins, and the band that overlaps those rods is the sheet outside
    // them. Filling `root` rather than `paper` for the same reason -- the sheet
    // is inset by half a rod at each end, and those two halves are scroll too.
    //
    // Beneath the viewport and both rods, so the content and the grips are
    // still the first thing under the pointer where they are drawn.
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        cursorShape: Qt.ArrowCursor
    }

    // The window onto the page: it shrinks with the paper while the content
    // inside it holds still, so the text is covered rather than reflowed.
    // Clipping costs an offscreen pass, so it is only paid for while rolling.
    //
    // It keeps the margin on the fixed side and none on the travelling one: the
    // page has to stay legible right up to the edge of the sheet, or the last
    // line would vanish a margin ahead of the rod that is swallowing it.
    Item {
        id: viewport

        clip: root.rollProgress > 0
        anchors {
            fill: paper
            topMargin: root.horizontal ? root.crossMargin : root.alongMargin
            bottomMargin: root.horizontal ? root.crossMargin : 0
            leftMargin: root.horizontal ? root.alongMargin : root.crossMargin
            rightMargin: root.horizontal ? 0 : root.crossMargin
        }

        Item {
            id: paperContent

            x: 0
            y: 0
            width: root.horizontal ? root.openContentLength : viewport.width
            height: root.horizontal ? viewport.height : root.openContentLength
        }
    }

    // Top and bottom when upright, left and right when lying down. Placed
    // outright rather than anchored: the two arrangements share no edges, and
    // detaching an anchor by binding it to undefined is not a documented reset.
    Roller {
        x: 0
        y: 0
        width: root.rodWidth
        height: root.rodHeight
        alongY: root.horizontal
        inkColor: Theme.ink
        lineColor: Theme.rollLine
        rollColor: Theme.roll
    }

    // The travelling end: it winds the sheet up as it goes.
    Roller {
        x: root.travellingX
        y: root.travellingY
        width: root.rodWidth
        height: root.rodHeight
        alongY: root.horizontal
        inkColor: Theme.ink
        lineColor: Theme.rollLine
        rollColor: Theme.roll
    }

    RollerGrip {
        x: 0
        y: 0
        width: root.rodWidth
        height: root.rodHeight
        visible: root.closable
        description: root.closeDescription

        onActivated: root.closeRequested()
    }

    RollerGrip {
        x: root.travellingX
        y: root.travellingY
        width: root.rodWidth
        height: root.rodHeight
        visible: root.closable
        description: root.closeDescription

        onActivated: root.closeRequested()
    }

    // Winds the scroll up and holds the two rods together for a beat before
    // saying so: the pause is what makes the gesture read as finished.
    SequentialAnimation {
        id: rollShut

        NumberAnimation {
            target: root
            property: "rollProgress"
            to: 1
            duration: 750
            easing.type: Easing.InOutQuad
        }
        PauseAnimation { duration: 120 }
        ScriptAction { script: root.rolledShut() }
    }

    function close() {
        if (root.closing)
            return

        root.closing = true
        rollShut.start()
    }
}
