import asyncio
import logging
import time
import async_timeout
from typing import Any, Callable, List, cast
from bleak import BleakClient, BleakScanner
from bleak.exc import BleakCharacteristicNotFoundError, BleakError
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from cryptography.exceptions import InvalidSignature

from .device_connection import DeviceConnection
from .encryption import BluettiEncryption, Message, MessageType, AES_BLOCK_SIZE
from ..base_devices import BluettiDevice
from ..const import NOTIFY_UUID, WRITE_UUID
from ..fields import FieldName
from ..registers import ReadableRegisters, DeviceRegister
from ..utils.privacy import mac_loggable


DEFAULT_STATIC_CACHE_TTL_SECONDS = 86400.0


class DeviceReaderConfig:
    def __init__(
        self,
        timeout: int = 60,
        use_encryption: bool = False,
        keep_alive_seconds: float = 0,
        cache_static_fields: bool = True,
        static_cache_ttl_seconds: float | None = DEFAULT_STATIC_CACHE_TTL_SECONDS,
    ):
        self.timeout = timeout
        self.use_encryption = use_encryption
        self.keep_alive_seconds = keep_alive_seconds
        self.cache_static_fields = cache_static_fields
        self.static_cache_ttl_seconds = static_cache_ttl_seconds


class DeviceReader:
    def __init__(
        self,
        mac: str,
        bluetti_device: BluettiDevice,
        future_builder_method: Callable[[], asyncio.Future[Any]],
        config: DeviceReaderConfig | None = None,
        lock: asyncio.Lock | None = None,
        ble_client: BleakClient | None = None,
        connection: DeviceConnection | None = None,
    ):
        self.mac = mac
        self.bluetti_device = bluetti_device
        self.create_future = future_builder_method
        self.config = config if config is not None else DeviceReaderConfig()
        self.polling_lock = lock if lock is not None else asyncio.Lock()
        self.connection = connection

        self.ble_client = ble_client
        """Used for unittests"""

        self.logger = logging.getLogger(
            f"{__name__}.{mac_loggable(mac).replace(':', '_')}"
        )

        self.device = None
        self.client = None

        self.has_notifier = False
        self.current_registers = None
        self.notify_response = bytearray()
        self.notify_future: asyncio.Future[Any] | None = None
        self.encryption = BluettiEncryption()
        self.encrypted_buffer = bytearray()
        self._disconnect_task: asyncio.Task[Any] | None = None
        self._static_cache: dict[str, Any] = {}
        self._static_cached_at: float | None = None

    def invalidate_static_cache(self) -> None:
        """Clear cached static fields so the next poll re-reads them."""
        self._static_cache.clear()
        self._static_cached_at = None

    def _now(self) -> float:
        return time.monotonic()

    def _is_static_cache_valid(self) -> bool:
        if not self.config.cache_static_fields:
            return False
        if self._static_cached_at is None:
            return False
        ttl = self.config.static_cache_ttl_seconds
        if ttl is not None:
            if ttl <= 0:
                return False
            if (self._now() - self._static_cached_at) >= ttl:
                return False
        return True

    async def read(
        self, only_registers: List[ReadableRegisters] | None = None, raw: bool = False
    ) -> dict | None:
        ttl = self.config.static_cache_ttl_seconds
        use_static_cache = (
            only_registers is None
            and not raw
            and self.config.cache_static_fields
            and (ttl is None or ttl > 0)
            and bool(self.bluetti_device.static_fields)
            and bool(self.bluetti_device.dynamic_fields)
        )
        using_warm_cache = use_static_cache and self._is_static_cache_valid()

        if only_registers is not None:
            registers = only_registers
            pack_registers = []
        elif using_warm_cache:
            registers = self.bluetti_device.get_dynamic_polling_registers()
            pack_registers = self.bluetti_device.get_pack_polling_registers()
        else:
            registers = self.bluetti_device.get_polling_registers()
            pack_registers = self.bluetti_device.get_pack_polling_registers()

        parsed_data: dict = {}

        self.logger.debug("Reading device registers")

        async with self.polling_lock:
            if self._disconnect_task is not None and not self._disconnect_task.done():
                self._disconnect_task.cancel()
                self._disconnect_task = None

            try:
                async with async_timeout.timeout(self.config.timeout):
                    if self.connection is not None:
                        await self._connect_via_shared_connection()
                    else:
                        await self._connect_standalone()

                    self.logger.debug("Notification handler setup complete")

                    for register in registers:
                        await self._read_register_into(
                            register, parsed_data, raw=raw
                        )

                    if self.bluetti_device.max_packs > 0 and pack_registers:
                        for pack in range(1, self.bluetti_device.max_packs + 1):
                            pack_selector = self.bluetti_device.get_pack_selector(pack)
                            pack_selector.parse_response(
                                await self._async_send_command(pack_selector)
                            )

                            # Give the powerstation time to populate pack registers
                            if self.bluetti_device.pack_settle_seconds > 0:
                                await asyncio.sleep(
                                    self.bluetti_device.pack_settle_seconds
                                )

                            pack_data: dict = {}
                            for register in pack_registers:
                                await self._read_register_into(
                                    register, pack_data, raw=raw, pack_num=pack
                                )

                            if raw or self.bluetti_device.is_pack_present(
                                pack_data, pack
                            ):
                                parsed_data.update(pack_data)

                        if (
                            not raw
                            and self.bluetti_device.max_packs > 1
                            and self.bluetti_device.get_iot_version() == 2
                        ):
                            # Restore selector to pack 1 (internal pack) after scanning slots
                            await self._async_send_command(
                                self.bluetti_device.get_pack_selector(1)
                            )
                            pack1_bms = parsed_data.get(
                                f"pack_1_{FieldName.VER_BMS.value}"
                            )
                            if pack1_bms is not None and any(
                                f.name == FieldName.VER_BMS.value
                                for f in self.bluetti_device.fields
                            ):
                                parsed_data[FieldName.VER_BMS.value] = pack1_bms

            except TimeoutError:
                self.logger.warning("Timeout")
                return None
            except BleakError as err:
                self.logger.warning("Bleak error: %s", err)
                return None
            except Exception as err:
                self.logger.warning("Unknown error %s", err)
                return None
            finally:
                if self.connection is not None:
                    self.connection.clear_data_callback()
                    if self.config.keep_alive_seconds > 0:
                        self._disconnect_task = asyncio.ensure_future(
                            self._deferred_disconnect()
                        )
                    else:
                        await self.connection.disconnect()
                else:
                    await self._teardown_standalone_connection()

            # Check if dict is empty
            if not parsed_data:
                return None

            if use_static_cache:
                if using_warm_cache:
                    for key, value in self._static_cache.items():
                        parsed_data.setdefault(key, value)
                else:
                    self._static_cache = {
                        key: value
                        for key, value in parsed_data.items()
                        if key in self.bluetti_device.STATIC_FIELD_NAMES
                    }
                    self._static_cached_at = self._now()

            return parsed_data

    async def _read_register_into(
        self,
        register: ReadableRegisters,
        parsed_data: dict,
        raw: bool = False,
        pack_num: int | None = None,
    ) -> None:
        """Read a ReadableRegisters block and parse into parsed_data.

        If a coalesced multi-field range returns a Modbus exception (e.g. an
        unmapped register inside a coalesced gap), automatically fall back to
        reading the individual fields covered by that range.
        """
        response = await self._async_send_command(register)

        if not raw and (
            not response or register.is_exception_response(response)
        ):
            individual = self.bluetti_device.get_individual_registers_for_range(
                register.starting_address,
                register.quantity,
                pack=pack_num is not None,
            )
            if len(individual) > 1:
                self.logger.debug(
                    "Coalesced read %s returned %s; falling back to %d individual reads",
                    register,
                    "Modbus exception" if response else "empty response",
                    len(individual),
                )
                for sub_reg in individual:
                    sub_resp = await self._async_send_command(sub_reg)
                    if not sub_resp or sub_reg.is_exception_response(sub_resp):
                        continue
                    sub_body = sub_reg.parse_response(sub_resp)
                    self.logger.debug("Raw data: %s", sub_body)
                    parsed = (
                        self.bluetti_device.parse(
                            sub_reg.starting_address, sub_body, pack_num=pack_num
                        )
                        if pack_num is not None
                        else self.bluetti_device.parse(
                            sub_reg.starting_address, sub_body
                        )
                    )
                    self.logger.debug("Parsed data: %s", parsed)
                    parsed_data.update(parsed)
                return

        if register.is_exception_response(response):
            self.logger.debug("Modbus exception response for %s", register)
            return

        body = register.parse_response(response)
        self.logger.debug("Raw data: %s", body)

        if raw:
            parsed_data[register.starting_address] = body
            return

        parsed = (
            self.bluetti_device.parse(
                register.starting_address, body, pack_num=pack_num
            )
            if pack_num is not None
            else self.bluetti_device.parse(register.starting_address, body)
        )
        self.logger.debug("Parsed data: %s", parsed)
        parsed_data.update(parsed)

    @staticmethod
    def _is_missing_characteristic_error(err: Exception) -> bool:
        if isinstance(err, BleakCharacteristicNotFoundError):
            return True
        msg = str(err).lower()
        return "characteristic" in msg and "was not found" in msg

    async def _connect_via_shared_connection(self) -> None:
        """Use an existing DeviceConnection instead of creating a new one."""
        connected = await self.connection.ensure_connected()
        if not connected:
            raise BleakError("Could not connect to device via shared connection")
        self.client = self.connection.client
        self.connection.set_data_callback(self._on_data)
        self.logger.debug("Using shared connection")

    async def _connect_standalone(self) -> None:
        """Scan, connect, and subscribe to notifications independently."""
        self.logger.debug("Searching for device")

        if self.ble_client:
            self.device = None
            self.client = self.ble_client
            if not self.has_notifier:
                await self.client.start_notify(NOTIFY_UUID, self._notification_handler)
                self.has_notifier = True
        else:
            for use_services_cache in (True, False):
                self.device = await BleakScanner.find_device_by_address(
                    self.mac, timeout=5
                )

                if self.device is None:
                    self.logger.error("Device not found")
                    raise BleakError("Device not found")

                self.logger.debug("Connecting to device")
                self.client = await establish_connection(
                    BleakClientWithServiceCache,
                    self.device,
                    self.device.name or "Unknown Device",
                    max_attempts=10,
                    use_services_cache=use_services_cache,
                )
                self.logger.debug("Connected to device")

                try:
                    if not self.has_notifier:
                        await self.client.start_notify(
                            NOTIFY_UUID, self._notification_handler
                        )
                        self.has_notifier = True
                    break
                except BleakError as err:
                    if use_services_cache and self._is_missing_characteristic_error(
                        err
                    ):
                        self.logger.warning(
                            "GATT characteristic not found (%s); retrying without service cache",
                            err,
                        )
                        await self._teardown_standalone_connection()
                        continue
                    raise

        while (
            self.config.use_encryption
            and not self.encryption.is_ready_for_commands
        ):
            await asyncio.sleep(5)
            self.logger.debug("Encryption handshake not finished yet")

    async def _deferred_disconnect(self) -> None:
        """Wait keep_alive_seconds, then disconnect to free the BLE slot."""
        try:
            if self.config.keep_alive_seconds > 0:
                await asyncio.sleep(self.config.keep_alive_seconds)
            if self.connection is not None:
                await self.connection.disconnect()
        except asyncio.CancelledError:
            pass

    async def _teardown_standalone_connection(self) -> None:
        """Stop notifications, disconnect own client, and reset encryption state."""
        if self.has_notifier:
            try:
                await self.client.stop_notify(NOTIFY_UUID)
                self.logger.debug("Stopped notifier")
            except Exception:
                pass
            self.has_notifier = False
        if self.client:
            await self.client.disconnect()
            self.logger.debug("Disconnected from device")

        self.encryption.reset()
        self.encrypted_buffer.clear()

    async def _async_send_command(self, registers: DeviceRegister) -> bytes:
        """Send command and return response"""
        self.current_registers = registers
        self.notify_response = bytearray()
        self.notify_future = self.create_future()
        if self.connection is not None:
            if hasattr(self.connection, "clear_buffer"):
                self.connection.clear_buffer()
        else:
            self.encrypted_buffer.clear()

        command_bytes = self._build_command_bytes(registers)
        if not command_bytes:
            return bytes()

        try:
            # Make request
            await self.client.write_gatt_char(WRITE_UUID, command_bytes)

            self.logger.debug("Request sent (%s)", registers)

            # Wait for response
            res = await asyncio.wait_for(self.notify_future, timeout=5)

            self.logger.debug("Got response")

            return cast(bytes, res)
        except (BleakCharacteristicNotFoundError, BleakError) as err:
            self.logger.warning(
                "BLE GATT error reading %s: %s (%s)",
                registers,
                type(err).__name__,
                err,
            )
            if self.connection is not None and hasattr(
                self.connection, "invalidate_services_cache"
            ):
                self.connection.invalidate_services_cache()
            raise
        except (TimeoutError, asyncio.TimeoutError):
            self.logger.warning("Timed out waiting for response to %s", registers)
        except ValueError as err:
            self.logger.warning("Invalid response for %s: %s", registers, err)
        except Exception as err:
            self.logger.warning(
                "Error while reading %s: %s (%s)",
                registers,
                type(err).__name__,
                err,
            )

        return bytes()

    def _build_command_bytes(self, registers: DeviceRegister) -> bytes:
        """Build and optionally encrypt command bytes."""
        command_bytes = bytes(registers)
        if self.config.use_encryption is True:
            enc = (
                self.connection.encryption
                if self.connection is not None
                else self.encryption
            )
            if not enc.is_ready_for_commands:
                return bytes()
            return enc.aes_encrypt(command_bytes, enc.secure_aes_key, None)
        return command_bytes

    def _on_data(self, data: bytes) -> None:
        """Receive a Modbus response (reassembling multi-packet BLE frames and validating CRC)."""
        if self.notify_future is None:
            return

        if self.notify_future.done():
            self.logger.debug("Dropping notification for already completed future")
            return

        self.notify_response.extend(data)

        if self.current_registers is None:
            self.notify_future.set_result(self.notify_response)
            return

        # Discard stale/mismatched response headers (wrong slave or function code)
        if len(self.notify_response) >= 2:
            expected_slave = self.current_registers.slave_address
            expected_func = self.current_registers.register_action.value
            if self.notify_response[0] != expected_slave or self.notify_response[
                1
            ] not in (expected_func, expected_func + 0x80):
                self.logger.warning(
                    "Discarding mismatched Modbus response header (%02x %02x) for %s",
                    self.notify_response[0],
                    self.notify_response[1],
                    self.current_registers,
                )
                self.notify_response.clear()
                return

        # Fast-path Modbus exception response (5 bytes: [addr][func|0x80][code][crc_lo][crc_hi])
        if (
            len(self.notify_response) >= 5
            and self.current_registers.is_exception_response(
                bytes(self.notify_response)
            )
        ):
            exc_frame = bytes(self.notify_response[:5])
            if self.current_registers.is_valid_response(exc_frame):
                self.notify_future.set_result(exc_frame)
                return
            self.logger.warning(
                "Invalid Modbus exception CRC for %s", self.current_registers
            )
            self.notify_response.clear()
            self.notify_future.set_exception(ValueError("Invalid Modbus CRC"))
            return

        # Discard stale READ responses whose byte-count doesn't match requested quantity
        if (
            isinstance(self.current_registers, ReadableRegisters)
            and len(self.notify_response) >= 3
            and self.notify_response[2] != 2 * self.current_registers.quantity
        ):
            self.logger.warning(
                "Discarding Modbus response with mismatched byte count (%d != %d) for %s",
                self.notify_response[2],
                2 * self.current_registers.quantity,
                self.current_registers,
            )
            self.notify_response.clear()
            return

        expected_size = self.current_registers.response_size()
        if len(self.notify_response) < expected_size:
            self.logger.debug(
                "Buffering Modbus fragment: %d/%d bytes",
                len(self.notify_response),
                expected_size,
            )
            return

        frame = bytes(self.notify_response[:expected_size])
        if not self.current_registers.is_valid_response(frame):
            self.logger.warning(
                "Invalid Modbus CRC for %s (%d bytes)",
                self.current_registers,
                len(frame),
            )
            self.notify_response.clear()
            self.notify_future.set_exception(ValueError("Invalid Modbus CRC"))
            return

        self.notify_future.set_result(frame)

    def _calculate_expected_encrypted_length(self, buffer: bytearray) -> int | None:
        """Calculate expected total length of an encrypted message."""
        if len(buffer) < 2:
            return None

        data_len = (buffer[0] << 8) + buffer[1]

        key, iv = self.encryption.getKeyIv()
        if iv is None:
            header_size = 6
        else:
            header_size = 2

        padded_len = (
            (data_len + AES_BLOCK_SIZE - 1) // AES_BLOCK_SIZE
        ) * AES_BLOCK_SIZE

        return header_size + padded_len

    async def _notification_handler(self, _: int, data: bytearray):
        """Handle bt data in standalone mode."""
        self.logger.debug("Got new data (%d bytes)", len(data))

        if self.config.use_encryption is True:
            message = Message(data)

            if message.is_pre_key_exchange:
                if not message.verify_checksum():
                    return

                try:
                    message_type = message.type
                except ValueError:
                    self.logger.warning("Unknown pre-key-exchange message type")
                    return

                if message_type == MessageType.CHALLENGE:
                    challenge_response = self.encryption.msg_challenge(message)
                    if challenge_response is not None:
                        try:
                            await self.client.write_gatt_char(
                                WRITE_UUID, challenge_response
                            )
                        except BleakError as err:
                            self.logger.warning(
                                "Challenge response write failed: %s", err
                            )
                    return

                if message_type == MessageType.CHALLENGE_ACCEPTED:
                    self.logger.debug("Challenge accepted")
                    return

                return

            if self.encryption.unsecure_aes_key is None:
                self.logger.error(
                    "Received encrypted message before key initialization"
                )
                return

            self.encrypted_buffer.extend(data)

            expected_len = self._calculate_expected_encrypted_length(
                self.encrypted_buffer
            )

            if expected_len is None:
                return

            if len(self.encrypted_buffer) < expected_len:
                self.logger.debug(
                    "Buffering fragment: %d/%d bytes",
                    len(self.encrypted_buffer),
                    expected_len,
                )
                return

            complete_message = bytes(self.encrypted_buffer[:expected_len])

            if len(self.encrypted_buffer) > expected_len:
                self.encrypted_buffer = self.encrypted_buffer[expected_len:]
            else:
                self.encrypted_buffer.clear()

            key, iv = self.encryption.getKeyIv()

            try:
                decrypted = Message(
                    self.encryption.aes_decrypt(complete_message, key, iv)
                )
            except ValueError as e:
                self.logger.error("Decryption failed: %s", e)
                self.encrypted_buffer.clear()
                return

            if decrypted.is_pre_key_exchange:
                if not decrypted.verify_checksum():
                    return

                try:
                    message_type = decrypted.type
                except ValueError:
                    self.logger.warning("Unknown key exchange message type")
                    return

                if message_type == MessageType.CHALLENGE:
                    # Refreshes the IV the peer pubkey is later verified against.
                    challenge_response = self.encryption.msg_challenge(decrypted)
                    if challenge_response is not None:
                        try:
                            await self.client.write_gatt_char(
                                WRITE_UUID,
                                self.encryption.aes_encrypt(
                                    challenge_response, key, None
                                ),
                            )
                        except BleakError as err:
                            self.logger.warning(
                                "In-band challenge response write failed: %s", err
                            )
                    return

                if message_type == MessageType.CHALLENGE_ACCEPTED:
                    self.logger.debug("Challenge accepted (encrypted)")
                    return

                if message_type == MessageType.PEER_PUBKEY:
                    try:
                        peer_pubkey_response = self.encryption.msg_peer_pubkey(
                            decrypted
                        )
                    except (InvalidSignature, ValueError) as err:
                        self.logger.warning(
                            "Peer pubkey verification failed (%s), restarting handshake",
                            err,
                        )
                        self.encryption.reset()
                        self.encrypted_buffer.clear()
                        return
                    try:
                        await self.client.write_gatt_char(
                            WRITE_UUID, peer_pubkey_response
                        )
                    except BleakError as err:
                        self.logger.warning("Peer pubkey write failed: %s", err)
                    return

                if message_type == MessageType.PUBKEY_ACCEPTED:
                    self.encryption.msg_key_accepted(decrypted)
                    return

                return

            # Handle as message
            data = decrypted.buffer

        self._on_data(bytes(data))
