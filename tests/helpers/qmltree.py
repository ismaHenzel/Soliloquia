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
from PySide6.QtGui import QKeyEvent, QMouseEvent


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
    return next(iter(find_all(root, matches)), None)


def find_all(root, matches):
    """Every object in the QML tree `matches` accepts, in the order swept.

    The same sweep as `find`, for the same reasons -- see above.
    """
    return [
        child
        for child in root.findChildren(QObject)
        if shiboken6.isValid(child) and matches(child)
    ]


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
    click_at(
        window,
        item.mapToScene(
            QPointF(item.property("width") / 2, item.property("height") / 2)
        ),
    )


def click_at(window, centre):
    """The same click, aimed at a point rather than at an item.

    What a press does where nothing is drawn cannot be asked of an item: the
    whole question is which of the things stacked there answers for it.
    """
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


def key_press(window, key):
    """A real press and release of `key`, sent to `window`.

    Calling the function a `Shortcut` happens to invoke proves the function
    works, not that the `Shortcut` is wired to the key at all -- a `Shortcut`
    that lost its `sequence`, or was deleted outright, would leave a test that
    only calls the function green.
    """
    for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
        QCoreApplication.sendEvent(
            window, QKeyEvent(kind, key, Qt.KeyboardModifier.NoModifier)
        )


def cursor_at(window, point):
    """The shape the window shows once the pointer has been moved to `point`.

    Which item is under the pointer is the same question a press asks, and it
    is answered separately: an item can let a press through and still change
    the cursor, or take the press and leave the cursor to whatever is beneath.
    """
    QCoreApplication.sendEvent(
        window,
        QMouseEvent(
            QEvent.Type.MouseMove,
            point,
            point,
            Qt.MouseButton.NoButton,
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
        ),
    )
    spin(50)

    return window.cursor().shape()
