from decimal import Decimal
from enum import Enum
import unittest
from bluetti_bt_lib.base_devices import BaseDeviceV2, BluettiDevice
from bluetti_bt_lib.fields import (
    BoolField,
    BoolFieldNonZero,
    EnumField,
    NumberField,
    OneWaySwitchField,
    SelectField,
    StringField,
    SerialNumberField,
    FieldName,
    SwitchField,
    UIntField,
    VersionField,
)
from bluetti_bt_lib.registers import ReadableRegisters


class Dummy(Enum):
    VALUE_0 = 0
    VALUE_1 = 1
    VALUE_2 = 2


class TestBluettiDevice(unittest.TestCase):
    def test_get_registers_empty(self):
        device = BluettiDevice(fields=[], pack_fields=[], max_packs=0)

        registers = device.get_polling_registers()
        self.assertEqual(registers, [])

        pack_registers = device.get_pack_polling_registers()
        self.assertEqual(pack_registers, [])

    def test_get_empty_fields(self):
        device = BluettiDevice(fields=[], pack_fields=[], max_packs=0)

        self.assertEqual(device.get_bool_fields(), [])
        self.assertEqual(device.get_switch_fields(), [])
        self.assertEqual(device.get_select_fields(), [])
        self.assertEqual(device.get_sensor_fields(), [])

    def test_not_implemented_methods(self):
        device = BluettiDevice(fields=[], pack_fields=[], max_packs=0)

        with self.assertRaises(NotImplementedError):
            device.get_full_registers_range()

        with self.assertRaises(NotImplementedError):
            device.get_device_type_registers()

        with self.assertRaises(NotImplementedError):
            device.get_device_sn_registers()

        with self.assertRaises(NotImplementedError):
            device.get_iot_version()

        with self.assertRaises(NotImplementedError):
            device.get_pack_selector(1)

    def test_parse(self):
        fields = [
            StringField(FieldName.DEVICE_TYPE, 200, 6),
            SerialNumberField(FieldName.DEVICE_SN, 100),
            BoolField(FieldName.CTRL_AC, 150),
        ]

        device = BluettiDevice(fields)

        raw: bytes = b"\x00\x00\x00\x01\x00\x00"

        parsed = device.parse(starting_address=149, data=raw)

        self.assertEqual(len(parsed), 1)
        self.assertTrue(parsed.get(FieldName.CTRL_AC.value))

    def test_parse_invalid(self):
        fields = [
            StringField(FieldName.DEVICE_TYPE, 200, 6),
            SerialNumberField(FieldName.DEVICE_SN, 100),
            BoolField(FieldName.CTRL_AC, 150),
        ]

        device = BluettiDevice(fields)

        raw: bytes = b"\x00\x00\x00\x02\x00\x00"

        parsed = device.parse(starting_address=149, data=raw)

        self.assertEqual(len(parsed), 1)
        self.assertIsNone(parsed.get(FieldName.CTRL_AC.value))

    def test_build_write_command(self):
        fields = [
            SwitchField(FieldName.CTRL_AC, 150),
        ]

        device = BluettiDevice(fields)

        command = device.build_write_command(FieldName.CTRL_AC.value, True)

        self.assertEqual(command.address, 150)
        self.assertEqual(command.value, 1)

    def test_build_write_command_not_writeable(self):
        fields = [
            BoolField(FieldName.CTRL_DC, 160),
        ]

        device = BluettiDevice(fields)

        command = device.build_write_command(FieldName.CTRL_DC.value, False)

        self.assertIsNone(command)

    def test_initialization_with_fields(self):
        fields = [
            StringField(FieldName.DEVICE_TYPE, 200, 6),
            SerialNumberField(FieldName.DEVICE_SN, 100),
            BoolField(FieldName.CTRL_AC, 150),
            BoolFieldNonZero(FieldName.AC_OUTPUT_ON, 2011),
        ]
        pack_fields = [
            StringField(FieldName.PACK_TYPE, 300, 6),
        ]

        device = BluettiDevice(fields=fields, pack_fields=pack_fields, max_packs=2)

        polling_registers = device.get_polling_registers()
        self.assertEqual(len(polling_registers), 4)
        self.assertIsInstance(polling_registers[0], ReadableRegisters)
        self.assertIsInstance(polling_registers[1], ReadableRegisters)
        self.assertIsInstance(polling_registers[2], ReadableRegisters)

        # Check if sorted correctly by address
        self.assertEqual(polling_registers[0].starting_address, 100)
        self.assertEqual(polling_registers[1].starting_address, 150)
        self.assertEqual(polling_registers[2].starting_address, 200)
        self.assertEqual(polling_registers[3].starting_address, 2011)

        pack_polling_registers = device.get_pack_polling_registers()
        self.assertEqual(len(pack_polling_registers), 1)
        self.assertIsInstance(pack_polling_registers[0], ReadableRegisters)
        self.assertEqual(pack_polling_registers[0].starting_address, 300)

        sensor_fields = device.get_sensor_fields()
        self.assertEqual(len(sensor_fields), 2)

        bool_fields = device.get_bool_fields()
        self.assertEqual(len(bool_fields), 2)

    def test_switch_fields(self):
        fields = [
            SwitchField(FieldName.CTRL_AC, 150),
            BoolField(FieldName.CTRL_DC, 160),
        ]

        device = BluettiDevice(fields=fields, pack_fields=[], max_packs=0)

        self.assertEqual(len(device.get_switch_fields()), 1)
        self.assertEqual(len(device.get_bool_fields()), 1)

    def test_select_fields(self):
        fields = [
            SelectField(FieldName.CTRL_CHARGING_MODE, 180, Dummy),
            EnumField(FieldName.AC_OUTPUT_MODE, 70, Dummy),
        ]

        device = BluettiDevice(fields=fields, pack_fields=[], max_packs=0)

        self.assertEqual(len(device.get_select_fields()), 1)
        self.assertEqual(len(device.get_sensor_fields()), 1)

    def test_number_fields(self):
        fields = [
            NumberField(FieldName.BATTERY_SOC_RANGE_START, 2022, min=0, max=100),
            NumberField(FieldName.BATTERY_SOC_RANGE_END, 2023, min=0, max=100),
            SwitchField(FieldName.CTRL_AC, 150),
        ]

        device = BluettiDevice(fields=fields, pack_fields=[], max_packs=0)

        self.assertEqual(len(device.get_number_fields()), 2)
        self.assertEqual(len(device.get_switch_fields()), 1)
        self.assertEqual(len(device.get_sensor_fields()), 0)

    def test_build_write_command_number_field(self):
        fields = [
            NumberField(FieldName.BATTERY_SOC_RANGE_START, 2022, min=0, max=100),
        ]

        device = BluettiDevice(fields)

        command = device.build_write_command(
            FieldName.BATTERY_SOC_RANGE_START.value, 75
        )

        self.assertEqual(command.address, 2022)
        self.assertEqual(command.value, 75)

    def test_build_write_command_number_field_float(self):
        fields = [
            NumberField(FieldName.BATTERY_SOC_RANGE_START, 2022, min=0, max=100),
        ]

        device = BluettiDevice(fields)

        command = device.build_write_command(
            FieldName.BATTERY_SOC_RANGE_START.value, 75.9
        )

        self.assertEqual(command.address, 2022)
        self.assertEqual(command.value, 75)

    def test_custom_slave_address(self):
        class Gen2Device(BluettiDevice):
            slave_address = 0

        device = Gen2Device([SwitchField(FieldName.CTRL_AC, 2011)])
        self.assertEqual(bytes(device.get_polling_registers()[0])[0], 0)
        cmd = device.build_write_command(FieldName.CTRL_AC.value, True)
        self.assertEqual(bytes(cmd)[0], 0)

    def test_coalesce_contiguous_and_small_gap_fields(self):
        fields = [
            UIntField(FieldName.BATTERY_SOC, 102),
            UIntField(FieldName.TIME_REMAINING, 104),  # gap 1
            StringField(FieldName.DEVICE_TYPE, 110, 6),  # gap 5 -> total 102..115 (14 regs)
            UIntField(FieldName.DC_OUTPUT_POWER, 140),  # gap 24 > MAX_REGISTER_GAP
            UIntField(FieldName.AC_OUTPUT_POWER, 142),  # gap 1
        ]
        device = BluettiDevice(fields)
        regs = device.get_polling_registers()
        self.assertEqual(len(regs), 2)
        self.assertEqual((regs[0].starting_address, regs[0].quantity), (102, 14))
        self.assertEqual((regs[1].starting_address, regs[1].quantity), (140, 3))

    def test_coalesce_respects_max_register_quantity(self):
        fields = [
            UIntField(FieldName.DC_OUTPUT_POWER, addr)
            for addr in range(100, 160, 5)
        ]
        device = BluettiDevice(fields)
        regs = device.get_polling_registers()
        self.assertGreater(len(regs), 1)
        for r in regs:
            self.assertLessEqual(r.quantity, BluettiDevice.MAX_REGISTER_QUANTITY)

    def test_coalesce_deduplicates_overlapping_addresses(self):
        fields = [
            SwitchField(FieldName.CTRL_AC, 2011),
            BoolFieldNonZero(FieldName.AC_OUTPUT_ON, 2011),
            SwitchField(FieldName.CTRL_DC, 2012),
        ]
        device = BluettiDevice(fields)
        regs = device.get_polling_registers()
        self.assertEqual(len(regs), 1)
        self.assertEqual((regs[0].starting_address, regs[0].quantity), (2011, 2))
        indiv = device.get_individual_registers_for_range(2011, 2)
        self.assertEqual(
            [(r.starting_address, r.quantity) for r in indiv],
            [(2011, 1), (2012, 1)],
        )

    def test_coalesce_pack_fields(self):
        pack_fields = [
            UIntField(FieldName.PACK_VOLTAGE, 98),
            UIntField(FieldName.PACK_BATTERY_SOC, 99),
            StringField(FieldName.PACK_TYPE, 100, 6),
        ]
        device = BluettiDevice(fields=[], pack_fields=pack_fields, max_packs=2)
        pack_regs = device.get_pack_polling_registers()
        self.assertEqual(len(pack_regs), 1)
        self.assertEqual((pack_regs[0].starting_address, pack_regs[0].quantity), (98, 8))

    def test_one_way_switch_fields(self):
        fields = [
            OneWaySwitchField(FieldName.CTRL_POWER_OFF, 2013),
            SwitchField(FieldName.CTRL_AC, 2011),
            BoolField(FieldName.AC_OUTPUT_ON, 2012),
        ]
        device = BluettiDevice(fields=fields)

        self.assertEqual(len(device.get_one_way_switch_fields()), 1)
        self.assertEqual(len(device.get_switch_fields()), 1)
        self.assertEqual(len(device.get_bool_fields()), 1)
        self.assertEqual(len(device.get_sensor_fields()), 0)

        cmd = device.build_write_command(FieldName.CTRL_POWER_OFF.value, True)
        self.assertIsNotNone(cmd)
        self.assertEqual(cmd.address, 2013)
        self.assertEqual(cmd.value, 1)

    def test_static_and_dynamic_polling_registers_split(self):
        fields = [
            UIntField(FieldName.BATTERY_SOC, 102),
            UIntField(FieldName.TIME_REMAINING, 104),
            StringField(FieldName.DEVICE_TYPE, 110, 6),
            SerialNumberField(FieldName.DEVICE_SN, 116),
            UIntField(FieldName.AC_OUTPUT_POWER, 142),
            VersionField(FieldName.VER_BMS, 6175),
        ]
        device = BluettiDevice(fields=fields)

        full = [(r.starting_address, r.quantity) for r in device.get_polling_registers()]
        dyn = [
            (r.starting_address, r.quantity)
            for r in device.get_dynamic_polling_registers()
        ]
        static = [
            (r.starting_address, r.quantity)
            for r in device.get_static_polling_registers()
        ]

        # Full includes 102..119 (18 regs), 142 (1 reg), and isolated 6175 (2 regs)
        self.assertEqual(full, [(102, 18), (142, 1), (6175, 2)])
        # Dynamic drops static fields: shrinks 102..119 -> 102..104 and removes 6175
        self.assertEqual(dyn, [(102, 3), (142, 1)])
        self.assertEqual(static, [(110, 10), (6175, 2)])

    def test_parse_isolates_main_and_pack_fields(self):
        device = BluettiDevice(
            fields=[VersionField(FieldName.VER_BMS, 6175)],
            pack_fields=[VersionField(FieldName.VER_BMS, 6175)],
            max_packs=2,
        )
        raw = (37471).to_bytes(2, "big") + (1).to_bytes(2, "big")
        main_parsed = device.parse(6175, raw)
        pack_parsed = device.parse(6175, raw, pack_num=2)

        self.assertEqual(main_parsed, {FieldName.VER_BMS.value: Decimal("1030.07")})
        self.assertEqual(
            pack_parsed, {f"pack_2_{FieldName.VER_BMS.value}": Decimal("1030.07")}
        )

    def test_base_device_v2_pack_selector_and_presence(self):
        device = BaseDeviceV2()
        self.assertEqual(device.pack_settle_seconds, 0.25)
        self.assertEqual(device.get_pack_selector(1).address, 7000)
        self.assertEqual(device.get_pack_selector(1).value, 0)
        self.assertEqual(device.get_pack_selector(2).value, 1)
        self.assertEqual(device.get_pack_selector(3).value, 2)
        self.assertFalse(device.is_pack_present({}, 3))
        self.assertFalse(device.is_pack_present({f"pack_3_{FieldName.PACK_TYPE.value}": ""}, 3))
        self.assertTrue(device.is_pack_present({f"pack_2_{FieldName.PACK_TYPE.value}": "B80P"}, 2))
        self.assertTrue(
            device.is_pack_present({f"pack_2_{FieldName.PACK_VOLTAGE.value}": Decimal("23.59")}, 2)
        )
