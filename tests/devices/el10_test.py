import asyncio
from decimal import Decimal
import unittest

from bluetti_bt_lib import DeviceReader, FieldName
from bluetti_bt_lib.devices import EL10
from bluetti_bt_lib.enums import (
    ChargingMode,
    DisplayMode,
    EcoMode,
    EL10LedMode,
    EL10SocMaxLevel,
)
from bluetti_bt_lib.registers import WriteableRegister
from bluetti_bt_lib.utils.bleak_client_mock import ClientMockNoEncryption


class TestEL10(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Validated register snapshot from real EL102538211055881 at 100% SOC limit
        self.ble_mock = ClientMockNoEncryption()

        self.ble_mock.add_r_int(102, 90)
        self.ble_mock.add_r_int(104, 27)
        self.ble_mock.add_r_sstr(110, "EL10", 6)
        self.ble_mock.add_r_sn(116, 2538211055881)

        self.ble_mock.add_r_int(140, 0)
        self.ble_mock.add_r_int(142, 0)
        self.ble_mock.add_r_int(144, 0)
        self.ble_mock.add_r_int(146, 46)
        self.ble_mock.add_r_int(154, 0)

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
        self.assertNotIn(FieldName.BATTERY_SOC_RANGE_START.value, data)

    def test_el10_field_layout_and_unused_registers_removed(self):
        device = EL10()
        addresses = {f.address for f in device.fields}
        self.assertNotIn(2022, addresses)
        self.assertNotIn(2023, addresses)
        self.assertIn(2083, addresses)

        field_names = {f.name for f in device.fields}
        self.assertNotIn(FieldName.BATTERY_SOC_RANGE_START.value, field_names)

        select_names = {f.name for f in device.get_select_fields()}
        sensor_names = {f.name for f in device.get_sensor_fields()}
        number_names = {f.name for f in device.get_number_fields()}
        self.assertIn(FieldName.BATTERY_SOC_RANGE_END.value, select_names)
        self.assertNotIn(FieldName.BATTERY_SOC_RANGE_END.value, sensor_names)
        self.assertNotIn(FieldName.BATTERY_SOC_RANGE_END.value, number_names)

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
