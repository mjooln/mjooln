# Copyright 2020-2026 Vemund Halmø Aarstrand
# SPDX-License-Identifier: Apache-2.0

"""FIDO2 hmac-secret helpers for hardware-key protected key files
(e.g. YubiKey 5). Requires pip install mjooln[hardware-key] and a
connected FIDO2 device; operations prompt for touch (and PIN if set)."""

from typing import Any

try:
    from fido2.client import (
        ClientError,
        DefaultClientDataCollector,
        Fido2Client,
        UserInteraction,
    )
    from fido2.ctap2.extensions import HmacSecretExtension
    from fido2.hid import CtapHidDevice
    from fido2.server import Fido2Server
    from fido2.webauthn import (
        AttestationConveyancePreference,
        AttestedCredentialData,
        PublicKeyCredentialRpEntity,
    )

    _FIDO2_AVAILABLE = True
except ImportError:
    _FIDO2_AVAILABLE = False

from mjooln.core import CipherError

#: Relying-party id used for mjooln credentials
RP_ID = "mjooln.local"

#: Default WebAuthn user-verification requirement. The hmac-secret output
#: differs with/without UV, so the value used at enroll must be reused.
DEFAULT_UV = "discouraged"


def _require_fido2():
    """Raise CipherError with an install hint if fido2 isn't available."""
    if not _FIDO2_AVAILABLE:
        raise CipherError(
            "The 'fido2' package is required for hardware-key support. "
            "Install it with: pip install mjooln[hardware-key]"
        )


def is_available() -> bool:
    """True if fido2 is installed and a device with the hmac-secret
    extension is connected."""
    if not _FIDO2_AVAILABLE:
        return False
    try:
        _client(None)
        return True
    except CipherError:
        return False


def _client(pin: str | None) -> Any:
    """Return a Fido2Client for the first connected device supporting
    hmac-secret. Raises CipherError if none is found."""
    _require_fido2()

    class _Interaction(UserInteraction):
        """Console prompts for touch and PIN."""

        def prompt_up(self):
            print("Touch your security key...")

        def request_pin(self, permissions, rp_id):
            if pin is not None:
                return pin
            import getpass

            return getpass.getpass("Enter security key PIN: ")

        def request_uv(self, permissions, rp_id):
            return True

    for device in CtapHidDevice.list_devices():
        client = Fido2Client(
            device,
            client_data_collector=DefaultClientDataCollector(
                f"https://{RP_ID}"
            ),
            user_interaction=_Interaction(),
            extensions=[HmacSecretExtension(allow_hmac_secret=True)],
        )
        if "hmac-secret" in client.info.extensions:
            return client
    raise CipherError(
        "No FIDO2 device with the hmac-secret extension found. "
        "Insert a security key (e.g. YubiKey 5) and try again."
    )


def _server() -> Any:
    """Fido2Server for the mjooln relying party."""
    return Fido2Server(
        PublicKeyCredentialRpEntity(id=RP_ID, name="mjooln"),
        attestation=AttestationConveyancePreference.NONE,
    )


def enroll(
    pin: str | None = None, user_verification: str = DEFAULT_UV
) -> bytes:
    """Create an hmac-secret credential on the connected device and
    return it serialized (for storage in a key file). Prompts for touch."""
    client = _client(pin)
    server = _server()
    create_options, state = server.register_begin(
        {"id": b"mjooln", "name": "mjooln"},
        resident_key_requirement="discouraged",
        user_verification=user_verification,
        authenticator_attachment="cross-platform",
    )
    try:
        result = client.make_credential(
            {
                **create_options["publicKey"],
                "extensions": {"hmacCreateSecret": True},
            }
        )
    except ClientError as e:
        raise CipherError(f"Security key operation failed: {e}") from e
    if not result.client_extension_results.get("hmacCreateSecret"):
        raise CipherError(
            "Device did not create the credential with hmac-secret enabled"
        )
    try:
        auth_data = server.register_complete(state, result)
    except (ValueError, TypeError, KeyError) as e:
        raise CipherError(
            f"Device returned an invalid registration: {e}"
        ) from e
    if auth_data.credential_data is None:
        raise CipherError("Device returned no credential data")
    return bytes(auth_data.credential_data)


def derive(
    credential: bytes,
    salt: bytes,
    pin: str | None = None,
    user_verification: str = DEFAULT_UV,
) -> bytes:
    """Derive a stable 32-byte secret from *credential* and *salt* via
    the device's hmac-secret extension. Prompts for touch."""
    _require_fido2()
    try:
        credentials = [AttestedCredentialData(credential)]
    except (ValueError, TypeError, KeyError, IndexError) as e:
        raise CipherError(f"Invalid hardware credential: {e}") from e
    client = _client(pin)
    server = _server()
    try:
        request_options, state = server.authenticate_begin(
            credentials, user_verification=user_verification
        )
    except (ValueError, TypeError, KeyError) as e:
        raise CipherError(f"Invalid hardware credential: {e}") from e
    try:
        result = client.get_assertion(
            {
                **request_options["publicKey"],
                "extensions": {"hmacGetSecret": {"salt1": salt}},
            }
        ).get_response(0)
    except (ClientError, ValueError, TypeError) as e:
        raise CipherError(f"Security key operation failed: {e}") from e
    try:
        server.authenticate_complete(state, credentials, result)
    except ValueError as e:
        raise CipherError(
            "Security key returned an invalid assertion for this credential"
        ) from e
    output = result.client_extension_results.hmac_get_secret
    if output is None or output.output1 is None:
        raise CipherError("Device returned no hmac-secret output")
    return bytes(output.output1)
