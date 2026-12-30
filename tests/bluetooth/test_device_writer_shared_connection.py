import asyncio
import struct
import unittest
from unittest.mock import AsyncMock, MagicMock

from bluetti_bt_lib.devices.ac180p import AC180P
from bluetti_bt_lib.bluetooth.device_writer import DeviceWriter, DeviceWriterConfig
from bluetti_bt_lib.fields import FieldName
from bluetti_bt_lib.enums import ChargingMode
from bluetti_bt_lib.registers.DeviceRegister import modbus_crc
from bluetti_bt_lib.utils.bleak_client_mock import ClientMockNoEncryption


class MockClientForWrite:
    is_connected = True

    def __init__(self):
        self.written_data = []

    async def write_gatt_char(self, char_specifier, data, response=None):
        await asyncio.sleep(0)
        self.written_data.append(bytes(data))

    async def start_notify(self, char_specifier, callback, **kwargs):
        await asyncio.sleep(0)

    async def stop_notify(self, char_specifier):
        await asyncio.sleep(0)

    async def disconnect(self):
        await asyncio.sleep(0)


class MockDeviceConnection:
    def __init__(self, client: MockClientForWrite):
        self._client = client
        self._encryption = MagicMock()

    @property
    def client(self):
        return self._client

    @property
    def encryption(self):
        return self._encryption

    @property
    def address(self):
        return "AA:BB:CC:DD:EE:FF"

    @property
    def is_connected(self):
        return True

    async def ensure_connected(self) -> bool:
        await asyncio.sleep(0)
        return True

    async def disconnect(self) -> None:
        await asyncio.sleep(0)


class MockDeviceConnectionFailsToConnect(MockDeviceConnection):
    async def ensure_connected(self) -> bool:
        await asyncio.sleep(0)
        return False


class TestDeviceWriterSharedConnectionNonEncrypted(unittest.IsolatedAsyncioTestCase):
    def _make_writer(self, connection) -> DeviceWriter:
        return DeviceWriter(
            bleak_client=None,
            bluetti_device=AC180P(),
            config=DeviceWriterConfig(timeout=5, use_encryption=False),
            lock=asyncio.Lock(),
            connection=connection,
        )

    async def test_write_switch_field_sends_command(self):
        client = MockClientForWrite()
        connection = MockDeviceConnection(client)
        writer = self._make_writer(connection)

        ok = await writer.write(FieldName.CTRL_AC.value, True)

        self.assertTrue(ok)
        self.assertEqual(len(client.written_data), 1)

    async def test_write_switch_field_off_sends_command(self):
        client = MockClientForWrite()
        connection = MockDeviceConnection(client)
        writer = self._make_writer(connection)

        ok = await writer.write(FieldName.CTRL_AC.value, False)

        self.assertTrue(ok)
        self.assertEqual(len(client.written_data), 1)

    async def test_write_select_field_sends_command(self):
        client = MockClientForWrite()
        connection = MockDeviceConnection(client)
        writer = self._make_writer(connection)

        ok = await writer.write(
            FieldName.CTRL_CHARGING_MODE.value, ChargingMode.STANDARD.name
        )

        self.assertTrue(ok)
        self.assertEqual(len(client.written_data), 1)

    async def test_write_unknown_field_sends_nothing(self):
        client = MockClientForWrite()
        connection = MockDeviceConnection(client)
        writer = self._make_writer(connection)

        ok = await writer.write("nonexistent_field", True)

        self.assertFalse(ok)
        self.assertEqual(len(client.written_data), 0)

    async def test_write_read_only_field_sends_nothing(self):
        client = MockClientForWrite()
        connection = MockDeviceConnection(client)
        writer = self._make_writer(connection)

        ok = await writer.write(FieldName.AC_OUTPUT_POWER.value, 100)

        self.assertFalse(ok)
        self.assertEqual(len(client.written_data), 0)

    async def test_write_does_not_disconnect_shared_connection(self):
        client = MockClientForWrite()
        connection = MockDeviceConnection(client)
        connection.disconnect = AsyncMock()
        writer = self._make_writer(connection)

        await writer.write(FieldName.CTRL_AC.value, True)

        connection.disconnect.assert_not_called()

    async def test_write_calls_ensure_connected(self):
        client = MockClientForWrite()
        connection = MockDeviceConnection(client)
        connection.ensure_connected = AsyncMock(return_value=True)
        writer = self._make_writer(connection)

        await writer.write(FieldName.CTRL_AC.value, True)

        connection.ensure_connected.assert_called_once()

    async def test_write_returns_false_when_connection_fails(self):
        client = MockClientForWrite()
        connection = MockDeviceConnectionFailsToConnect(client)
        writer = self._make_writer(connection)

        ok = await writer.write(FieldName.CTRL_AC.value, True)

        self.assertFalse(ok)
        self.assertEqual(len(client.written_data), 0)


class CallbackMockDeviceConnection(MockDeviceConnection):
    """Shared connection mock supporting set_data_callback/clear_data_callback."""

    def __init__(self, client):
        super().__init__(client)
        self.data_callback = None

    def set_data_callback(self, callback):
        self.data_callback = callback

    def clear_data_callback(self):
        self.data_callback = None

    def clear_buffer(self):
        pass


class EchoClient(MockClientForWrite):
    def __init__(self, conn: CallbackMockDeviceConnection, reply_fn=None):
        super().__init__()
        self._conn = conn
        self._reply_fn = reply_fn

    async def write_gatt_char(self, char_specifier, data, response=None):
        await super().write_gatt_char(char_specifier, data, response=response)
        if self._conn.data_callback is not None:
            reply = self._reply_fn(bytes(data)) if self._reply_fn else bytes(data)
            if reply is not None:
                self._conn.data_callback(reply)


class TestDeviceWriterAckConfirmation(unittest.IsolatedAsyncioTestCase):
    async def test_shared_write_succeeds_on_valid_modbus_echo_and_clears_callback(self):
        conn = CallbackMockDeviceConnection(None)
        client = EchoClient(conn)
        conn._client = client

        writer = DeviceWriter(
            bleak_client=None,
            bluetti_device=AC180P(),
            config=DeviceWriterConfig(timeout=5, use_encryption=False, ack_timeout=1.0),
            lock=asyncio.Lock(),
            connection=conn,
        )

        ok = await writer.write(FieldName.CTRL_AC.value, True)

        self.assertTrue(ok)
        self.assertIsNone(conn.data_callback)

    async def test_shared_write_returns_false_on_modbus_exception_0x86(self):
        def make_exc(_raw: bytes) -> bytes:
            exc = bytearray(b"\x01\x86\x02\x00\x00")
            struct.pack_into("<H", exc, -2, modbus_crc(exc[:-2]))
            return bytes(exc)

        conn = CallbackMockDeviceConnection(None)
        client = EchoClient(conn, reply_fn=make_exc)
        conn._client = client

        writer = DeviceWriter(
            bleak_client=None,
            bluetti_device=AC180P(),
            config=DeviceWriterConfig(timeout=5, use_encryption=False, ack_timeout=1.0),
            lock=asyncio.Lock(),
            connection=conn,
        )

        ok = await writer.write(FieldName.CTRL_AC.value, True)

        self.assertFalse(ok)
        self.assertIsNone(conn.data_callback)

    async def test_shared_write_returns_false_on_corrupted_ack_crc(self):
        conn = CallbackMockDeviceConnection(None)
        client = EchoClient(conn, reply_fn=lambda raw: raw[:-2] + b"\xde\xad")
        conn._client = client

        writer = DeviceWriter(
            bleak_client=None,
            bluetti_device=AC180P(),
            config=DeviceWriterConfig(timeout=5, use_encryption=False, ack_timeout=1.0),
            lock=asyncio.Lock(),
            connection=conn,
        )

        ok = await writer.write(FieldName.CTRL_AC.value, True)

        self.assertFalse(ok)
        self.assertIsNone(conn.data_callback)

    async def test_shared_write_returns_true_after_ack_timeout_for_non_echo_firmware(self):
        conn = CallbackMockDeviceConnection(None)
        client = EchoClient(conn, reply_fn=lambda _raw: None)
        conn._client = client

        writer = DeviceWriter(
            bleak_client=None,
            bluetti_device=AC180P(),
            config=DeviceWriterConfig(timeout=5, use_encryption=False, ack_timeout=0.05),
            lock=asyncio.Lock(),
            connection=conn,
        )

        ok = await writer.write(FieldName.CTRL_AC.value, True)

        self.assertTrue(ok)
        self.assertIsNone(conn.data_callback)

    async def test_standalone_unencrypted_write_subscribes_receives_echo_and_stops_notify(self):
        client = ClientMockNoEncryption()
        client.is_connected = True
        client.address = "AA:BB:CC:DD:EE:FF"
        client.stop_notify = AsyncMock()
        client.disconnect = AsyncMock()

        writer = DeviceWriter(
            bleak_client=client,
            bluetti_device=AC180P(),
            config=DeviceWriterConfig(timeout=5, use_encryption=False, ack_timeout=1.0),
            lock=asyncio.Lock(),
        )

        ok = await writer.write(
            FieldName.CTRL_CHARGING_MODE.value, ChargingMode.SILENT.name
        )

        self.assertTrue(ok)
        # Verify BleakClientMock updated register 2020 to ChargingMode.SILENT (1)
        val = struct.unpack_from("!H", client._bytemap, 2020 * 2)[0]
        self.assertEqual(val, ChargingMode.SILENT.value)
        client.stop_notify.assert_awaited_once()
        client.disconnect.assert_awaited_once()

    async def test_shared_write_invalidates_services_cache_on_bleak_error(self):
        from bleak.exc import BleakError

        conn = CallbackMockDeviceConnection(None)
        client = MockClientForWrite()
        client.write_gatt_char = AsyncMock(side_effect=BleakError("GATT write failed"))
        conn._client = client
        conn.invalidate_services_cache = MagicMock()

        writer = DeviceWriter(
            bleak_client=None,
            bluetti_device=AC180P(),
            config=DeviceWriterConfig(timeout=5, use_encryption=False, ack_timeout=1.0),
            lock=asyncio.Lock(),
            connection=conn,
        )

        ok = await writer.write(FieldName.CTRL_AC.value, True)

        self.assertFalse(ok)
        conn.invalidate_services_cache.assert_called_once()

    async def test_shared_write_invalidates_services_cache_on_timeout(self):
        conn = CallbackMockDeviceConnection(None)
        client = MockClientForWrite()

        async def _hang(*_args, **_kwargs):
            await asyncio.sleep(5)

        client.write_gatt_char = _hang
        conn._client = client
        conn.invalidate_services_cache = MagicMock()

        writer = DeviceWriter(
            bleak_client=None,
            bluetti_device=AC180P(),
            config=DeviceWriterConfig(
                timeout=0.05, use_encryption=False, ack_timeout=1.0
            ),
            lock=asyncio.Lock(),
            connection=conn,
        )

        ok = await writer.write(FieldName.CTRL_AC.value, True)

        self.assertFalse(ok)
        conn.invalidate_services_cache.assert_called_once()
