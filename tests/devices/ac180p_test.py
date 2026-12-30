import asyncio
from decimal import Decimal
import unittest

from bluetti_bt_lib.utils.bleak_client_mock import ClientMockNoEncryption
from bluetti_bt_lib.devices import AC180P
from bluetti_bt_lib.enums import ChargingMode, DisplayMode, EcoMode
from bluetti_bt_lib.registers import WriteableRegister
from bluetti_bt_lib import DeviceReader, FieldName


class TestAC180P(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self._createMock()

    def _createMock(self):
        # Raw values read from a real AC180P (IoT protocol 2004)
        self.ble_mock = ClientMockNoEncryption()

        self.ble_mock.add_r_int(102, 51)
        self.ble_mock.add_r_int(104, 3346)
        self.ble_mock.add_r_sstr(110, "AC180P", 6)
        self.ble_mock.add_r_sn(116, 2335000530383)

        self.ble_mock.add_r_int(140, 0)
        self.ble_mock.add_r_int(142, 0)
        self.ble_mock.add_r_int(144, 53)
        self.ble_mock.add_r_int(146, 0)

        self.ble_mock.add_r_int(1114, 12296)
        self.ble_mock.add_r_int(1115, 3)
        self.ble_mock.add_r_int(1117, 12195)
        self.ble_mock.add_r_int(1118, 3)

        self.ble_mock.add_r_int(1213, 0x0175)
        self.ble_mock.add_r_int(1214, 0x000E)
        self.ble_mock.add_r_int(1300, 499)
        self.ble_mock.add_r_int(1314, 0x000B)
        self.ble_mock.add_r_int(1315, 16)
        self.ble_mock.add_r_int(1500, 0x01F3)
        self.ble_mock.add_r_int(1511, 0x08FA)

        self.ble_mock.add_r_int(2011, 1)
        self.ble_mock.add_r_int(2012, 0)
        self.ble_mock.add_r_int(2014, 0)
        self.ble_mock.add_r_int(2015, 4)
        self.ble_mock.add_r_int(2016, 5)
        self.ble_mock.add_r_int(2017, 0)
        self.ble_mock.add_r_int(2018, 4)
        self.ble_mock.add_r_int(2019, 15)
        self.ble_mock.add_r_int(2020, 0)
        self.ble_mock.add_r_int(2021, 1)
        self.ble_mock.add_r_int(2067, 4)
        self.ble_mock.add_r_int(2225, 1)
        self.ble_mock.add_r_int(2226, 1)

        self.ble_mock.add_r_int(6006, 0x0064)
        self.ble_mock.add_r_int(6007, 0x0049)
        self.ble_mock.add_r_int(6175, 38365)
        self.ble_mock.add_r_int(6176, 1)

    async def test_ac180p(self):
        device = AC180P()
        reader = DeviceReader(
            "00:11:00:11:00:11",
            device,
            asyncio.Future,
            ble_client=self.ble_mock,
        )

        data = await reader.read()

        self.assertIsNotNone(data)

        self.assertEqual(data.get(FieldName.BATTERY_SOC.value), 51)
        self.assertAlmostEqual(
            float(data.get(FieldName.TIME_REMAINING.value)), 3346 / 60, places=4
        )
        self.assertEqual(data.get(FieldName.DEVICE_TYPE.value), "AC180P")
        self.assertEqual(data.get(FieldName.DC_INPUT_POWER.value), 53)
        self.assertEqual(data.get(FieldName.VER_ARM.value), Decimal("2089.04"))
        self.assertEqual(data.get(FieldName.VER_DSP.value), Decimal("2088.03"))
        self.assertEqual(data.get(FieldName.DC_INPUT_VOLTAGE.value), Decimal("37.3"))
        self.assertEqual(data.get(FieldName.DC_INPUT_CURRENT.value), Decimal("1.4"))
        self.assertEqual(data.get(FieldName.AC_INPUT_FREQUENCY.value), Decimal("49.9"))
        self.assertEqual(data.get(FieldName.AC_INPUT_VOLTAGE.value), Decimal("1.1"))
        self.assertEqual(data.get(FieldName.AC_INPUT_CURRENT.value), Decimal("1.6"))
        self.assertEqual(data.get(FieldName.AC_OUTPUT_FREQUENCY.value), Decimal("49.9"))
        self.assertEqual(data.get(FieldName.AC_OUTPUT_VOLTAGE.value), Decimal("229.8"))
        self.assertEqual(data.get(FieldName.CTRL_ECO_DC.value), False)
        self.assertEqual(data.get(FieldName.CTRL_ECO_TIME_MODE_DC.value), EcoMode.HOURS4)
        self.assertEqual(data.get(FieldName.CTRL_ECO_MIN_POWER_DC.value), 5)
        self.assertEqual(data.get(FieldName.CTRL_ECO_AC.value), False)
        self.assertEqual(data.get(FieldName.CTRL_ECO_TIME_MODE_AC.value), EcoMode.HOURS4)
        self.assertEqual(data.get(FieldName.CTRL_ECO_MIN_POWER_AC.value), 15)
        self.assertEqual(
            data.get(FieldName.CTRL_CHARGING_MODE.value), ChargingMode.STANDARD
        )
        self.assertEqual(
            data.get(FieldName.CTRL_DISPLAY_TIMEOUT.value), DisplayMode.MIN5
        )
        self.assertEqual(data.get(FieldName.CTRL_GRID_STABILIZING.value), True)
        self.assertEqual(data.get(FieldName.CTRL_SYSTEM_SWITCH_RECOVERY.value), True)
        self.assertEqual(data.get(FieldName.BATTERY_SOH.value), 100)
        self.assertEqual(data.get(FieldName.BATTERY_TEMPERATURE.value), 33)
        self.assertEqual(data.get(FieldName.VER_BMS.value), Decimal("1039.01"))

    def test_ac180p_field_layout_and_exclusions(self):
        device = AC180P()
        addresses = {f.address for f in device.fields}
        for excluded in (2005, 2022, 2023, 12002):
            self.assertNotIn(excluded, addresses)

        number_fields = {f.name: f for f in device.get_number_fields()}
        sensor_names = {f.name for f in device.get_sensor_fields()}
        select_names = {f.name for f in device.get_select_fields()}
        switch_names = {f.name for f in device.get_switch_fields()}
        static_names = {f.name for f in device.static_fields}

        self.assertIn(FieldName.CTRL_ECO_MIN_POWER_DC.value, number_fields)
        self.assertEqual(number_fields[FieldName.CTRL_ECO_MIN_POWER_DC.value].min, 5)
        self.assertEqual(number_fields[FieldName.CTRL_ECO_MIN_POWER_DC.value].max, 10)
        self.assertIn(FieldName.CTRL_ECO_MIN_POWER_AC.value, number_fields)
        self.assertEqual(number_fields[FieldName.CTRL_ECO_MIN_POWER_AC.value].min, 15)
        self.assertEqual(number_fields[FieldName.CTRL_ECO_MIN_POWER_AC.value].max, 30)
        self.assertNotIn(FieldName.CTRL_ECO_MIN_POWER_DC.value, sensor_names)
        self.assertNotIn(FieldName.CTRL_ECO_MIN_POWER_AC.value, sensor_names)

        self.assertIn(FieldName.CTRL_DISPLAY_TIMEOUT.value, select_names)
        self.assertIn(FieldName.CTRL_GRID_STABILIZING.value, switch_names)
        self.assertIn(FieldName.CTRL_SYSTEM_SWITCH_RECOVERY.value, switch_names)

        for static_field in (
            FieldName.VER_ARM,
            FieldName.VER_DSP,
            FieldName.VER_BMS,
            FieldName.DEVICE_TYPE,
            FieldName.DEVICE_SN,
        ):
            self.assertIn(static_field.value, static_names)

        # Register 2068 is unmapped on AC180P; ensure polling block for 2067 does not overshoot it
        blocks_with_2067 = [
            r
            for r in device.polling_registers
            if r.starting_address <= 2067 < r.starting_address + r.quantity
        ]
        self.assertEqual(len(blocks_with_2067), 1)
        block = blocks_with_2067[0]
        self.assertEqual(block.starting_address, 2067)
        self.assertEqual(block.quantity, 1)

    def test_ac180p_write_commands(self):
        device = AC180P()
        cmd_eco_dc = device.build_write_command(FieldName.CTRL_ECO_MIN_POWER_DC.value, 6)
        cmd_eco_ac = device.build_write_command(FieldName.CTRL_ECO_MIN_POWER_AC.value, 20)
        cmd_disp_str = device.build_write_command(
            FieldName.CTRL_DISPLAY_TIMEOUT.value, "MIN1"
        )
        cmd_disp_enum = device.build_write_command(
            FieldName.CTRL_DISPLAY_TIMEOUT.value, DisplayMode.MIN1
        )
        cmd_grid_on = device.build_write_command(
            FieldName.CTRL_GRID_STABILIZING.value, True
        )
        cmd_grid_off = device.build_write_command(
            FieldName.CTRL_GRID_STABILIZING.value, False
        )
        cmd_rec_on = device.build_write_command(
            FieldName.CTRL_SYSTEM_SWITCH_RECOVERY.value, True
        )
        cmd_rec_off = device.build_write_command(
            FieldName.CTRL_SYSTEM_SWITCH_RECOVERY.value, False
        )

        self.assertIsInstance(cmd_eco_dc, WriteableRegister)
        self.assertEqual(bytes(cmd_eco_dc), bytes(WriteableRegister(2016, 6)))
        self.assertEqual(bytes(cmd_eco_ac), bytes(WriteableRegister(2019, 20)))
        self.assertEqual(bytes(cmd_disp_str), bytes(WriteableRegister(2067, 3)))
        self.assertEqual(bytes(cmd_disp_enum), bytes(WriteableRegister(2067, 3)))
        self.assertEqual(bytes(cmd_grid_on), bytes(WriteableRegister(2225, 1)))
        self.assertEqual(bytes(cmd_grid_off), bytes(WriteableRegister(2225, 0)))
        self.assertEqual(bytes(cmd_rec_on), bytes(WriteableRegister(2226, 1)))
        self.assertEqual(bytes(cmd_rec_off), bytes(WriteableRegister(2226, 0)))

    async def test_ac180p_no_temperature_sensor(self):
        self.ble_mock.add_r_int(6007, 0)
        reader = DeviceReader(
            "00:11:00:11:00:11",
            AC180P(),
            asyncio.Future,
            ble_client=self.ble_mock,
        )

        data = await reader.read()

        self.assertIsNotNone(data)
        self.assertNotIn(FieldName.BATTERY_TEMPERATURE.value, data)

    async def test_ac180p_out_of_range(self):
        self.ble_mock.add_r_int(6006, 0)
        self.ble_mock.add_r_int(6007, 0xFFFF)
        reader = DeviceReader(
            "00:11:00:11:00:11",
            AC180P(),
            asyncio.Future,
            ble_client=self.ble_mock,
        )

        data = await reader.read()

        self.assertIsNotNone(data)
        self.assertNotIn(FieldName.BATTERY_SOH.value, data)
        self.assertNotIn(FieldName.BATTERY_TEMPERATURE.value, data)
