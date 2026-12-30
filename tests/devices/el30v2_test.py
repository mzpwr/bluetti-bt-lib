import asyncio
from decimal import Decimal
import unittest

from bluetti_bt_lib import DeviceReader, FieldName
from bluetti_bt_lib.devices import EL30V2
from bluetti_bt_lib.enums import ChargingMode, DisplayMode, EcoMode
from bluetti_bt_lib.registers import WriteableRegister
from bluetti_bt_lib.utils.bleak_client_mock import ClientMockNoEncryption


class TestEL30V2(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Validated register snapshot from real EL30V22633138476062 (AC output off, grid 234.0 V)
        self.ble_mock = ClientMockNoEncryption()

        self.ble_mock.add_r_int(102, 89)
        self.ble_mock.add_r_int(104, 2328)
        self.ble_mock.add_r_sstr(110, "EL30V2", 6)
        self.ble_mock.add_r_sn(116, 2633138476062)

        self.ble_mock.add_r_int(140, 0)
        self.ble_mock.add_r_int(142, 0)
        self.ble_mock.add_r_int(144, 0)
        self.ble_mock.add_r_int(146, 0)
        self.ble_mock.add_r_int(154, 0)

        self.ble_mock.add_r_int(1213, 0)
        self.ble_mock.add_r_int(1214, 0)
        self.ble_mock.add_r_int(1300, 499)
        self.ble_mock.add_r_int(1314, 2340)
        self.ble_mock.add_r_int(1315, 0)
        self.ble_mock.add_r_int(1431, 0)
        self.ble_mock.add_r_int(1500, 500)
        # reg 1511 mirrors grid input on EL30V2 and must not be used for AC_OUTPUT_VOLTAGE
        self.ble_mock.add_r_int(1511, 2323)

        self.ble_mock.add_r_int(2011, 0)
        self.ble_mock.add_r_int(2012, 1)
        self.ble_mock.add_r_int(2014, 0)
        self.ble_mock.add_r_int(2015, 4)
        self.ble_mock.add_r_int(2016, 5)
        self.ble_mock.add_r_int(2017, 0)
        self.ble_mock.add_r_int(2018, 1)
        self.ble_mock.add_r_int(2019, 10)
        self.ble_mock.add_r_int(2020, 0)
        self.ble_mock.add_r_int(2021, 0)
        self.ble_mock.add_r_int(2022, 10)
        self.ble_mock.add_r_int(2023, 90)
        self.ble_mock.add_r_int(2067, 3)

        self.ble_mock.add_r_int(6006, 97)
        self.ble_mock.add_r_int(6175, 43173)
        self.ble_mock.add_r_int(6176, 1)
        self.ble_mock.add_r_sstr(12002, "LAN", 16)

    async def test_el30v2_read_snapshot(self):
        reader = DeviceReader(
            "00:11:00:11:00:11",
            EL30V2(),
            asyncio.Future,
            ble_client=self.ble_mock,
        )
        data = await reader.read()

        self.assertIsNotNone(data)
        self.assertEqual(data.get(FieldName.DEVICE_TYPE.value), "EL30V2")
        self.assertEqual(data.get(FieldName.BATTERY_SOC.value), 89)
        self.assertAlmostEqual(
            float(data.get(FieldName.TIME_REMAINING.value)), 2328 / 60, places=4
        )
        self.assertEqual(data.get(FieldName.AC_INPUT_FREQUENCY.value), Decimal("49.9"))
        self.assertEqual(data.get(FieldName.AC_INPUT_VOLTAGE.value), Decimal("234.0"))
        self.assertEqual(data.get(FieldName.AC_INPUT_CURRENT.value), Decimal("0.0"))
        self.assertEqual(data.get(FieldName.AC_OUTPUT_VOLTAGE.value), Decimal("0.0"))
        self.assertEqual(data.get(FieldName.AC_OUTPUT_FREQUENCY.value), Decimal("50.0"))
        self.assertEqual(data.get(FieldName.CTRL_AC.value), False)
        self.assertEqual(data.get(FieldName.CTRL_DC.value), True)
        self.assertEqual(data.get(FieldName.CTRL_ECO_TIME_MODE_DC.value), EcoMode.HOURS4)
        self.assertEqual(data.get(FieldName.CTRL_ECO_MIN_POWER_DC.value), 5)
        self.assertEqual(data.get(FieldName.CTRL_ECO_TIME_MODE_AC.value), EcoMode.HOURS1)
        self.assertEqual(data.get(FieldName.CTRL_ECO_MIN_POWER_AC.value), 10)
        self.assertEqual(
            data.get(FieldName.CTRL_CHARGING_MODE.value), ChargingMode.STANDARD
        )
        self.assertEqual(data.get(FieldName.BATTERY_SOC_RANGE_START.value), 10)
        self.assertEqual(data.get(FieldName.BATTERY_SOC_RANGE_END.value), 90)
        self.assertEqual(
            data.get(FieldName.CTRL_DISPLAY_TIMEOUT.value), DisplayMode.MIN1
        )
        self.assertEqual(data.get(FieldName.BATTERY_SOH.value), 97)
        self.assertEqual(data.get(FieldName.VER_BMS.value), Decimal("1087.09"))
        self.assertEqual(data.get(FieldName.WIFI_NAME.value), "LAN")

    def test_el30v2_field_layout_and_exclusions(self):
        device = EL30V2()
        addresses = {f.address for f in device.fields}
        for excluded in (1511, 2005, 2008, 2207, 6007):
            self.assertNotIn(excluded, addresses)

        number_names = {f.name for f in device.get_number_fields()}
        sensor_names = {f.name for f in device.get_sensor_fields()}
        select_names = {f.name for f in device.get_select_fields()}

        self.assertIn(FieldName.BATTERY_SOC_RANGE_START.value, number_names)
        self.assertIn(FieldName.BATTERY_SOC_RANGE_END.value, number_names)
        self.assertNotIn(FieldName.BATTERY_SOC_RANGE_START.value, sensor_names)
        self.assertNotIn(FieldName.BATTERY_SOC_RANGE_END.value, sensor_names)
        self.assertIn(FieldName.CTRL_DISPLAY_TIMEOUT.value, select_names)

    def test_el30v2_write_commands(self):
        device = EL30V2()
        cmd_start = device.build_write_command(FieldName.BATTERY_SOC_RANGE_START.value, 15)
        cmd_end = device.build_write_command(FieldName.BATTERY_SOC_RANGE_END.value, 85)
        cmd_disp_str = device.build_write_command(
            FieldName.CTRL_DISPLAY_TIMEOUT.value, "MIN5"
        )
        cmd_disp_enum = device.build_write_command(
            FieldName.CTRL_DISPLAY_TIMEOUT.value, DisplayMode.MIN5
        )
        self.assertIsInstance(cmd_start, WriteableRegister)
        self.assertEqual(bytes(cmd_start), bytes(WriteableRegister(2022, 15)))
        self.assertEqual(bytes(cmd_end), bytes(WriteableRegister(2023, 85)))
        self.assertEqual(bytes(cmd_disp_str), bytes(WriteableRegister(2067, 4)))
        self.assertEqual(bytes(cmd_disp_enum), bytes(WriteableRegister(2067, 4)))

    async def test_el30v2_soh_out_of_range_omitted(self):
        self.ble_mock.add_r_int(6006, 0)
        reader = DeviceReader(
            "00:11:00:11:00:11",
            EL30V2(),
            asyncio.Future,
            ble_client=self.ble_mock,
        )
        data = await reader.read()
        self.assertIsNotNone(data)
        self.assertNotIn(FieldName.BATTERY_SOH.value, data)
