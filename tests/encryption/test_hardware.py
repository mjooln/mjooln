# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

from types import SimpleNamespace

import pytest

pytest.importorskip("fido2")

from fido2.client import ClientError  # noqa: E402

from mjooln import CipherError  # noqa: E402
from mjooln.encryption import hardware  # noqa: E402


class _Server:
    def __init__(self, complete_error=None):
        self.complete_error = complete_error
        self.complete_calls = []
        self.begin_uv = None

    def authenticate_begin(self, credentials, user_verification=None):
        self.begin_uv = user_verification
        return {"publicKey": {}}, "state"

    def authenticate_complete(self, state, credentials, response):
        self.complete_calls.append(state)
        if self.complete_error:
            raise self.complete_error


class _Client:
    def __init__(self, error=None):
        self.error = error

    def get_assertion(self, options):
        if self.error:
            raise self.error
        output = SimpleNamespace(output1=b"\x01" * 32)
        response = SimpleNamespace(
            client_extension_results=SimpleNamespace(hmac_get_secret=output)
        )
        return SimpleNamespace(get_response=lambda i: response)


@pytest.fixture
def stub_credential(monkeypatch):
    monkeypatch.setattr(
        hardware, "AttestedCredentialData", lambda credential: credential
    )


def _install(monkeypatch, client, server):
    monkeypatch.setattr(hardware, "_client", lambda pin: client)
    monkeypatch.setattr(hardware, "_server", lambda: server)


def test_derive_verifies_assertion(monkeypatch, stub_credential):
    server = _Server()
    _install(monkeypatch, _Client(), server)
    assert hardware.derive(b"cred", b"salt") == b"\x01" * 32
    assert server.complete_calls == ["state"]
    assert server.begin_uv == hardware.DEFAULT_UV


def test_derive_passes_user_verification(monkeypatch, stub_credential):
    server = _Server()
    _install(monkeypatch, _Client(), server)
    hardware.derive(b"cred", b"salt", user_verification="required")
    assert server.begin_uv == "required"


def test_derive_invalid_assertion_fails(monkeypatch, stub_credential):
    server = _Server(complete_error=ValueError("Invalid signature."))
    _install(monkeypatch, _Client(), server)
    with pytest.raises(CipherError, match="invalid assertion"):
        hardware.derive(b"cred", b"salt")


def test_derive_client_error_becomes_cipher_error(monkeypatch, stub_credential):
    client = _Client(error=ClientError(ClientError.ERR.TIMEOUT))
    _install(monkeypatch, client, _Server())
    with pytest.raises(CipherError, match="Security key operation failed"):
        hardware.derive(b"cred", b"salt")


# Security review F6: malformed slot data raises CipherError, so a bad
# hardware slot cannot stop KeyFile.unlock() from trying the next slot.


def test_derive_unparseable_credential_is_cipher_error(monkeypatch):
    _install(monkeypatch, _Client(), _Server())
    with pytest.raises(CipherError, match="Invalid hardware credential"):
        hardware.derive(b"\x00\x01not a credential", b"\x00" * 32)


def test_derive_begin_error_is_cipher_error(monkeypatch, stub_credential):
    class BadServer(_Server):
        def authenticate_begin(self, credentials, user_verification=None):
            raise ValueError("bad credential")

    _install(monkeypatch, _Client(), BadServer())
    with pytest.raises(CipherError, match="Invalid hardware credential"):
        hardware.derive(b"cred", b"salt")


def test_derive_client_value_error_is_cipher_error(
    monkeypatch, stub_credential
):
    _install(monkeypatch, _Client(error=ValueError("bad salt")), _Server())
    with pytest.raises(CipherError, match="Security key operation failed"):
        hardware.derive(b"cred", b"salt")
