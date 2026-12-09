"""A phone for the passkey tests: it makes a real P-256 key and answers the site the way a phone's
fingerprint or face does, so py_webauthn checks real signatures."""

import hashlib
import json
import os
import struct

import cbor2
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from webauthn.helpers import base64url_to_bytes, bytes_to_base64url

USER_PRESENT = 0x01
USER_VERIFIED = 0x04
HAS_KEY = 0x40


class Phone:
	def __init__(self, rp_id: str, origin: str):
		self.rp_id = rp_id
		self.origin = origin
		self.key = ec.generate_private_key(ec.SECP256R1())
		self.credential_id = os.urandom(16)
		self.user_handle = b""
		self.counter = 0

	def create(self, options: dict) -> dict:
		"""Make the passkey for the site's registration options."""
		self.user_handle = base64url_to_bytes(options["user"]["id"])
		numbers = self.key.public_key().public_numbers()
		cose_key = cbor2.dumps(
			{1: 2, 3: -7, -1: 1, -2: numbers.x.to_bytes(32, "big"), -3: numbers.y.to_bytes(32, "big")}
		)
		authenticator_data = (
			self._authenticator_data(USER_PRESENT | USER_VERIFIED | HAS_KEY)
			+ bytes(16)
			+ struct.pack(">H", len(self.credential_id))
			+ self.credential_id
			+ cose_key
		)
		attestation = cbor2.dumps({"fmt": "none", "attStmt": {}, "authData": authenticator_data})
		return self._credential(
			{
				"clientDataJSON": self._client_data("webauthn.create", options["challenge"]),
				"attestationObject": bytes_to_base64url(attestation),
				"transports": ["internal"],
			}
		)

	def sign_in(self, options: dict, verified: bool = True, counter: int | None = None) -> dict:
		"""Answer the site's login options; verified=False is a tap without finger or face."""
		self.counter = self.counter + 1 if counter is None else counter
		flags = USER_PRESENT | (USER_VERIFIED if verified else 0)
		authenticator_data = self._authenticator_data(flags)
		client_data = self._client_data("webauthn.get", options["challenge"])
		signed = authenticator_data + hashlib.sha256(base64url_to_bytes(client_data)).digest()
		signature = self.key.sign(signed, ec.ECDSA(hashes.SHA256()))
		return self._credential(
			{
				"clientDataJSON": client_data,
				"authenticatorData": bytes_to_base64url(authenticator_data),
				"signature": bytes_to_base64url(signature),
				"userHandle": bytes_to_base64url(self.user_handle),
			}
		)

	def _authenticator_data(self, flags: int) -> bytes:
		rp_hash = hashlib.sha256(self.rp_id.encode()).digest()
		return rp_hash + bytes([flags]) + struct.pack(">I", self.counter)

	def _client_data(self, kind: str, challenge: str) -> str:
		data = {"type": kind, "challenge": challenge, "origin": self.origin, "crossOrigin": False}
		return bytes_to_base64url(json.dumps(data).encode())

	def _credential(self, response: dict) -> dict:
		credential_id = bytes_to_base64url(self.credential_id)
		return {
			"id": credential_id,
			"rawId": credential_id,
			"type": "public-key",
			"response": response,
			"clientExtensionResults": {},
			"authenticatorAttachment": "platform",
		}
