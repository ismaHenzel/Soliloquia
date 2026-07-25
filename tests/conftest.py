import pytest
from PySide6.QtCore import QCoreApplication

from diario import crypto


@pytest.fixture(scope="session")
def qapp():
    return QCoreApplication.instance() or QCoreApplication([])


@pytest.fixture(autouse=True)
def fast_scrypt(monkeypatch):
    """Production SCRYPT_N (2**15) takes ~100ms per derivation; tests don't need that."""
    monkeypatch.setattr(crypto, "SCRYPT_N", 2**8)
