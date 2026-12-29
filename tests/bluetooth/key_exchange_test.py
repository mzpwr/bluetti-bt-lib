import asyncio
import logging
import unittest

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

from bluetti_bt_lib import DeviceReader
from bluetti_bt_lib.base_devices import BaseDeviceV1
from bluetti_bt_lib.bluetooth.device_connection import DeviceConnection
from bluetti_bt_lib.bluetooth.device_reader import DeviceReaderConfig
from bluetti_bt_lib.bluetooth.encryption import (
    BluettiEncryption,
    KEX_MAGIC,
    Message,
    MessageType,
    der_to_raw_ecdsa,
    generate_keypair,
    hexsum,
    pubkey_to_bytes,
    raw_ecdsa_to_der,
    verify_and_extract_signed_data,
)


class WriteCapturingClient:
    def __init__(self):
        self.writes = []

    async def write_gatt_char(self, uuid, data):
        self.writes.append(bytes(data))


def wrap_encrypted(encryption, body: bytes) -> bytes:
    plain = KEX_MAGIC + body + hexsum(body, 2)
    key, _ = encryption.getKeyIv()
    return encryption.aes_encrypt(plain, key, None)


class TestInBandKeyExchange(unittest.IsolatedAsyncioTestCase):
    def make_reader(self):
        reader = DeviceReader(
            "00:11:00:11:00:11",
            BaseDeviceV1(),
            asyncio.Future,
            config=DeviceReaderConfig(use_encryption=True),
        )
        reader.client = WriteCapturingClient()
        reader.encryption.unsecure_aes_key = bytes(16)
        reader.encryption.unsecure_aes_iv = bytes(16)
        reader.encryption.secure_aes_key = bytes(range(16))
        return reader

    async def test_challenge_inside_encrypted_channel_refreshes_iv(self):
        reader = self.make_reader()
        stale_iv = reader.encryption.unsecure_aes_iv
        frame = wrap_encrypted(reader.encryption, bytes([1, 4, 9, 8, 7, 6]))

        await reader._notification_handler(0, bytearray(frame))

        self.assertNotEqual(reader.encryption.unsecure_aes_iv, stale_iv)
        self.assertEqual(reader.notify_response, bytearray())
        self.assertEqual(len(reader.client.writes), 1)

    async def test_unknown_key_exchange_type_is_not_forwarded(self):
        reader = self.make_reader()
        frame = wrap_encrypted(reader.encryption, bytes([9, 4, 9, 8, 7, 6]))

        await reader._notification_handler(0, bytearray(frame))

        self.assertEqual(reader.notify_response, bytearray())
        self.assertEqual(reader.client.writes, [])

    async def test_reset_clears_unsecure_key_and_iv(self):
        reader = self.make_reader()
        reader.encryption.reset()
        self.assertIsNone(reader.encryption.peer_pubkey)
        self.assertIsNone(reader.encryption.secure_aes_key)
        self.assertIsNone(reader.encryption.unsecure_aes_key)
        self.assertIsNone(reader.encryption.unsecure_aes_iv)

    def test_verify_checksum_returns_bool_and_rejects_bad_or_short_frames(self):
        body = bytes([MessageType.CHALLENGE.value, 4, 1, 2, 3, 4])
        valid = Message(KEX_MAGIC + body + hexsum(body, 2))
        self.assertTrue(valid.verify_checksum())

        bad_crc = Message(KEX_MAGIC + body + b"\x00\x00")
        self.assertFalse(bad_crc.verify_checksum())

        short = Message(KEX_MAGIC + b"\x01")
        self.assertFalse(short.verify_checksum())

        empty_body = Message(KEX_MAGIC + b"\x00\x00")
        with self.assertRaises(ValueError):
            _ = empty_body.type

    async def test_corrupted_pre_key_checksum_is_dropped_by_connection_and_reader(self):
        body = bytes([MessageType.CHALLENGE.value, 4, 1, 2, 3, 4])
        corrupt = bytearray(KEX_MAGIC + body + b"\xde\xad")

        reader = self.make_reader()
        await reader._notification_handler(0, corrupt)
        self.assertEqual(reader.client.writes, [])

        conn = DeviceConnection("AA:BB:CC:DD:EE:FF", use_encryption=True)
        conn._client = WriteCapturingClient()
        await conn._on_notification(0, corrupt)
        self.assertEqual(conn._client.writes, [])

    async def test_unknown_pre_key_message_type_does_not_raise_in_reader(self):
        body = bytes([99, 4, 1, 2, 3, 4])
        frame = bytearray(KEX_MAGIC + body + hexsum(body, 2))
        reader = self.make_reader()
        await reader._notification_handler(0, frame)
        self.assertEqual(reader.client.writes, [])

    def test_raw_ecdsa_to_der_supports_raw_and_der_signatures(self):
        priv = ec.generate_private_key(ec.SECP256R1())
        pub = priv.public_key()
        payload = b"bluetti-test-payload"
        der_sig = priv.sign(payload, ec.ECDSA(hashes.SHA256()))
        raw_sig = der_to_raw_ecdsa(der_sig)

        # Standard 64-byte raw signature -> DER
        converted = raw_ecdsa_to_der(raw_sig)
        pub.verify(converted, payload, ec.ECDSA(hashes.SHA256()))

        # Already DER-encoded signature (variable length 70-72 bytes) -> DER
        passthrough = raw_ecdsa_to_der(der_sig)
        pub.verify(passthrough, payload, ec.ECDSA(hashes.SHA256()))

        # DER signature padded with trailing zeros -> DER
        padded = raw_ecdsa_to_der(der_sig + b"\x00\x00")
        pub.verify(padded, payload, ec.ECDSA(hashes.SHA256()))

        # Invalid odd-length garbage -> ValueError
        with self.assertRaises(ValueError):
            raw_ecdsa_to_der(b"\x01\x02\x03")

    def test_verify_and_extract_signed_data_rejects_short_or_missing_suffix(self):
        with self.assertRaises(ValueError):
            verify_and_extract_signed_data(b"\x00" * 64, b"\x00" * 16)
        with self.assertRaises(ValueError):
            verify_and_extract_signed_data(b"\x00" * 128, None)

    def test_no_aes_key_or_iv_material_is_logged(self):
        enc = BluettiEncryption()
        peer_pub, _ = generate_keypair()
        enc.peer_pubkey = peer_pub
        enc.my_pubkey, enc.my_privkey = generate_keypair()

        challenge_body = bytes([MessageType.CHALLENGE.value, 4, 0x11, 0x22, 0x33, 0x44])
        challenge_msg = Message(
            KEX_MAGIC + challenge_body + hexsum(challenge_body, 2)
        )
        accepted_body = bytes([MessageType.PUBKEY_ACCEPTED.value, 1, 0x00])
        accepted_msg = Message(
            KEX_MAGIC + accepted_body + hexsum(accepted_body, 2)
        )

        with self.assertLogs(
            "bluetti_bt_lib.bluetooth.encryption", level=logging.DEBUG
        ) as cm:
            enc.msg_challenge(challenge_msg)
            enc.msg_key_accepted(accepted_msg)
            ciphertext = enc.aes_encrypt(b"secret-payload", enc.secure_aes_key, None)
            enc.aes_decrypt(ciphertext, enc.secure_aes_key, None)

        combined_logs = "\n".join(cm.output)
        self.assertNotIn(enc.unsecure_aes_iv.hex(), combined_logs)
        self.assertNotIn(enc.unsecure_aes_key.hex(), combined_logs)
        self.assertNotIn(enc.secure_aes_key.hex(), combined_logs)
        self.assertNotIn(b"secret-payload".hex(), combined_logs)
