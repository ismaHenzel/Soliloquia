import pytest

from diario.core import crypto


def test_encrypt_decrypt_roundtrip():
    salt = crypto.generate_salt()
    key = crypto.derive_key("segredo", salt)
    blob = crypto.encrypt(key, salt, "querido diário".encode())
    assert crypto.decrypt(key, blob) == "querido diário".encode()


def test_blob_starts_with_magic_and_version():
    salt = crypto.generate_salt()
    key = crypto.derive_key("s", salt)
    blob = crypto.encrypt(key, salt, b"x")
    assert blob[:4] == b"DIAR"
    assert blob[4:6] == (1).to_bytes(2, "big")


def test_extract_salt_matches():
    salt = crypto.generate_salt()
    key = crypto.derive_key("s", salt)
    blob = crypto.encrypt(key, salt, b"x")
    assert crypto.extract_salt(blob) == salt


def test_wrong_password_raises():
    salt = crypto.generate_salt()
    blob = crypto.encrypt(crypto.derive_key("certa", salt), salt, b"texto")
    with pytest.raises(crypto.DecryptionError):
        crypto.decrypt(crypto.derive_key("errada", salt), blob)


def test_tampered_blob_raises():
    salt = crypto.generate_salt()
    key = crypto.derive_key("s", salt)
    blob = bytearray(crypto.encrypt(key, salt, b"texto"))
    blob[-1] ^= 0x01
    with pytest.raises(crypto.DecryptionError):
        crypto.decrypt(key, bytes(blob))


def test_bad_magic_raises():
    with pytest.raises(crypto.InvalidFileFormatError):
        crypto.decrypt(b"k" * 32, b"NOPE" + b"\x00" * 60)


def test_unsupported_version_raises():
    with pytest.raises(crypto.InvalidFileFormatError):
        crypto.decrypt(b"k" * 32, b"DIAR" + (99).to_bytes(2, "big") + b"\x00" * 60)


def test_truncated_blob_raises():
    with pytest.raises(crypto.InvalidFileFormatError):
        crypto.extract_salt(b"DIAR\x00\x01curto")


def test_every_blob_is_unique():
    """Random nonce per call: same input must never produce the same blob."""
    salt = crypto.generate_salt()
    key = crypto.derive_key("s", salt)
    blobs = {crypto.encrypt(key, salt, b"a") for _ in range(50)}
    assert len(blobs) == 50
