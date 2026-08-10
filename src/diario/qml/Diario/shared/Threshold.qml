pragma ComponentBehavior: Bound

import QtQuick
import Diario

// The shape every full-window screen shares: a backdrop dimmed behind a scroll
// lying on its side, which unrolls itself on arrival and shakes when what was
// typed into it was refused.
//
// It knows nothing about passwords, about the store, or about which screen it
// is. What goes inside is the caller's, and so is the decision that something
// was wrong -- this only knows how to say so with a movement.
Item {
    id: root

    required property url background

    // The sheet's height. The default is the unlock scroll's; a screen with
    // more in it raises this rather than re-deriving the proportion.
    property real sheetHeight: 280

    // Both rods become a way out when the caller wants one.
    property bool closable: false
    property string closeDescription: ""

    default property alias content: form.data

    // Raised once the two rods have met, for the caller to leave by.
    signal rolledShut()

    function shake() {
        shakeAnim.restart()
    }

    Image {
        id: backdrop

        anchors.fill: parent
        source: root.background
        sourceSize.width: root.width
        sourceSize.height: root.height
        fillMode: Image.PreserveAspectCrop
        asynchronous: true

        onStatusChanged: if (backdrop.status === Image.Error)
                             console.warn("threshold backdrop failed to load:",
                                          backdrop.source)
    }

    Rectangle {
        anchors.fill: parent
        color: Theme.scrim
        opacity: 0.45
    }

    Parchment {
        id: scroll

        horizontal: true
        rollProgress: 1
        closable: root.closable
        closeDescription: root.closeDescription
        anchors.centerIn: parent
        width: Math.min(parent.width * 0.62, 560)

        // The fixed height is the intended proportion; the second term only
        // takes over if the form ever outgrows it.
        height: Math.max(root.sheetHeight, form.implicitHeight + 120)
        transform: Translate { id: shakeShift }

        Component.onCompleted: unroll.start()

        // The scroll may still be opening when a rod is tapped, and both
        // animations drive the same number: the entrance has to give way.
        onCloseRequested: {
            unroll.stop()
            scroll.close()
        }
        onRolledShut: root.rolledShut()

        Column {
            id: form

            // An Enter landing mid-animation would act and swap the screen
            // underneath, and the closing would arrive afterwards.
            enabled: !scroll.closing
            anchors.centerIn: parent
            spacing: 10
        }
    }

    // The scroll opens itself: arriving from a screen just closed this carries
    // that gesture through, and on a cold start it is the app's first breath.
    NumberAnimation {
        id: unroll

        target: scroll
        property: "rollProgress"
        to: 0
        duration: 700
        easing.type: Easing.OutQuad
    }

    SequentialAnimation {
        id: shakeAnim

        loops: 2

        NumberAnimation {
            target: shakeShift
            property: "x"
            from: 0
            to: -10
            duration: 40
        }
        NumberAnimation {
            target: shakeShift
            property: "x"
            from: -10
            to: 10
            duration: 80
        }
        NumberAnimation {
            target: shakeShift
            property: "x"
            from: 10
            to: 0
            duration: 40
        }
    }
}
