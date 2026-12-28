import asyncio
from decimal import Decimal
import unittest

from bluetti_bt_lib.utils.bleak_client_mock import ClientMockNoEncryption
from bluetti_bt_lib.devices import Handsfree1
from bluetti_bt_lib.enums import ChargingMode, EcoMode
from bluetti_bt_lib import DeviceReader, FieldName


class TestHandsfree1(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self._createMock()

    def _createMock(self):
        # Raw values validated on real Handsfree 1 (Handsfree 12437000105117)
        self.ble_mock = ClientMockNoEncryption()

        self.ble_mock.add_r_int(102, 93)
        self.ble_mock.add_r_int(104, 277)
        self.ble_mock.add_r_sstr(110, "Handsfree 1", 12)
        self.ble_mock.add_r_sn(116, 2437000105117)

        self.ble_mock.add_r_int(140, 6)
        self.ble_mock.add_r_int(142, 0)
        self.ble_mock.add_r_int(144, 0)
        self.ble_mock.add_r_int(146, 0)
        self.ble_mock.add_r_int(154, 8)

        self.ble_mock.add_r_int(1213, 0)
        self.ble_mock.add_r_int(1214, 0)
        self.ble_mock.add_r_int(1300, 0)
        self.ble_mock.add_r_int(1314, 0)
        self.ble_mock.add_r_int(1315, 0)
        self.ble_mock.add_r_int(1500, 499)
        self.ble_mock.add_r_int(1511, 0)

        self.ble_mock.add_r_int(2011, 0)
        self.ble_mock.add_r_int(2012, 1)
        self.ble_mock.add_r_int(2014, 0)
        self.ble_mock.add_r_int(2015, 4)
        self.ble_mock.add_r_int(2016, 5)
        self.ble_mock.add_r_int(2017, 1)
        self.ble_mock.add_r_int(2018, 4)
        self.ble_mock.add_r_int(2019, 10)
        self.ble_mock.add_r_int(2020, 1)
        self.ble_mock.add_r_int(2021, 0)

        self.ble_mock.add_r_int(6006, 99)
        self.ble_mock.add_r_int(6007, 67)
        # VersionField 2149.04 = 214904 = 0x00034778 -> low word 0x4778, high word 0x0003
        self.ble_mock.add_r_int(6175, 0x4778)
        self.ble_mock.add_r_int(6176, 0x0003)

    async def test_handsfree1(self):
        device = Handsfree1()
        reader = DeviceReader(
            "00:11:00:11:00:11",
            device,
            asyncio.Future,
            ble_client=self.ble_mock,
        )

        data = await reader.read()

        self.assertIsNotNone(data)
        self.assertEqual(data.get(FieldName.BATTERY_SOC.value), 93)
        self.assertEqual(data.get(FieldName.TIME_REMAINING.value), Decimal("27.7"))
        self.assertEqual(data.get(FieldName.DEVICE_TYPE.value), "Handsfree 1")
        self.assertEqual(data.get(FieldName.DC_OUTPUT_POWER.value), 6)
        self.assertEqual(data.get(FieldName.POWER_GENERATION.value), Decimal("0.8"))
        self.assertEqual(data.get(FieldName.AC_OUTPUT_FREQUENCY.value), Decimal("49.9"))
        self.assertEqual(data.get(FieldName.CTRL_AC.value), False)
        self.assertEqual(data.get(FieldName.CTRL_DC.value), True)
        self.assertEqual(data.get(FieldName.CTRL_ECO_DC.value), False)
        self.assertEqual(data.get(FieldName.CTRL_ECO_TIME_MODE_DC.value), EcoMode.HOURS4)
        self.assertEqual(data.get(FieldName.CTRL_ECO_MIN_POWER_DC.value), 5)
        self.assertEqual(data.get(FieldName.CTRL_ECO_AC.value), True)
        self.assertEqual(data.get(FieldName.CTRL_ECO_TIME_MODE_AC.value), EcoMode.HOURS4)
        self.assertEqual(data.get(FieldName.CTRL_ECO_MIN_POWER_AC.value), 10)
        self.assertEqual(
            data.get(FieldName.CTRL_CHARGING_MODE.value), ChargingMode.SILENT
        )
        self.assertEqual(data.get(FieldName.CTRL_POWER_LIFTING.value), False)
        self.assertEqual(data.get(FieldName.BATTERY_SOH.value), 99)
        self.assertEqual(data.get(FieldName.BATTERY_TEMPERATURE.value), Decimal("27"))
        self.assertEqual(data.get(FieldName.VER_BMS.value), Decimal("2149.04"))

    async def test_handsfree1_no_temperature_sensor(self):
        self.ble_mock.add_r_int(6007, 0)
        reader = DeviceReader(
            "00:11:00:11:00:11",
            Handsfree1(),
            asyncio.Future,
            ble_client=self.ble_mock,
        )

        data = await reader.read()

        self.assertIsNotNone(data)
        self.assertNotIn(FieldName.BATTERY_TEMPERATURE.value, data)

    async def test_handsfree1_out_of_range(self):
        self.ble_mock.add_r_int(6006, 0)
        self.ble_mock.add_r_int(6007, 0xFFFF)
        reader = DeviceReader(
            "00:11:00:11:00:11",
            Handsfree1(),
            asyncio.Future,
            ble_client=self.ble_mock,
        )

        data = await reader.read()

        self.assertIsNotNone(data)
        self.assertNotIn(FieldName.BATTERY_SOH.value, data)
        self.assertNotIn(FieldName.BATTERY_TEMPERATURE.value, data)

    def test_handsfree1_write_commands(self):
        device = Handsfree1()
        cmd_ac = device.build_write_command(FieldName.CTRL_AC.value, True)
        self.assertIsNotNone(cmd_ac)
        self.assertEqual(cmd_ac.address, 2011)
        self.assertEqual(cmd_ac.value, 1)

        cmd_mode = device.build_write_command(
            FieldName.CTRL_CHARGING_MODE.value, "SILENT"
        )
        self.assertIsNotNone(cmd_mode)
        self.assertEqual(cmd_mode.address, 2020)
        self.assertEqual(cmd_mode.value, 1)
