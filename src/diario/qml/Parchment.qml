import QtQuick

Item {
    id: root
    width: 600
    height: 760

    property bool horizontal: false
    property int rollerSize: 46
    readonly property Item contentArea: content

    // Drop shadow on the desk.
    Rectangle {
        x: paper.x + 8
        y: paper.y + 10
        width: paper.width
        height: paper.height
        radius: 8
        color: "#55000000"
    }

    ShaderEffect {
        id: paper
        anchors.fill: parent
        anchors.topMargin: root.horizontal ? 0 : root.rollerSize / 2
        anchors.bottomMargin: root.horizontal ? 0 : root.rollerSize / 2
        anchors.leftMargin: root.horizontal ? root.rollerSize / 2 : 0
        anchors.rightMargin: root.horizontal ? root.rollerSize / 2 : 0
        fragmentShader: "parchment.frag.qsb"
    }

    component Roller: Rectangle {
        radius: root.rollerSize / 2
        gradient: Gradient {
            orientation: root.horizontal ? Gradient.Horizontal
                                         : Gradient.Vertical
            GradientStop { position: 0.0; color: "#a8874e" }
            GradientStop { position: 0.35; color: "#d9bc82" }
            GradientStop { position: 0.65; color: "#8a6b3c" }
            GradientStop { position: 1.0; color: "#5e4726" }
        }
    }

    Roller {
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: root.horizontal ? undefined : parent.right
        anchors.bottom: root.horizontal ? parent.bottom : undefined
        width: root.horizontal ? root.rollerSize : undefined
        height: root.horizontal ? undefined : root.rollerSize
    }

    Roller {
        anchors.bottom: parent.bottom
        anchors.right: parent.right
        anchors.left: root.horizontal ? undefined : parent.left
        anchors.top: root.horizontal ? parent.top : undefined
        width: root.horizontal ? root.rollerSize : undefined
        height: root.horizontal ? undefined : root.rollerSize
    }

    Item {
        id: content
        anchors.fill: paper
        anchors.margins: 34
        anchors.topMargin: root.horizontal ? 24 : 42
        anchors.bottomMargin: root.horizontal ? 24 : 42
    }
}
