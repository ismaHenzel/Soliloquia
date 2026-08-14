"""Where the two files the app writes live on this machine.

The diary and the preferences sit in the same folder, and they used to learn
that folder from each other: `preferences.py` imported `default_data_file`
from `diary_store.py`, one QML-facing type reaching into another for a path.
They need the same answer, not each other.

This is not `core/`, which takes no Qt, and not `bridge/`, which is one file
per type the QML can see -- so it sits here, next to the module identity.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QStandardPaths


def default_data_file() -> Path:
    """The encrypted diary, in whatever the platform calls its app data folder."""

    base = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.AppDataLocation
    )

    return Path(base) / "diary.enc"


def default_preferences_file() -> Path:
    """The preferences, in the clear, beside the diary."""

    return default_data_file().parent / "preferences.json"
