import QtQuick
import QtQuick.Shapes

// A rolled end of the scroll, drawn as line art: an outlined bar carrying the
// coil's layer lines, closed at each corner by the spiral of paper still
// wound around the rod.
Item {
    id: root

    required property color inkColor
    required property color lineColor
    required property color rollColor

    // Side rollers run top-to-bottom; top and bottom ones left-to-right.
    required property bool alongY

    readonly property real barLength: root.alongY ? root.height : root.width
    readonly property real barThickness: root.alongY ? root.width : root.height
    readonly property real capRadius: root.barThickness / 2
    readonly property real coilRadius: root.capRadius * 0.78

    // Cached rather than inlined: the 64-segment walk then runs once per
    // resize instead of once per binding evaluation.
    readonly property string leftCoil: root.spiral(root.capRadius, -1)
    readonly property string rightCoil: root.spiral(root.barLength - root.capRadius, 1)

    // The bar is always modelled lying down; a side roller is the same
    // drawing turned a quarter turn about its own centre.
    Shape {
        width: root.barLength
        height: root.barThickness
        anchors.centerIn: parent
        rotation: root.alongY ? 90 : 0
        visible: root.barLength >= root.barThickness
        preferredRendererType: Shape.CurveRenderer

        ShapePath {
            fillColor: root.rollColor
            strokeColor: root.inkColor
            strokeWidth: Math.max(1, root.barThickness * 0.045)
            joinStyle: ShapePath.RoundJoin
            startX: root.capRadius
            startY: 0

            PathLine {
                x: root.barLength - root.capRadius
                y: 0
            }
            PathArc {
                x: root.barLength - root.capRadius
                y: root.barThickness
                radiusX: root.capRadius
                radiusY: root.capRadius
            }
            PathLine {
                x: root.capRadius
                y: root.barThickness
            }
            PathArc {
                x: root.capRadius
                y: 0
                radiusX: root.capRadius
                radiusY: root.capRadius
            }
        }

        // Layer lines along the coil.
        ShapePath {
            fillColor: "transparent"
            strokeColor: root.lineColor
            strokeWidth: Math.max(1, root.barThickness * 0.03)
            startX: root.capRadius
            startY: root.barThickness * 0.3

            PathLine {
                x: root.barLength - root.capRadius
                y: root.barThickness * 0.3
            }
            PathMove {
                x: root.capRadius
                y: root.barThickness * 0.52
            }
            PathLine {
                x: root.barLength - root.capRadius
                y: root.barThickness * 0.52
            }
            PathMove {
                x: root.capRadius
                y: root.barThickness * 0.72
            }
            PathLine {
                x: root.barLength - root.capRadius
                y: root.barThickness * 0.72
            }
        }

        ShapePath {
            fillColor: "transparent"
            strokeColor: root.inkColor
            strokeWidth: Math.max(1, root.coilRadius * 0.14)
            capStyle: ShapePath.RoundCap

            PathSvg { path: root.leftCoil }
        }

        ShapePath {
            fillColor: "transparent"
            strokeColor: root.inkColor
            strokeWidth: Math.max(1, root.coilRadius * 0.14)
            capStyle: ShapePath.RoundCap

            PathSvg { path: root.rightCoil }
        }
    }

    // Two and a bit turns of paper still wound around the rod, as an SVG
    // path: Shape accepts PathSvg but not PathPolyline.
    function spiral(cx: real, direction: int): string {
        const steps = 64
        let commands = ""
        for (let i = 0; i <= steps; ++i) {
            const t = i / steps
            const angle = direction * t * 2.4 * Math.PI
            const rad = root.coilRadius * (1.0 - 0.78 * t)
            const x = cx + rad * Math.cos(angle)
            const y = root.capRadius + rad * Math.sin(angle)
            commands += (i === 0 ? "M" : "L") + x.toFixed(2) + " " + y.toFixed(2) + " "
        }
        return commands
    }
}
