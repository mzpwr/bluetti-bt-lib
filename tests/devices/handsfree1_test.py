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

    def test_handsfree1_field_groups(self):
        device = Handsfree1()
        switch_names = {f.name for f in device.get_switch_fields()}
        select_names = {f.name for f in device.get_select_fields()}
        sensor_names = {f.name for f in device.get_sensor_fields()}

        self.assertEqual(
            switch_names,
            {
                FieldName.CTRL_AC.value,
                FieldName.CTRL_DC.value,
                FieldName.CTRL_ECO_DC.value,
                FieldName.CTRL_ECO_AC.value,
                FieldName.CTRL_POWER_LIFTING.value,
            },
        )
        self.assertEqual(
            select_names,
            {
                FieldName.CTRL_ECO_TIME_MODE_DC.value,
                FieldName.CTRL_ECO_TIME_MODE_AC.value,
                FieldName.CTRL_CHARGING_MODE.value,
            },
        )
        self.assertIn(FieldName.BATTERY_SOH.value, sensor_names)
        self.assertIn(FieldName.BATTERY_TEMPERATURE.value, sensor_names)
        self.assertIn(FieldName.VER_BMS.value, sensor_names)
        self.assertIn(FieldName.CTRL_ECO_MIN_POWER_AC.value, sensor_names)
        self.assertIn(FieldName.CTRL_ECO_MIN_POWER_DC.value, sensor_names)

    def test_handsfree1_write_commands(self):
        device = Handsfree1()

        expected_writes = [
            (FieldName.CTRL_AC.value, True, 2011, 1),
            (FieldName.CTRL_DC.value, False, 2012, 0),
            (FieldName.CTRL_ECO_DC.value, True, 2014, 1),
            (FieldName.CTRL_ECO_TIME_MODE_DC.value, "HOURS2", 2015, 2),
            (FieldName.CTRL_ECO_AC.value, False, 2017, 0),
            (FieldName.CTRL_ECO_TIME_MODE_AC.value, "HOURS4", 2018, 4),
            (FieldName.CTRL_CHARGING_MODE.value, "SILENT", 2020, 1),
            (FieldName.CTRL_POWER_LIFTING.value, True, 2021, 1),
        ]
        for field_name, value, exp_addr, exp_val in expected_writes:
            cmd = device.build_write_command(field_name, value)
            self.assertIsNotNone(cmd, f"Expected write command for {field_name}")
            self.assertEqual(cmd.address, exp_addr)
            self.assertEqual(cmd.value, exp_val)

        # Read-only Eco min power registers should not build write commands
        self.assertIsNone(
            device.build_write_command(FieldName.CTRL_ECO_MIN_POWER_DC.value, 5)
        )
        self.assertIsNone(
            device.build_write_command(FieldName.CTRL_ECO_MIN_POWER_AC.value, 10)
        )
