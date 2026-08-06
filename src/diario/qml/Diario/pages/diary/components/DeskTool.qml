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

    implicitWidth: 32
    implicitHeight: 32

    Accessible.role: Accessible.Button
    Accessible.name: root.description
    Accessible.onPressAction: root.activated()

    // The icons are black strokes on nothing, and the desk is nearly black too,
    // so the icon is never drawn: it is the stencil, and what gets painted
    // through it is a sheet of the diary's own gold. Colorizing the black
    // instead comes back black -- the effect keeps the luminance it is given,
    // and a black stroke has none to keep.
    Image {
        id: stencil

        anchors.fill: parent
        source: root.source

        // Asked for at twice the size it is drawn: these are 512-point icons
        // and a straight downscale to 28 comes back with the strokes crumbling.
        sourceSize.width: 2 * root.implicitWidth
        sourceSize.height: 2 * root.implicitHeight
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
