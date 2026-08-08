// The mask reaches the stencil's id from inside `layer.effect`, which is a
// component of its own: bound scope is what makes that legal.
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Effects
import Diario

// A tool left on the desk beside the scroll. Gold and dim like the page-turn
// chevrons, because it is furniture of the desk rather than something written
// on the paper -- but always on show, unlike them: a panel nobody can find
// without knowing its shortcut is a panel nobody finds.
Item {
    id: root

    required property url source
    required property string description

    signal activated()

    implicitWidth: 40
    implicitHeight: 40

    // How far the glyph is held off the plate's edge. The plate has to read as
    // something the tool was set down on, and it stops doing that the moment
    // the strokes run into the corners.
    readonly property real inset: 3
    readonly property real glyphSize: root.implicitWidth - 2 * root.inset

    Accessible.role: Accessible.Button
    Accessible.name: root.description
    Accessible.onPressAction: root.activated()

    // A plate of shadow for the tool to sit on. The desk is a photograph and
    // the glyph is thin gold line art laid over it: where the wave breaks pale
    // the strokes had almost nothing to stand against. Dark enough to lift
    // them off it, translucent enough that the wave still runs underneath --
    // an opaque tile would be a widget dropped on a picture.
    Rectangle {
        anchors.fill: parent
        radius: width * 0.26
        color: Qt.rgba(0, 0, 0, hover.hovered ? 0.42 : 0.3)

        Behavior on color { ColorAnimation { duration: 150 } }
    }

    // The icons are black strokes on nothing, and the desk is nearly black too,
    // so the icon is never drawn: it is the stencil, and what gets painted
    // through it is a sheet of the diary's own gold. Colorizing the black
    // instead comes back black -- the effect keeps the luminance it is given,
    // and a black stroke has none to keep.
    Image {
        id: stencil

        anchors.fill: parent
        anchors.margins: root.inset
        source: root.source

        // Asked for at twice the size it is drawn: these are 512-point icons
        // and a straight downscale comes back with the strokes crumbling.
        sourceSize.width: 2 * root.glyphSize
        sourceSize.height: 2 * root.glyphSize
        fillMode: Image.PreserveAspectFit
        asynchronous: true
        visible: false
        layer.enabled: true

        onStatusChanged: if (stencil.status === Image.Error)
                             console.warn("desk tool icon failed to load:",
                                          stencil.source)
    }

    Rectangle {
        anchors.fill: parent
        anchors.margins: root.inset
        color: Theme.gold
        opacity: hover.hovered ? 1 : 0.75

        layer.enabled: true
        layer.effect: MultiEffect {
            maskEnabled: true
            maskSource: stencil
        }

        Behavior on opacity { NumberAnimation { duration: 150 } }
    }

    HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
    TapHandler { onTapped: root.activated() }
}
