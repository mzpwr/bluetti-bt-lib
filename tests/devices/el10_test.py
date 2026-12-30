import asyncio
from decimal import Decimal
import unittest

from bluetti_bt_lib import DeviceReader, FieldName
from bluetti_bt_lib.devices import EL10
from bluetti_bt_lib.enums import (
    ChargingMode,
    DisplayMode,
    EcoMode,
    EL10Dc5521Voltage,
    EL10DcInputSource,
    EL10LedMode,
    EL10SocMaxLevel,
)
from bluetti_bt_lib.registers import WriteableRegister
from bluetti_bt_lib.utils.bleak_client_mock import ClientMockNoEncryption


class TestEL10(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Synthetic placeholder serial number with validated EL10 register values
        self.ble_mock = ClientMockNoEncryption()

        self.ble_mock.add_r_int(102, 90)
        self.ble_mock.add_r_int(104, 27)
        self.ble_mock.add_r_sstr(110, "EL10", 6)
        self.ble_mock.add_r_sn(116, 1000000000001)

        self.ble_mock.add_r_int(140, 0)
        self.ble_mock.add_r_int(142, 0)
        self.ble_mock.add_r_int(144, 0)
        self.ble_mock.add_r_int(146, 46)
        self.ble_mock.add_r_int(154, 0)

        self.ble_mock.add_r_int(1114, 11110)
        self.ble_mock.add_r_int(1115, 1528)
        self.ble_mock.add_r_int(1117, 46645)
        self.ble_mock.add_r_int(1118, 1527)

        self.ble_mock.add_r_int(1213, 0)
        self.ble_mock.add_r_int(1214, 0)
        self.ble_mock.add_r_int(1300, 499)
        self.ble_mock.add_r_int(1314, 2328)
        self.ble_mock.add_r_int(1315, 2)
        self.ble_mock.add_r_int(1500, 499)
        self.ble_mock.add_r_int(1511, 2309)

        self.ble_mock.add_r_int(2007, 0)
        self.ble_mock.add_r_int(2011, 1)
        self.ble_mock.add_r_int(2012, 1)
        self.ble_mock.add_r_int(2014, 0)
        self.ble_mock.add_r_int(2015, 4)
        self.ble_mock.add_r_int(2016, 10)
        self.ble_mock.add_r_int(2017, 1)
        self.ble_mock.add_r_int(2018, 4)
        self.ble_mock.add_r_int(2019, 15)
        self.ble_mock.add_r_int(2020, 1)
        self.ble_mock.add_r_int(2021, 0)
        self.ble_mock.add_r_int(2067, 4)
        self.ble_mock.add_r_int(2083, 25600)
        self.ble_mock.add_r_int(2085, 1)
        self.ble_mock.add_r_int(2225, 1)
        self.ble_mock.add_r_int(2226, 1)
        self.ble_mock.add_r_int(2269, 1)

        self.ble_mock.add_r_int(6175, 11110)
        self.ble_mock.add_r_int(6176, 1528)

    async def test_el10_read_snapshot(self):
        device = EL10()
        reader = DeviceReader(
            "00:11:00:11:00:11",
            device,
            asyncio.Future,
            ble_client=self.ble_mock,
        )

        data = await reader.read()

        self.assertIsNotNone(data)
        self.assertEqual(data.get(FieldName.DEVICE_TYPE.value), "EL10")
        self.assertEqual(data.get(FieldName.BATTERY_SOC.value), 90)
        self.assertAlmostEqual(
            float(data.get(FieldName.TIME_REMAINING.value)), 27 / 60, places=4
        )
        self.assertEqual(data.get(FieldName.AC_INPUT_POWER.value), 46)
        self.assertEqual(data.get(FieldName.VER_ARM.value), Decimal("1001501.18"))
        self.assertEqual(data.get(FieldName.VER_DSP.value), Decimal("1001201.17"))
        self.assertEqual(data.get(FieldName.VER_BMS.value), Decimal("1001501.18"))
        self.assertEqual(data.get(FieldName.AC_INPUT_FREQUENCY.value), Decimal("49.9"))
        self.assertEqual(data.get(FieldName.AC_INPUT_VOLTAGE.value), Decimal("232.8"))
        self.assertEqual(data.get(FieldName.AC_INPUT_CURRENT.value), Decimal("0.2"))
        self.assertEqual(data.get(FieldName.AC_OUTPUT_FREQUENCY.value), Decimal("49.9"))
        self.assertEqual(data.get(FieldName.AC_OUTPUT_VOLTAGE.value), Decimal("230.9"))
        self.assertEqual(data.get(FieldName.CTRL_LED_MODE.value), EL10LedMode.OFF)
        self.assertEqual(data.get(FieldName.CTRL_AC.value), True)
        self.assertEqual(data.get(FieldName.CTRL_DC.value), True)
        self.assertEqual(data.get(FieldName.CTRL_ECO_DC.value), False)
        self.assertEqual(data.get(FieldName.CTRL_ECO_TIME_MODE_DC.value), EcoMode.HOURS4)
        self.assertEqual(data.get(FieldName.CTRL_ECO_MIN_POWER_DC.value), 10)
        self.assertEqual(data.get(FieldName.CTRL_ECO_AC.value), True)
        self.assertEqual(data.get(FieldName.CTRL_ECO_TIME_MODE_AC.value), EcoMode.HOURS4)
        self.assertEqual(data.get(FieldName.CTRL_ECO_MIN_POWER_AC.value), 15)
        self.assertEqual(
            data.get(FieldName.CTRL_CHARGING_MODE.value), ChargingMode.SILENT
        )
        self.assertEqual(data.get(FieldName.CTRL_POWER_LIFTING.value), False)
        self.assertEqual(
            data.get(FieldName.CTRL_DISPLAY_TIMEOUT.value), DisplayMode.MIN5
        )
        self.assertEqual(
            data.get(FieldName.BATTERY_SOC_RANGE_END.value), EL10SocMaxLevel.PCT100
        )
        self.assertEqual(
            data.get(FieldName.CTRL_DC5521_VOLTAGE.value), EL10Dc5521Voltage.V13_5
        )
        self.assertEqual(data.get(FieldName.CTRL_GRID_STABILIZING.value), True)
        self.assertEqual(data.get(FieldName.CTRL_SYSTEM_SWITCH_RECOVERY.value), True)
        self.assertEqual(
            data.get(FieldName.CTRL_DC_INPUT_SOURCE.value), EL10DcInputSource.OTHER
        )
        self.assertNotIn(FieldName.BATTERY_SOC_RANGE_START.value, data)

    def test_el10_field_layout_and_unused_registers_removed(self):
        device = EL10()
        addresses = {f.address for f in device.fields}
        for excluded in (2022, 2023, 6006, 6007, 12002, *range(2258, 2266)):
            self.assertNotIn(excluded, addresses)
        for required in (1114, 1117, 2083, 2085, 2225, 2226, 2269):
            self.assertIn(required, addresses)

        field_names = {f.name for f in device.fields}
        self.assertNotIn(FieldName.BATTERY_SOC_RANGE_START.value, field_names)

        select_names = {f.name for f in device.get_select_fields()}
        switch_names = {f.name for f in device.get_switch_fields()}
        sensor_names = {f.name for f in device.get_sensor_fields()}
        number_fields = {f.name: f for f in device.get_number_fields()}
        static_names = {f.name for f in device.static_fields}

        self.assertIn(FieldName.BATTERY_SOC_RANGE_END.value, select_names)
        self.assertIn(FieldName.CTRL_DC5521_VOLTAGE.value, select_names)
        self.assertIn(FieldName.CTRL_DC_INPUT_SOURCE.value, select_names)
        self.assertIn(FieldName.CTRL_GRID_STABILIZING.value, switch_names)
        self.assertIn(FieldName.CTRL_SYSTEM_SWITCH_RECOVERY.value, switch_names)

        self.assertIn(FieldName.CTRL_ECO_MIN_POWER_DC.value, number_fields)
        self.assertEqual(number_fields[FieldName.CTRL_ECO_MIN_POWER_DC.value].min, 5)
        self.assertEqual(number_fields[FieldName.CTRL_ECO_MIN_POWER_DC.value].max, 10)
        self.assertIn(FieldName.CTRL_ECO_MIN_POWER_AC.value, number_fields)
        self.assertEqual(number_fields[FieldName.CTRL_ECO_MIN_POWER_AC.value].min, 15)
        self.assertEqual(number_fields[FieldName.CTRL_ECO_MIN_POWER_AC.value].max, 30)

        for non_sensor in (
            FieldName.BATTERY_SOC_RANGE_END.value,
            FieldName.CTRL_ECO_MIN_POWER_DC.value,
            FieldName.CTRL_ECO_MIN_POWER_AC.value,
            FieldName.CTRL_DC5521_VOLTAGE.value,
            FieldName.CTRL_DC_INPUT_SOURCE.value,
        ):
            self.assertNotIn(non_sensor, sensor_names)

        for static_name in (
            FieldName.VER_ARM.value,
            FieldName.VER_DSP.value,
            FieldName.VER_BMS.value,
        ):
            self.assertIn(static_name, static_names)

    def test_el10_wave6d_write_commands(self):
        device = EL10()
        checks = [
            (FieldName.CTRL_ECO_MIN_POWER_DC.value, 6, 2016, 6),
            (FieldName.CTRL_ECO_MIN_POWER_AC.value, 20, 2019, 20),
            (FieldName.CTRL_DC5521_VOLTAGE.value, "V13_5", 2085, 1),
            (FieldName.CTRL_DC5521_VOLTAGE.value, EL10Dc5521Voltage.V12_5, 2085, 2),
            (FieldName.CTRL_GRID_STABILIZING.value, True, 2225, 1),
            (FieldName.CTRL_GRID_STABILIZING.value, False, 2225, 0),
            (FieldName.CTRL_SYSTEM_SWITCH_RECOVERY.value, True, 2226, 1),
            (FieldName.CTRL_SYSTEM_SWITCH_RECOVERY.value, False, 2226, 0),
            (FieldName.CTRL_DC_INPUT_SOURCE.value, "OTHER", 2269, 1),
            (FieldName.CTRL_DC_INPUT_SOURCE.value, EL10DcInputSource.PV, 2269, 2),
        ]
        for field_name, val, addr, raw_val in checks:
            with self.subTest(field=field_name, value=val):
                cmd = device.build_write_command(field_name, val)
                self.assertIsInstance(cmd, WriteableRegister)
                self.assertEqual(bytes(cmd), bytes(WriteableRegister(addr, raw_val)))

    async def test_el10_soc_max_presets_parse_and_write(self):
        device = EL10()
        presets = [
            (20480, EL10SocMaxLevel.PCT80),
            (21760, EL10SocMaxLevel.PCT85),
            (23040, EL10SocMaxLevel.PCT90),
            (24320, EL10SocMaxLevel.PCT95),
            (25600, EL10SocMaxLevel.PCT100),
        ]

        for raw_val, enum_val in presets:
            with self.subTest(preset=enum_val.name):
                self.ble_mock.add_r_int(2083, raw_val)
                reader = DeviceReader(
                    "00:11:00:11:00:11",
                    device,
                    asyncio.Future,
                    ble_client=self.ble_mock,
                )
                data = await reader.read()
                self.assertEqual(
                    data.get(FieldName.BATTERY_SOC_RANGE_END.value), enum_val
                )

                cmd_by_name = device.build_write_command(
                    FieldName.BATTERY_SOC_RANGE_END.value, enum_val.name
                )
                cmd_by_enum = device.build_write_command(
                    FieldName.BATTERY_SOC_RANGE_END.value, enum_val
                )
                self.assertIsInstance(cmd_by_name, WriteableRegister)
                self.assertIsInstance(cmd_by_enum, WriteableRegister)
                self.assertEqual(bytes(cmd_by_name), bytes(WriteableRegister(2083, raw_val)))
                self.assertEqual(bytes(cmd_by_enum), bytes(WriteableRegister(2083, raw_val)))

    async def test_el10_soc_max_unknown_value_is_none(self):
        self.ble_mock.add_r_int(2083, 0)
        reader = DeviceReader(
            "00:11:00:11:00:11",
            EL10(),
            asyncio.Future,
            ble_client=self.ble_mock,
        )
        data = await reader.read()
        self.assertIsNotNone(data)
        self.assertIsNone(data.get(FieldName.BATTERY_SOC_RANGE_END.value))
