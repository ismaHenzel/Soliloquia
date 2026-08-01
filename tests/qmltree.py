"""Reaching into a live QML tree from Python, for the tests that need to."""

import shiboken6
from PySide6.QtCore import (
    QCoreApplication,
    QEvent,
    QEventLoop,
    QObject,
    QPointF,
    Qt,
    QTimer,
)
from PySide6.QtGui import QMouseEvent


def find(root, matches):
    """The first object in the QML tree `matches` accepts, or None.

    `QObject`, not `object`. Sweeping with `object` asks PySide for every
    child whatever its type, which wraps things that are not QObjects at all
    -- a bare QMetaObject among them -- and leaves those wrappers behind in
    shiboken's address-to-wrapper map. A later engine allocated on the same
    freed memory was then handed one of them, which is how `rootObjects()[0]`
    could come back as a QMetaObject a dozen tests afterwards. Filtering by
    QObject never creates them. `isValid` covers the rest: a child whose C++
    half died mid-sweep raises from inside shiboken rather than returning.
    """
    return next(
        (
            child
            for child in root.findChildren(QObject)
            if shiboken6.isValid(child) and matches(child)
        ),
        None,
    )


def has_property(name):
    return lambda child: child.metaObject().indexOfProperty(name) >= 0


def spin(ms=400):
    """Runs the event loop so page-turn animations and deferred signals land."""
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def until(condition, timeout_ms=3000, slice_ms=25):
    """Spins only until `condition` holds.

    Waiting a fixed stretch instead would run past whatever the animation does
    next -- and after the scroll rolls shut, what comes next is the app leaving.
    """
    for _ in range(timeout_ms // slice_ms):
        if condition():
            return True
        spin(slice_ms)

    return False


def click(window, item):
    """A real press and release at the centre of `item`, in window coordinates.

    `QMetaObject.invokeMethod` on the signal would pass over the very thing
    that was broken: the bar floats on the text field, and the field used to
    take every click aimed at it.
    """
    centre = item.mapToScene(
        QPointF(item.property("width") / 2, item.property("height") / 2)
    )

    for kind, buttons in (
        (QEvent.Type.MouseButtonPress, Qt.MouseButton.LeftButton),
        (QEvent.Type.MouseButtonRelease, Qt.MouseButton.NoButton),
    ):
        QCoreApplication.sendEvent(
            window,
            QMouseEvent(
                kind,
                centre,
                centre,
                Qt.MouseButton.LeftButton,
                buttons,
                Qt.KeyboardModifier.NoModifier,
            ),
        )
