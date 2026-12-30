import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from bleak.exc import BleakCharacteristicNotFoundError, BleakError

from bluetti_bt_lib.bluetooth.device_connection import DeviceConnection


class MockClient:
    is_connected = True


class TestDeviceConnectionCallbacks(unittest.TestCase):
    def _conn(self) -> DeviceConnection:
        return DeviceConnection("AA:BB:CC:DD:EE:FF")

    def test_dispatch_data_calls_registered_callback(self):
        conn = self._conn()
        received = []
        conn.set_data_callback(received.append)
        conn._dispatch_data(b"\x01\x02")
        self.assertEqual(received, [b"\x01\x02"])

    def test_dispatch_data_without_callback_does_not_raise(self):
        conn = self._conn()
        conn._dispatch_data(b"\x01\x02")

    def test_clear_data_callback_stops_dispatch(self):
        conn = self._conn()
        received = []
        conn.set_data_callback(received.append)
        conn.clear_data_callback()
        conn._dispatch_data(b"\x01\x02")
        self.assertEqual(received, [])

    def test_replacing_callback_dispatches_to_new_one_only(self):
        conn = self._conn()
        first, second = [], []
        conn.set_data_callback(first.append)
        conn.set_data_callback(second.append)
        conn._dispatch_data(b"\xff")
        self.assertEqual(first, [])
        self.assertEqual(second, [b"\xff"])

    def test_dispatch_delivers_exact_bytes(self):
        conn = self._conn()
        received = []
        conn.set_data_callback(received.append)
        payload = bytes(range(20))
        conn._dispatch_data(payload)
        self.assertEqual(received[0], payload)


class TestDeviceConnectionFragmentBuffering(unittest.IsolatedAsyncioTestCase):
    async def test_fragmented_encrypted_payload_reassembled(self):
        conn = DeviceConnection("AA:BB:CC:DD:EE:FF", use_encryption=True)
        conn._encryption.unsecure_aes_key = bytes(16)
        conn._encryption.unsecure_aes_iv = bytes(16)
        conn._encryption.secure_aes_key = bytes(range(16))

        received = []
        conn.set_data_callback(received.append)

        plaintext = b"\x01\x03\x02\x00\x64\xb9\xaf"
        encrypted = conn._encryption.aes_encrypt(
            plaintext, conn._encryption.secure_aes_key, None
        )
        # Deliver in two fragments across BLE notification packets
        split = len(encrypted) // 2
        await conn._on_notification(0, bytearray(encrypted[:split]))
        self.assertEqual(received, [])
        await conn._on_notification(0, bytearray(encrypted[split:]))
        self.assertEqual(received, [plaintext])


class TestDeviceConnectionIsConnected(unittest.TestCase):
    def test_is_connected_false_when_no_client(self):
        conn = DeviceConnection("AA:BB:CC:DD:EE:FF")
        self.assertFalse(conn.is_connected)

    def test_is_connected_true_when_client_connected(self):
        conn = DeviceConnection("AA:BB:CC:DD:EE:FF")
        conn._client = MockClient()
        self.assertTrue(conn.is_connected)

    def test_is_connected_false_when_client_reports_disconnected(self):
        conn = DeviceConnection("AA:BB:CC:DD:EE:FF")
        client = MockClient()
        client.is_connected = False
        conn._client = client
        self.assertFalse(conn.is_connected)

    def test_address_property_returns_address(self):
        conn = DeviceConnection("AA:BB:CC:DD:EE:FF")
        self.assertEqual(conn.address, "AA:BB:CC:DD:EE:FF")


class TestDeviceConnectionDisconnect(unittest.IsolatedAsyncioTestCase):
    async def test_disconnect_sets_client_to_none(self):
        conn = DeviceConnection("AA:BB:CC:DD:EE:FF")
        conn._client = MockClient()
        conn._client.stop_notify = AsyncMock()
        conn._client.disconnect = AsyncMock()
        await conn.disconnect()
        self.assertIsNone(conn._client)

    async def test_disconnect_resets_encryption(self):
        conn = DeviceConnection("AA:BB:CC:DD:EE:FF")
        conn._client = MockClient()
        conn._client.stop_notify = AsyncMock()
        conn._client.disconnect = AsyncMock()
        conn._encryption.reset = MagicMock()
        await conn.disconnect()
        conn._encryption.reset.assert_called_once()

    async def test_disconnect_when_no_client_does_not_raise(self):
        conn = DeviceConnection("AA:BB:CC:DD:EE:FF")
        await conn.disconnect()


class TestDeviceConnectionEnsureConnected(unittest.IsolatedAsyncioTestCase):
    async def test_ensure_connected_skips_connect_when_already_connected(self):
        conn = DeviceConnection("AA:BB:CC:DD:EE:FF")
        conn._client = MockClient()
        conn.connect = AsyncMock(side_effect=AssertionError("should not reconnect"))
        result = await conn.ensure_connected()
        self.assertTrue(result)

    async def test_ensure_connected_calls_connect_when_disconnected(self):
        conn = DeviceConnection("AA:BB:CC:DD:EE:FF")
        conn.connect = AsyncMock(return_value=True)
        result = await conn.ensure_connected()
        conn.connect.assert_called_once()
        self.assertTrue(result)

    async def test_ensure_connected_returns_false_when_connect_fails(self):
        conn = DeviceConnection("AA:BB:CC:DD:EE:FF")
        conn.connect = AsyncMock(return_value=False)
        result = await conn.ensure_connected()
        self.assertFalse(result)


class TestDeviceConnectionBleDeviceProvider(unittest.IsolatedAsyncioTestCase):
    async def test_find_device_uses_provider_without_scanning(self):
        fake_device = MagicMock()
        fake_device.name = "AC60"
        provider = MagicMock(return_value=fake_device)
        conn = DeviceConnection(
            "AA:BB:CC:DD:EE:FF", ble_device_provider=provider
        )

        with patch(
            "bluetti_bt_lib.bluetooth.device_connection.BleakScanner.find_device_by_address",
            new_callable=AsyncMock,
        ) as mock_scan:
            device = await conn._find_device()

        self.assertIs(device, fake_device)
        provider.assert_called_once()
        mock_scan.assert_not_called()

    async def test_find_device_returns_none_when_provider_returns_none(self):
        provider = MagicMock(return_value=None)
        conn = DeviceConnection(
            "AA:BB:CC:DD:EE:FF", ble_device_provider=provider
        )

        with patch(
            "bluetti_bt_lib.bluetooth.device_connection.BleakScanner.find_device_by_address",
            new_callable=AsyncMock,
        ) as mock_scan:
            device = await conn._find_device()

        self.assertIsNone(device)
        provider.assert_called_once()
        mock_scan.assert_not_called()

    async def test_establish_client_passes_max_attempts_and_ble_device_callback(self):
        initial_device = MagicMock()
        initial_device.name = "AC180P"
        refreshed_device = MagicMock()
        provider = MagicMock(side_effect=[refreshed_device, None])
        conn = DeviceConnection(
            "AA:BB:CC:DD:EE:FF",
            ble_device_provider=provider,
            max_attempts=3,
        )

        with patch(
            "bluetti_bt_lib.bluetooth.device_connection.establish_connection",
            new_callable=AsyncMock,
            return_value=MockClient(),
        ) as mock_est:
            await conn._establish_client(initial_device)

        _, kwargs = mock_est.call_args
        self.assertEqual(kwargs["max_attempts"], 3)
        cb = kwargs["ble_device_callback"]
        self.assertIsNotNone(cb)
        # First retry gets refreshed device; second retry (provider -> None) falls back to initial_device
        self.assertIs(cb(), refreshed_device)
        self.assertIs(cb(), initial_device)

    async def test_establish_client_defaults_without_provider(self):
        initial_device = MagicMock()
        initial_device.name = "AC180P"
        conn = DeviceConnection("AA:BB:CC:DD:EE:FF")

        with patch(
            "bluetti_bt_lib.bluetooth.device_connection.establish_connection",
            new_callable=AsyncMock,
            return_value=MockClient(),
        ) as mock_est:
            await conn._establish_client(initial_device)

        _, kwargs = mock_est.call_args
        self.assertEqual(kwargs["max_attempts"], 10)
        self.assertIsNone(kwargs["ble_device_callback"])
        self.assertTrue(kwargs["use_services_cache"])


class TestDeviceConnectionGattCacheRecovery(unittest.IsolatedAsyncioTestCase):
    async def test_connect_retries_without_service_cache_on_missing_characteristic(self):
        fake_device = MagicMock()
        fake_device.name = "EL10"
        stale_client = MagicMock()
        stale_client.is_connected = True
        stale_client.start_notify = AsyncMock(
            side_effect=BleakCharacteristicNotFoundError("0000ff01-0000-1000-8000-00805f9b34fb")
        )
        stale_client.stop_notify = AsyncMock()
        stale_client.disconnect = AsyncMock()

        fresh_client = MagicMock()
        fresh_client.is_connected = True
        fresh_client.start_notify = AsyncMock()
        fresh_client.stop_notify = AsyncMock()
        fresh_client.disconnect = AsyncMock()

        conn = DeviceConnection(
            "AA:BB:CC:DD:EE:FF",
            ble_device_provider=MagicMock(return_value=fake_device),
        )

        with patch(
            "bluetti_bt_lib.bluetooth.device_connection.establish_connection",
            new_callable=AsyncMock,
            side_effect=[stale_client, fresh_client],
        ) as mock_est:
            ok = await conn.connect()

        self.assertTrue(ok)
        self.assertEqual(mock_est.call_count, 2)
        self.assertTrue(mock_est.call_args_list[0].kwargs["use_services_cache"])
        self.assertFalse(mock_est.call_args_list[1].kwargs["use_services_cache"])
        stale_client.disconnect.assert_awaited_once()
        self.assertIs(conn.client, fresh_client)

    async def test_connect_returns_false_when_uncached_retry_also_missing_characteristic(self):
        fake_device = MagicMock()
        fake_device.name = "EL10"
        bad_client = MagicMock()
        bad_client.is_connected = True
        bad_client.start_notify = AsyncMock(
            side_effect=BleakError(
                "Characteristic 0000ff01-0000-1000-8000-00805f9b34fb was not found!"
            )
        )
        bad_client.stop_notify = AsyncMock()
        bad_client.disconnect = AsyncMock()

        conn = DeviceConnection(
            "AA:BB:CC:DD:EE:FF",
            ble_device_provider=MagicMock(return_value=fake_device),
        )

        with patch(
            "bluetti_bt_lib.bluetooth.device_connection.establish_connection",
            new_callable=AsyncMock,
            return_value=bad_client,
        ) as mock_est:
            ok = await conn.connect()

        self.assertFalse(ok)
        self.assertEqual(mock_est.call_count, 2)
        self.assertIsNone(conn.client)

    async def test_connect_does_not_retry_uncached_on_unrelated_bleak_error(self):
        fake_device = MagicMock()
        fake_device.name = "EL10"
        conn = DeviceConnection(
            "AA:BB:CC:DD:EE:FF",
            ble_device_provider=MagicMock(return_value=fake_device),
        )

        with patch(
            "bluetti_bt_lib.bluetooth.device_connection.establish_connection",
            new_callable=AsyncMock,
            side_effect=BleakError("Input/output error"),
        ) as mock_est:
            ok = await conn.connect()

        self.assertFalse(ok)
        self.assertEqual(mock_est.call_count, 1)

    async def test_connect_retries_uncached_and_clears_cache_on_missing_write_uuid(self):
        from bluetti_bt_lib.const import NOTIFY_UUID, WRITE_UUID

        fake_device = MagicMock()
        fake_device.name = "AC180P"

        stale_client = MagicMock()
        stale_client.is_connected = True
        stale_client.services.get_characteristic.side_effect = (
            lambda u: MagicMock() if u == NOTIFY_UUID else None
        )
        stale_client.clear_cache = AsyncMock()
        stale_client.stop_notify = AsyncMock()
        stale_client.disconnect = AsyncMock()

        fresh_client = MagicMock()
        fresh_client.is_connected = True
        fresh_client.services.get_characteristic.side_effect = (
            lambda u: MagicMock() if u in (NOTIFY_UUID, WRITE_UUID) else None
        )
        fresh_client.start_notify = AsyncMock()
        fresh_client.stop_notify = AsyncMock()
        fresh_client.disconnect = AsyncMock()

        conn = DeviceConnection(
            "CF:87:0F:F1:A0:84",
            ble_device_provider=MagicMock(return_value=fake_device),
        )

        with patch(
            "bluetti_bt_lib.bluetooth.device_connection.establish_connection",
            new_callable=AsyncMock,
            side_effect=[stale_client, fresh_client],
        ) as mock_est:
            ok = await conn.connect()

        self.assertTrue(ok)
        self.assertEqual(mock_est.call_count, 2)
        self.assertTrue(mock_est.call_args_list[0].kwargs["use_services_cache"])
        self.assertFalse(mock_est.call_args_list[1].kwargs["use_services_cache"])
        stale_client.clear_cache.assert_awaited_once()
        stale_client.disconnect.assert_awaited_once()
        self.assertIs(conn.client, fresh_client)

    async def test_invalidate_services_cache_forces_uncached_next_connect_once(self):
        fake_device = MagicMock()
        fake_device.name = "AC180P"
        client = MagicMock()
        client.is_connected = True
        client.start_notify = AsyncMock()
        client.stop_notify = AsyncMock()
        client.disconnect = AsyncMock()

        conn = DeviceConnection(
            "CF:87:0F:F1:A0:84",
            ble_device_provider=MagicMock(return_value=fake_device),
        )
        conn.invalidate_services_cache()

        with patch(
            "bluetti_bt_lib.bluetooth.device_connection.establish_connection",
            new_callable=AsyncMock,
            return_value=client,
        ) as mock_est:
            ok1 = await conn.connect()
            ok2 = await conn.connect()

        self.assertTrue(ok1)
        self.assertTrue(ok2)
        self.assertFalse(mock_est.call_args_list[0].kwargs["use_services_cache"])
        self.assertTrue(mock_est.call_args_list[1].kwargs["use_services_cache"])
