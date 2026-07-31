import os

import pytest

from diario import crypto

# Must be set before Qt is loaded, which is why the Qt imports below live
# inside the fixtures rather than at module scope.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtGui import QGuiApplication

    return QGuiApplication.instance() or QGuiApplication([])


@pytest.fixture(autouse=True)
def fast_scrypt(monkeypatch):
    """Production SCRYPT_N (2**15) costs ~100ms a derivation; tests don't need it."""
    monkeypatch.setattr(crypto, "SCRYPT_N", 2**8)
