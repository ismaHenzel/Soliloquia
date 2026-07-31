"""Encryption primitives: scrypt key derivation + AES-256-GCM sealing.

Blob layout: MAGIC(4) | VERSION(2, big-endian) | salt(16) | nonce(12) | ciphertext+tag.
"""

from __future__ import annotations

import os
import struct

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAGIC = b"DIAR"
VERSION = 1
SALT_SIZE = 16
NONCE_SIZE = 12
KEY_SIZE = 32
GCM_TAG_SIZE = 16

# ~100ms on a modern desktop: deliberate cost against brute force.
SCRYPT_N = 2**15
SCRYPT_R = 8
SCRYPT_P = 1

_HEADER = struct.Struct(">4sH")


class InvalidFileFormatError(Exception):
    """The blob is not a diary file (bad magic/version or truncated)."""


class DecryptionError(Exception):
    """Wrong password or tampered file (GCM authentication failed)."""


def generate_salt() -> bytes:
    return os.urandom(SALT_SIZE)


def derive_key(password: str, salt: bytes) -> bytes:
    kdf = Scrypt(salt=salt, length=KEY_SIZE, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P)
    return kdf.derive(password.encode("utf-8"))


def encrypt(key: bytes, salt: bytes, plaintext: bytes) -> bytes:
    nonce = os.urandom(NONCE_SIZE)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, None)
    return _HEADER.pack(MAGIC, VERSION) + salt + nonce + ciphertext


def extract_salt(blob: bytes) -> bytes:
    _validate_header(blob)
    return blob[_HEADER.size : _HEADER.size + SALT_SIZE]


def decrypt(key: bytes, blob: bytes) -> bytes:
    _validate_header(blob)
    offset = _HEADER.size + SALT_SIZE
    nonce = blob[offset : offset + NONCE_SIZE]
    ciphertext = blob[offset + NONCE_SIZE :]
    try:
        return AESGCM(key).decrypt(nonce, ciphertext, None)
    except InvalidTag as exc:
        raise DecryptionError("wrong password or corrupted file") from exc


def _validate_header(blob: bytes) -> None:
    if len(blob) < _HEADER.size + SALT_SIZE + NONCE_SIZE + GCM_TAG_SIZE:
        raise InvalidFileFormatError("file too short")
    magic, version = _HEADER.unpack_from(blob)
    if magic != MAGIC:
        raise InvalidFileFormatError("bad magic")
    if version != VERSION:
        raise InvalidFileFormatError(f"unsupported version {version}")
