import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from bluetti_bt_lib.bluetooth.device_recognizer import recognize_device
from bluetti_bt_lib.fields import FieldName


class TestDeviceRecognizer(unittest.IsolatedAsyncioTestCase):
    async def test_recognize_device_passes_provider_and_max_attempts_and_disconnects(self):
        provider = MagicMock(name="ble_device_provider")
        created_connections = []

        class FakeConnection:
            def __init__(self, mac, use_encryption=False, ble_device_provider=None, max_attempts=10):
                self.mac = mac
                self.use_encryption = use_encryption
                self.ble_device_provider = ble_device_provider
                self.max_attempts = max_attempts
                self.disconnect = AsyncMock()
                created_connections.append(self)

        read_results = [
            # V2 encrypted -> None (simulate non-encrypted V2 device like AC60)
            None,
            # V2 unencrypted -> DEVICE_TYPE, then DEVICE_SN on same connection
            {FieldName.DEVICE_TYPE.value: "AC60"},
            {FieldName.DEVICE_SN.value: 2329000819450},
        ]

        class FakeReader:
            def __init__(self, mac, device, future_builder, config, connection=None):
                self.config = config
                self.connection = connection
                self._disconnect_task = None

            async def read(self, only_registers=None, raw=False):
                return read_results.pop(0)

        with patch(
            "bluetti_bt_lib.bluetooth.device_recognizer.DeviceConnection",
            side_effect=FakeConnection,
        ), patch(
            "bluetti_bt_lib.bluetooth.device_recognizer.DeviceReader",
            side_effect=FakeReader,
        ):
            result = await recognize_device(
                "E4:CD:51:40:7C:D5",
                asyncio.Future,
                ble_device_provider=provider,
                max_attempts=2,
            )

        self.assertIsNotNone(result)
        self.assertEqual(result.name, "AC60")
        self.assertEqual(result.iot_version, 2)
        self.assertFalse(result.encrypted)
        self.assertEqual(result.sn, 2329000819450)
        self.assertEqual(result.full_name, "AC602329000819450")

        # Tried V2 encrypted, then V2 unencrypted; both got provider + max_attempts=2 and disconnected
        self.assertEqual(len(created_connections), 2)
        for conn in created_connections:
            self.assertIs(conn.ble_device_provider, provider)
            self.assertEqual(conn.max_attempts, 2)
            conn.disconnect.assert_awaited_once()

    async def test_recognize_device_disconnects_all_candidates_when_unrecognized(self):
        created_connections = []

        class FakeConnection:
            def __init__(self, mac, use_encryption=False, ble_device_provider=None, max_attempts=10):
                self.disconnect = AsyncMock()
                created_connections.append(self)

        class FakeReader:
            def __init__(self, mac, device, future_builder, config, connection=None):
                self._disconnect_task = None

            async def read(self, only_registers=None, raw=False):
                return None

        with patch(
            "bluetti_bt_lib.bluetooth.device_recognizer.DeviceConnection",
            side_effect=FakeConnection,
        ), patch(
            "bluetti_bt_lib.bluetooth.device_recognizer.DeviceReader",
            side_effect=FakeReader,
        ):
            result = await recognize_device(
                "AA:BB:CC:DD:EE:FF",
                asyncio.Future,
                max_attempts=3,
            )

        self.assertIsNone(result)
        # 2 base devices (V2, V1) x 2 encryption modes = 4 attempts, all disconnected
        self.assertEqual(len(created_connections), 4)
        for conn in created_connections:
            conn.disconnect.assert_awaited_once()
