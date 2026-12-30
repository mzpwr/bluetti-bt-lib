import asyncio
import logging
from typing import Any
import async_timeout
from bleak import BleakClient
from bleak.exc import BleakError
from cryptography.exceptions import InvalidSignature

from ..const import NOTIFY_UUID, WRITE_UUID
from ..base_devices import BluettiDevice
from ..registers import WriteableRegister
from ..utils.privacy import mac_loggable
from .device_connection import DeviceConnection
from .encryption import AES_BLOCK_SIZE, BluettiEncryption, Message, MessageType


class DeviceWriterConfig:
    def __init__(
        self,
        timeout: int = 15,
        use_encryption: bool = False,
        ack_timeout: float = 2.0,
    ) -> None:
        self.timeout = timeout
        self.use_encryption = use_encryption
        self.ack_timeout = ack_timeout


class DeviceWriter:
    def __init__(
        self,
        bleak_client: BleakClient | None,
        bluetti_device: BluettiDevice,
        config: DeviceWriterConfig | None = None,
        lock: asyncio.Lock | None = None,
        connection: DeviceConnection | None = None,
    ) -> None:
        self.client = bleak_client
        self.bluetti_device = bluetti_device
        self.config = config if config is not None else DeviceWriterConfig()
        self.polling_lock = lock if lock is not None else asyncio.Lock()
        self.connection = connection
        self._encryption = BluettiEncryption()
        self._encrypted_buffer = bytearray()
        self._handshake_complete: asyncio.Event | None = None
        self._ack_buffer = bytearray()
        self._ack_future: asyncio.Future[bytes] | None = None
        self._current_command: WriteableRegister | None = None
        self._registered_shared_callback = False
        self._subscribed_plain_notify = False

        if connection is not None:
            address = connection.address
        elif bleak_client is not None:
            address = bleak_client.address
        else:
            address = "?"

        self.logger = logging.getLogger(
            f"{__name__}.{mac_loggable(address).replace(':', '_')}"
        )

    async def write(self, field: str, value: Any) -> bool:
        command = self._build_write_command(field, value)
        if command is None:
            return False

        async with self.polling_lock:
            try:
                async with async_timeout.timeout(self.config.timeout):
                    await self._connect_if_needed()
                    command_bytes = await self._prepare_command_bytes(bytes(command))
                    client = self._active_client()
                    if client is None:
                        self.logger.error("No active BLE client for write")
                        return False
                    await_ack = await self._prepare_ack_listener(client, command)
                    await client.write_gatt_char(WRITE_UUID, command_bytes)
                    if await_ack:
                        return await self._await_write_ack(command)
                    self.logger.debug("Write successful")
                    return True
            except TimeoutError:
                self.logger.warning("Timeout writing to device")
                if self.connection is not None and hasattr(
                    self.connection, "invalidate_services_cache"
                ):
                    self.connection.invalidate_services_cache()
                return False
            except BleakError as err:
                self.logger.warning("Bleak error: %s", err)
                if self.connection is not None and hasattr(
                    self.connection, "invalidate_services_cache"
                ):
                    self.connection.invalidate_services_cache()
                return False
            except Exception as err:
                self.logger.warning("Unknown error: %s", err)
                return False
            finally:
                await self._cleanup()

    def _build_write_command(self, field: str, value: Any) -> Any:
        """Validate field and build the Modbus write command. Returns None if invalid."""
        if field not in [f.name for f in self.bluetti_device.fields]:
            self.logger.error("Field not supported: %s", field)
            return None
        command = self.bluetti_device.build_write_command(field, value)
        if command is None:
            self.logger.error("Field is not writeable: %s", field)
        return command

    def _active_client(self) -> BleakClient | None:
        """Return the BleakClient to use — shared connection or own client."""
        if self.connection is not None:
            return self.connection.client
        return self.client

    async def _connect_if_needed(self) -> None:
        if self.connection is not None:
            if not await self.connection.ensure_connected():
                raise BleakError("Could not connect to device via shared connection")
        elif self.client is not None:
            if not self.client.is_connected:
                self.logger.debug("Connecting to device")
                await self.client.connect()
        else:
            raise BleakError("No BLE client or DeviceConnection provided")

    async def _prepare_command_bytes(self, raw_bytes: bytes) -> bytes:
        """Return command bytes ready to send: plain or AES-encrypted."""
        if not self.config.use_encryption:
            return raw_bytes
        if self.connection is not None:
            return self._encrypt_with_shared_session(raw_bytes)
        await self._complete_encryption_handshake()
        return self._encrypt_with_own_session(raw_bytes)

    def _encrypt_with_shared_session(self, data: bytes) -> bytes:
        """Encrypt using the session key already established by DeviceConnection."""
        enc = self.connection.encryption
        return enc.aes_encrypt(data, enc.secure_aes_key, None)

    def _encrypt_with_own_session(self, data: bytes) -> bytes:
        """Encrypt using the session key established by this writer's own handshake."""
        return self._encryption.aes_encrypt(
            data, self._encryption.secure_aes_key, None
        )

    async def _complete_encryption_handshake(self) -> None:
        """Subscribe to BLE notifications and wait until ECDH key exchange is complete."""
        self._encryption.reset()
        self._encrypted_buffer.clear()
        self._handshake_complete = asyncio.Event()
        await self.client.start_notify(NOTIFY_UUID, self._on_encryption_message)
        self.logger.debug("Waiting for encryption handshake")
        try:
            await asyncio.wait_for(self._handshake_complete.wait(), timeout=12)
        except asyncio.TimeoutError:
            raise TimeoutError("Encryption handshake timed out")
        self.logger.debug("Encryption handshake complete")

    async def _prepare_ack_listener(
        self, client: BleakClient, command: WriteableRegister
    ) -> bool:
        """Prepare notification listener for Modbus 0x06 write echo (Issue #105)."""
        self._current_command = command
        self._ack_buffer.clear()
        self._ack_future = None
        self._registered_shared_callback = False

        if self.config.ack_timeout <= 0:
            return False

        if self.connection is not None:
            if not hasattr(self.connection, "set_data_callback"):
                return False
            if hasattr(self.connection, "clear_buffer"):
                self.connection.clear_buffer()
            self._ack_future = asyncio.get_running_loop().create_future()
            self.connection.set_data_callback(self._on_write_response)
            self._registered_shared_callback = True
            return True

        # Standalone mode
        if self.config.use_encryption:
            # Already subscribed to NOTIFY_UUID during _complete_encryption_handshake
            self._ack_future = asyncio.get_running_loop().create_future()
            return True

        if not hasattr(client, "start_notify"):
            return False

        try:
            self._ack_future = asyncio.get_running_loop().create_future()
            await client.start_notify(NOTIFY_UUID, self._on_plain_notification)
            self._subscribed_plain_notify = True
            return True
        except Exception as err:
            self.logger.debug(
                "Could not subscribe for write ack notifications: %s", err
            )
            self._ack_future = None
            return False

    async def _await_write_ack(self, command: WriteableRegister) -> bool:
        """Wait for Modbus 0x06 echo (or 0x86 exception) up to ack_timeout."""
        if self._ack_future is None:
            return True
        try:
            frame = await asyncio.wait_for(
                self._ack_future, timeout=self.config.ack_timeout
            )
        except asyncio.TimeoutError:
            self.logger.warning(
                "No write ack received within %.1fs for %s",
                self.config.ack_timeout,
                command,
            )
            return True
        except ValueError as err:
            self.logger.warning("Write ack validation failed for %s: %s", command, err)
            return False

        if command.is_exception_response(frame):
            exc_code = frame[2] if len(frame) > 2 else 0
            self.logger.warning(
                "Write rejected by device (Modbus exception 0x%02x) for %s",
                exc_code,
                command,
            )
            return False

        self.logger.debug("Write acknowledged (%s)", command)
        return True

    def _on_plain_notification(self, _sender: int, data: bytearray) -> None:
        self._on_write_response(bytes(data))

    def _on_write_response(self, data: bytes) -> None:
        """Buffer and validate incoming Modbus 0x06 echo or 0x86 exception frame."""
        if (
            self._ack_future is None
            or self._ack_future.done()
            or self._current_command is None
        ):
            return

        self._ack_buffer.extend(data)

        # Discard stale/mismatched response headers (e.g. stray READ response)
        if len(self._ack_buffer) >= 2:
            expected_slave = self._current_command.slave_address
            expected_func = self._current_command.register_action.value
            if self._ack_buffer[0] != expected_slave or self._ack_buffer[1] not in (
                expected_func,
                expected_func + 0x80,
            ):
                self.logger.warning(
                    "Discarding mismatched write-ack header (%02x %02x) for %s",
                    self._ack_buffer[0],
                    self._ack_buffer[1],
                    self._current_command,
                )
                self._ack_buffer.clear()
                return

        # Fast-path 5-byte Modbus exception frame ([addr][0x86][code][crc_lo][crc_hi])
        if (
            len(self._ack_buffer) >= 5
            and self._current_command.is_exception_response(bytes(self._ack_buffer))
        ):
            exc_frame = bytes(self._ack_buffer[:5])
            if self._current_command.is_valid_response(exc_frame):
                self._ack_future.set_result(exc_frame)
                return
            self._ack_buffer.clear()
            self._ack_future.set_exception(ValueError("Invalid Modbus write ack CRC"))
            return

        expected_size = self._current_command.response_size()
        if len(self._ack_buffer) < expected_size:
            return

        frame = bytes(self._ack_buffer[:expected_size])
        if not self._current_command.is_valid_response(frame):
            self._ack_buffer.clear()
            self._ack_future.set_exception(
                ValueError("Invalid Modbus write ack frame")
            )
            return

        self._ack_future.set_result(frame)

    async def _cleanup(self) -> None:
        self._ack_future = None
        self._current_command = None
        self._ack_buffer.clear()
        if self.connection is not None:
            if self._registered_shared_callback and hasattr(
                self.connection, "clear_data_callback"
            ):
                self.connection.clear_data_callback()
            self._registered_shared_callback = False
            return  # Shared connection outlives this write — do not touch it
        await self._teardown_own_connection()

    async def _teardown_own_connection(self) -> None:
        """Stop notifications, reset encryption, and disconnect own client."""
        if (self.config.use_encryption or self._subscribed_plain_notify) and (
            self.client is not None
        ):
            try:
                await self.client.stop_notify(NOTIFY_UUID)
            except Exception:
                pass
        self._subscribed_plain_notify = False
        if self.config.use_encryption:
            self._encryption.reset()
            self._encrypted_buffer.clear()
        if self.client is not None:
            try:
                await self.client.disconnect()
            except Exception:
                pass

    def _calculate_expected_encrypted_length(self, buffer: bytearray) -> int | None:
        if len(buffer) < 2:
            return None
        data_len = (buffer[0] << 8) + buffer[1]
        _, iv = self._encryption.getKeyIv()
        header_size = 6 if iv is None else 2
        padded_len = (
            (data_len + AES_BLOCK_SIZE - 1) // AES_BLOCK_SIZE
        ) * AES_BLOCK_SIZE
        return header_size + padded_len

    async def _on_encryption_message(self, _sender: int, data: bytearray) -> None:
        """Dispatch each BLE notification to the appropriate handshake handler."""
        message = Message(data)
        if message.is_pre_key_exchange:
            await self._handle_pre_key_message(message)
        else:
            await self._handle_encrypted_handshake_message(data)

    async def _handle_pre_key_message(self, message: Message) -> None:
        """Handle unencrypted handshake messages: challenge and challenge-accepted."""
        if not message.verify_checksum():
            return
        try:
            message_type = message.type
        except ValueError:
            return
        if message_type == MessageType.CHALLENGE:
            self.logger.debug("Received challenge, sending response")
            response = self._encryption.msg_challenge(message)
            if response is not None and self.client is not None:
                try:
                    await self.client.write_gatt_char(WRITE_UUID, response)
                except BleakError as err:
                    self.logger.warning("Challenge response write failed: %s", err)
        elif message_type == MessageType.CHALLENGE_ACCEPTED:
            self.logger.debug("Challenge accepted, starting key exchange")

    async def _handle_encrypted_handshake_message(self, data: bytearray) -> None:
        """Handle encrypted handshake messages with AES fragment buffering."""
        if self._encryption.unsecure_aes_key is None:
            self.logger.warning(
                "Received encrypted message before challenge was completed"
            )
            return

        self._encrypted_buffer.extend(data)
        expected_len = self._calculate_expected_encrypted_length(self._encrypted_buffer)
        if expected_len is None or len(self._encrypted_buffer) < expected_len:
            return

        complete_message = bytes(self._encrypted_buffer[:expected_len])
        if len(self._encrypted_buffer) > expected_len:
            self._encrypted_buffer = self._encrypted_buffer[expected_len:]
        else:
            self._encrypted_buffer.clear()

        key, iv = self._encryption.getKeyIv()
        try:
            decrypted = Message(
                self._encryption.aes_decrypt(complete_message, key, iv)
            )
        except ValueError as err:
            self.logger.error("Decryption failed: %s", err)
            self._encrypted_buffer.clear()
            return

        if not decrypted.is_pre_key_exchange:
            self._on_write_response(bytes(decrypted.buffer))
            return

        if not decrypted.verify_checksum():
            return
        try:
            message_type = decrypted.type
        except ValueError:
            return

        if message_type == MessageType.CHALLENGE:
            self.logger.debug("Received in-band challenge, sending encrypted response")
            response = self._encryption.msg_challenge(decrypted)
            if response is not None and self.client is not None:
                try:
                    await self.client.write_gatt_char(
                        WRITE_UUID,
                        self._encryption.aes_encrypt(response, key, None),
                    )
                except BleakError as err:
                    self.logger.warning(
                        "In-band challenge response write failed: %s", err
                    )
        elif message_type == MessageType.CHALLENGE_ACCEPTED:
            self.logger.debug("Challenge accepted (encrypted)")
        elif message_type == MessageType.PEER_PUBKEY:
            self.logger.debug("Received peer public key, sending ours")
            try:
                response = self._encryption.msg_peer_pubkey(decrypted)
            except (InvalidSignature, ValueError) as err:
                self.logger.warning(
                    "Peer pubkey verification failed (%s), restarting handshake", err
                )
                self._encryption.reset()
                self._encrypted_buffer.clear()
                return
            if response is not None and self.client is not None:
                try:
                    await self.client.write_gatt_char(WRITE_UUID, response)
                except BleakError as err:
                    self.logger.warning("Peer pubkey write failed: %s", err)
        elif message_type == MessageType.PUBKEY_ACCEPTED:
            self.logger.debug("Key exchange complete, shared secret established")
            self._encryption.msg_key_accepted(decrypted)
            if self._handshake_complete is not None:
                self._handshake_complete.set()
