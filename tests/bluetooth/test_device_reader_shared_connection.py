import asyncio
import struct
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from bluetti_bt_lib.devices.ac180p import AC180P
from bluetti_bt_lib.bluetooth.device_reader import (
    DEFAULT_STATIC_CACHE_TTL_SECONDS,
    DeviceReader,
    DeviceReaderConfig,
)
from bluetti_bt_lib.fields import FieldName
from bluetti_bt_lib.registers import ReadableRegisters
from bluetti_bt_lib.registers.DeviceRegister import modbus_crc
from bluetti_bt_lib.utils.bleak_client_mock import ClientMockNoEncryption


class MockClientForSharedConnection(ClientMockNoEncryption):
    def __init__(self):
        super().__init__()
        self._data_callback = None

    async def write_gatt_char(self, char_specifier, data, response=None):
        cmd = struct.unpack_from("!HHHH", data)
        content = bytes(await self._get_register(cmd[1], cmd[2]))
        if self._data_callback is not None:
            self._data_callback(content)


class MockDeviceConnection:
    def __init__(self, client: MockClientForSharedConnection):
        self._client = client

    @property
    def client(self):
        return self._client

    @property
    def encryption(self):
        from bluetti_bt_lib.bluetooth.encryption import BluettiEncryption

        return BluettiEncryption()

    @property
    def is_connected(self):
        return True

    async def ensure_connected(self) -> bool:
        await asyncio.sleep(0)
        return True

    async def disconnect(self) -> None:
        await asyncio.sleep(0)

    def set_data_callback(self, callback):
        self._client._data_callback = callback

    def clear_data_callback(self):
        self._client._data_callback = None


class MockDeviceConnectionFailsToConnect(MockDeviceConnection):
    async def ensure_connected(self) -> bool:
        await asyncio.sleep(0)
        return False


def make_ac180p_client() -> MockClientForSharedConnection:
    client = MockClientForSharedConnection()
    client.add_r_int(142, 350)
    client.add_r_int(140, 12)
    client.add_r_int(144, 0)
    client.add_r_int(146, 362)
    client.add_r_int(1314, 2300)
    return client


class TestDeviceReaderSharedConnectionNonEncrypted(unittest.IsolatedAsyncioTestCase):
    async def test_read_returns_ac180p_sensor_data(self):
        client = make_ac180p_client()
        connection = MockDeviceConnection(client)

        reader = DeviceReader(
            "AA:BB:CC:DD:EE:FF",
            AC180P(),
            asyncio.Future,
            connection=connection,
        )

        data = await reader.read()

        self.assertIsNotNone(data)
        self.assertEqual(data.get(FieldName.AC_OUTPUT_POWER.value), 350)
        self.assertEqual(data.get(FieldName.DC_OUTPUT_POWER.value), 12)
        self.assertEqual(data.get(FieldName.AC_INPUT_POWER.value), 362)

    async def test_read_clears_data_callback_after_read(self):
        client = make_ac180p_client()
        connection = MockDeviceConnection(client)

        reader = DeviceReader(
            "AA:BB:CC:DD:EE:FF",
            AC180P(),
            asyncio.Future,
            connection=connection,
        )

        await reader.read()

        self.assertIsNone(client._data_callback)

    async def test_read_returns_none_when_connection_fails(self):
        client = make_ac180p_client()
        connection = MockDeviceConnectionFailsToConnect(client)

        reader = DeviceReader(
            "AA:BB:CC:DD:EE:FF",
            AC180P(),
            asyncio.Future,
            connection=connection,
        )

        data = await reader.read()
        self.assertIsNone(data)

    async def test_multiple_reads_reuse_connection(self):
        client = make_ac180p_client()
        connection = MockDeviceConnection(client)
        connection.ensure_connected = AsyncMock(return_value=True)
        connection.disconnect = AsyncMock()

        reader = DeviceReader(
            "AA:BB:CC:DD:EE:FF",
            AC180P(),
            asyncio.Future,
            connection=connection,
        )

        await reader.read()
        await reader.read()

        self.assertEqual(connection.ensure_connected.call_count, 2)
        self.assertEqual(connection.disconnect.call_count, 2)
        self.assertIsNone(reader._disconnect_task)

    def test_callback_is_none_before_first_read(self):
        client = make_ac180p_client()
        connection = MockDeviceConnection(client)

        DeviceReader(
            "AA:BB:CC:DD:EE:FF",
            AC180P(),
            asyncio.Future,
            connection=connection,
        )

        self.assertIsNone(client._data_callback)


class ChunkedClientMock(MockClientForSharedConnection):
    """Splits Modbus RTU responses into 20-byte BLE ATT MTU fragments."""

    def __init__(self, chunk_size: int = 20):
        super().__init__()
        self.chunk_size = chunk_size
        self.requests: list[tuple[int, int]] = []

    async def write_gatt_char(self, char_specifier, data, response=None):
        cmd = struct.unpack_from("!HHHH", data)
        addr, qty = cmd[1], cmd[2]
        self.requests.append((addr, qty))
        content = bytes(await self._get_register(addr, qty))
        if self._data_callback is not None:
            for i in range(0, len(content), self.chunk_size):
                self._data_callback(content[i : i + self.chunk_size])


class ExceptionOnRangeClientMock(MockClientForSharedConnection):
    """Returns a Modbus exception for multi-register reads, succeeds for single fields."""

    def __init__(self):
        super().__init__()
        self.requests: list[tuple[int, int]] = []

    async def write_gatt_char(self, char_specifier, data, response=None):
        cmd = struct.unpack_from("!HHHH", data)
        addr, qty = cmd[1], cmd[2]
        self.requests.append((addr, qty))
        if qty > 1 and addr == 140:
            # Modbus illegal data address exception: [slave=1][0x83][code=0x02][crc]
            exc = bytearray(b"\x01\x83\x02\x00\x00")
            struct.pack_into("<H", exc, -2, modbus_crc(exc[:-2]))
            if self._data_callback is not None:
                self._data_callback(bytes(exc))
            return
        content = bytes(await self._get_register(addr, qty))
        if self._data_callback is not None:
            self._data_callback(content)


class TestDeviceReaderModbusReassemblyAndValidation(unittest.IsolatedAsyncioTestCase):
    async def test_multi_packet_unencrypted_modbus_reassembly(self):
        client = ChunkedClientMock(chunk_size=20)
        client.add_r_int(102, 85)
        client.add_r_int(104, 120)
        client.add_r_sstr(110, "AC180P", 12)
        client.add_r_sn(116, 2349001455280)
        client.add_r_int(142, 350)
        client.add_r_int(140, 12)
        client.add_r_int(144, 0)
        client.add_r_int(146, 362)
        connection = MockDeviceConnection(client)

        reader = DeviceReader(
            "AA:BB:CC:DD:EE:FF",
            AC180P(),
            asyncio.Future,
            connection=connection,
        )

        data = await reader.read()

        self.assertIsNotNone(data)
        self.assertEqual(data.get(FieldName.BATTERY_SOC.value), 85)
        self.assertEqual(data.get(FieldName.DEVICE_TYPE.value), "AC180P")
        self.assertEqual(data.get(FieldName.DEVICE_SN.value), 2349001455280)
        self.assertEqual(data.get(FieldName.AC_OUTPUT_POWER.value), 350)
        self.assertEqual(data.get(FieldName.DC_OUTPUT_POWER.value), 12)
        self.assertEqual(data.get(FieldName.AC_INPUT_POWER.value), 362)
        # Coalesced AC180P should issue far fewer than 33 requests (13 blocks)
        self.assertEqual(len(client.requests), 13)

    async def test_invalid_modbus_crc_is_rejected(self):
        reader = DeviceReader(
            "AA:BB:CC:DD:EE:FF",
            AC180P(),
            asyncio.Future,
        )
        reader.current_registers = ReadableRegisters(142, 1)
        reader.notify_future = asyncio.Future()
        reader.notify_response = bytearray()

        # 7 bytes with bogus CRC
        bad_frame = b"\x01\x03\x02\x01\x5e\xde\xad"
        reader._on_data(bad_frame)

        self.assertTrue(reader.notify_future.done())
        with self.assertRaises(ValueError):
            reader.notify_future.result()

    async def test_coalesced_modbus_exception_falls_back_to_individual_fields(self):
        client = ExceptionOnRangeClientMock()
        client.add_r_int(140, 15)
        client.add_r_int(142, 220)
        client.add_r_int(144, 50)
        client.add_r_int(146, 180)
        connection = MockDeviceConnection(client)

        reader = DeviceReader(
            "AA:BB:CC:DD:EE:FF",
            AC180P(),
            asyncio.Future,
            connection=connection,
        )

        data = await reader.read(only_registers=[ReadableRegisters(140, 7)])

        self.assertIsNotNone(data)
        self.assertEqual(data.get(FieldName.DC_OUTPUT_POWER.value), 15)
        self.assertEqual(data.get(FieldName.AC_OUTPUT_POWER.value), 220)
        self.assertEqual(data.get(FieldName.DC_INPUT_POWER.value), 50)
        self.assertEqual(data.get(FieldName.AC_INPUT_POWER.value), 180)
        # First tried coalesced (140, 7), then fell back to 4 single-register reads
        self.assertEqual(
            client.requests,
            [(140, 7), (140, 1), (142, 1), (144, 1), (146, 1)],
        )

    async def test_mismatched_stale_response_is_discarded_before_valid_frame(self):
        reader = DeviceReader(
            "AA:BB:CC:DD:EE:FF",
            AC180P(),
            asyncio.Future,
        )
        reader.current_registers = ReadableRegisters(142, 1)
        reader.notify_future = asyncio.Future()
        reader.notify_response = bytearray()

        # Stale response with wrong byte count (4 bytes instead of 2)
        stale_payload = b"\x01\x03\x04\x00\x10\x00\x20"
        stale_frame = stale_payload + struct.pack("<H", modbus_crc(stale_payload))
        reader._on_data(stale_frame)
        self.assertFalse(reader.notify_future.done())

        # Stale response with wrong slave address
        wrong_slave = b"\x02\x03\x02\x01\x5e"
        reader._on_data(wrong_slave + struct.pack("<H", modbus_crc(wrong_slave)))
        self.assertFalse(reader.notify_future.done())

        # Now the genuine matching response arrives
        good_payload = b"\x01\x03\x02\x01\x5e"
        good_frame = good_payload + struct.pack("<H", modbus_crc(good_payload))
        reader._on_data(good_frame)

        self.assertTrue(reader.notify_future.done())
        self.assertEqual(reader.notify_future.result(), good_frame)


class TestDeviceReaderStaticRegisterCaching(unittest.IsolatedAsyncioTestCase):
    def _make_client(self) -> ChunkedClientMock:
        client = ChunkedClientMock(chunk_size=20)
        client.add_r_int(102, 85)
        client.add_r_int(104, 120)
        client.add_r_sstr(110, "AC180P", 12)
        client.add_r_sn(116, 2349001455280)
        client.add_r_int(142, 350)
        client.add_r_int(1114, 12296)
        client.add_r_int(1115, 3)
        client.add_r_int(1117, 12195)
        client.add_r_int(1118, 3)
        client.add_r_int(6175, 10304)
        client.add_r_int(6176, 1)
        return client

    async def test_second_poll_skips_static_registers_and_serves_cached_values(self):
        client = self._make_client()
        connection = MockDeviceConnection(client)
        reader = DeviceReader(
            "AA:BB:CC:DD:EE:FF",
            AC180P(),
            asyncio.Future,
            connection=connection,
        )

        # Poll #1: cold cache -> full coalesced reads (13 blocks including 102..119, 1114..1118 & 6175)
        data1 = await reader.read()
        self.assertIsNotNone(data1)
        self.assertEqual(data1.get(FieldName.DEVICE_TYPE.value), "AC180P")
        self.assertEqual(data1.get(FieldName.DEVICE_SN.value), 2349001455280)
        self.assertIn(FieldName.VER_BMS.value, data1)
        self.assertEqual(len(client.requests), 13)
        self.assertIn((1114, 5), client.requests)
        self.assertIn((6175, 2), client.requests)
        self.assertIn((102, 18), client.requests)

        # Update dynamic SOC and run Poll #2: warm cache -> skips 1114..1118 & 6175 and shrinks 102..119 -> 102..104
        client.requests.clear()
        client.add_r_int(102, 84)
        data2 = await reader.read()

        self.assertIsNotNone(data2)
        self.assertEqual(data2.get(FieldName.BATTERY_SOC.value), 84)
        self.assertEqual(data2.get(FieldName.DEVICE_TYPE.value), "AC180P")
        self.assertEqual(data2.get(FieldName.DEVICE_SN.value), 2349001455280)
        self.assertEqual(data2.get(FieldName.VER_ARM.value), data1.get(FieldName.VER_ARM.value))
        self.assertEqual(data2.get(FieldName.VER_DSP.value), data1.get(FieldName.VER_DSP.value))
        self.assertEqual(data2.get(FieldName.VER_BMS.value), data1.get(FieldName.VER_BMS.value))
        self.assertEqual(len(client.requests), 11)
        self.assertNotIn((1114, 5), client.requests)
        self.assertNotIn((6175, 2), client.requests)
        self.assertIn((102, 3), client.requests)

    async def test_static_cache_expires_after_24h_ttl(self):
        client = self._make_client()
        connection = MockDeviceConnection(client)
        reader = DeviceReader(
            "AA:BB:CC:DD:EE:FF",
            AC180P(),
            asyncio.Future,
            connection=connection,
        )

        self.assertEqual(
            reader.config.static_cache_ttl_seconds, DEFAULT_STATIC_CACHE_TTL_SECONDS
        )
        self.assertEqual(DEFAULT_STATIC_CACHE_TTL_SECONDS, 86400.0)

        now = 1000.0
        with patch.object(reader, "_now", side_effect=lambda: now):
            await reader.read()
            self.assertEqual(len(client.requests), 13)

            # 23 hours later: still warm
            client.requests.clear()
            now = 1000.0 + 82800.0
            await reader.read()
            self.assertEqual(len(client.requests), 11)

            # 24 hours later: expired -> full re-read including 1114..1118 & 6175
            client.requests.clear()
            now = 1000.0 + 86400.0
            await reader.read()
            self.assertEqual(len(client.requests), 13)
            self.assertIn((1114, 5), client.requests)
            self.assertIn((6175, 2), client.requests)

    async def test_invalidate_static_cache_forces_full_reread(self):
        client = self._make_client()
        connection = MockDeviceConnection(client)
        reader = DeviceReader(
            "AA:BB:CC:DD:EE:FF",
            AC180P(),
            asyncio.Future,
            connection=connection,
        )

        await reader.read()
        client.requests.clear()
        reader.invalidate_static_cache()
        await reader.read()
        self.assertEqual(len(client.requests), 13)
        self.assertIn((1114, 5), client.requests)
        self.assertIn((6175, 2), client.requests)

    async def test_offline_poll_returns_none_never_stale_static_cache(self):
        client = self._make_client()
        connection = MockDeviceConnection(client)
        reader = DeviceReader(
            "AA:BB:CC:DD:EE:FF",
            AC180P(),
            asyncio.Future,
            connection=connection,
        )

        first = await reader.read()
        self.assertIsNotNone(first)

        # Simulate device going offline on second poll
        connection.ensure_connected = AsyncMock(return_value=False)
        second = await reader.read()
        self.assertIsNone(second)

    async def test_cache_disabled_always_reads_full_registers(self):
        client = self._make_client()
        connection = MockDeviceConnection(client)
        reader = DeviceReader(
            "AA:BB:CC:DD:EE:FF",
            AC180P(),
            asyncio.Future,
            config=DeviceReaderConfig(cache_static_fields=False),
            connection=connection,
        )

        await reader.read()
        client.requests.clear()
        await reader.read()
        self.assertEqual(len(client.requests), 13)
        self.assertIn((1114, 5), client.requests)
        self.assertIn((6175, 2), client.requests)


class TestDeviceReaderGattErrorFastAbort(unittest.IsolatedAsyncioTestCase):
    async def test_bleak_error_aborts_immediately_logs_detail_and_invalidates_cache(self):
        from bleak.exc import BleakCharacteristicNotFoundError

        class FailingWriteClient(MockClientForSharedConnection):
            def __init__(self):
                super().__init__()
                self.write_calls = 0

            async def write_gatt_char(self, char_specifier, data, response=None):
                self.write_calls += 1
                raise BleakCharacteristicNotFoundError(
                    "0000ff02-0000-1000-8000-00805f9b34fb"
                )

        client = FailingWriteClient()
        connection = MockDeviceConnection(client)
        connection.invalidate_services_cache = MagicMock()

        reader = DeviceReader(
            "CF:87:0F:F1:A0:84",
            AC180P(),
            asyncio.Future,
            connection=connection,
        )

        with self.assertLogs(reader.logger.name, level="WARNING") as cm:
            data = await reader.read()

        self.assertIsNone(data)
        self.assertEqual(client.write_calls, 1)
        connection.invalidate_services_cache.assert_called_once()
        joined = "\n".join(cm.output)
        self.assertIn("BleakCharacteristicNotFoundError", joined)
        self.assertIn("0000ff02", joined)
