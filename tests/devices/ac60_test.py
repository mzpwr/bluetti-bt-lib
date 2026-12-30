import asyncio
from decimal import Decimal
import struct
import unittest

from bluetti_bt_lib import DeviceReader, FieldName
from bluetti_bt_lib.devices import AC60
from bluetti_bt_lib.enums import AC60LedMode, ChargingMode, DisplayMode, EcoMode
from bluetti_bt_lib.registers import WriteableRegister
from bluetti_bt_lib.utils.bleak_client_mock import ClientMockNoEncryption, r_int, r_sn, r_sstr


class AC60PackBankMock(ClientMockNoEncryption):
    """Mock client switching BMS bank 6100..6203 on writes to register 7000."""

    def __init__(self, pack_banks: dict[int, dict[int, bytes]], initial_selector: int = 1):
        super().__init__()
        self._pack_banks = pack_banks
        self.selector_writes: list[int] = []
        self._apply_bank(initial_selector)

    def _apply_bank(self, slot: int) -> None:
        self.add_r_int(7000, slot)
        # Clear 6100..6203
        self._bytemap[6100 * 2 : 6204 * 2] = bytearray((6204 - 6100) * 2)
        for addr, raw in self._pack_banks.get(slot, {}).items():
            self._bytemap[addr * 2 : addr * 2 + len(raw)] = raw

    async def write_gatt_char(self, char_specifier, data, response=None):
        raw = bytes(data)
        _, func_code, addr, val_or_qty = struct.unpack_from("!BBHH", raw)
        if func_code == 6 and addr == 7000:
            self.selector_writes.append(val_or_qty)
            self._apply_bank(val_or_qty)
            if hasattr(self, "_callback") and self._callback is not None:
                res = self._callback(char_specifier, bytearray(raw))
                if asyncio.iscoroutine(res):
                    await res
            return
        await super().write_gatt_char(char_specifier, data, response=response)


def build_pack_bank(
    pack_idx: int,
    pack_type: str,
    pack_sn: int,
    voltage_cv: int,
    soc: int,
    soh: int,
    temp_raw: int,
    bms_lo: int,
    bms_hi: int,
) -> dict[int, bytes]:
    return {
        6100: r_int(pack_idx),
        6101: r_sstr(pack_type, 6),
        6107: r_sn(pack_sn),
        6111: r_int(voltage_cv),
        6113: r_int(soc),
        6114: r_int(soh),
        6120: r_int(temp_raw),
        6175: r_int(bms_lo),
        6176: r_int(bms_hi),
    }


class TestAC60(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self._createMock()

    def _createMock(self):
        pack_banks = {
            0: build_pack_bank(0, "AC60", 2300000000002, 2361, 100, 84, 73, 37471, 1),  # 1030.07, 33C
            1: build_pack_bank(1, "B80P", 2300000000003, 2359, 100, 94, 65, 38867, 1),  # 1044.03, 25C
            2: build_pack_bank(2, "", 0, 0, 0, 0, 0, 0, 0),  # empty slot
        }
        # Start pointed at pack 2 (B80P) to verify DeviceReader syncs main VER_BMS to pack 1
        self.ble_mock = AC60PackBankMock(pack_banks, initial_selector=1)

        self.ble_mock.add_r_int(102, 100)
        self.ble_mock.add_r_int(104, 8610)
        self.ble_mock.add_r_sstr(110, "AC60", 6)
        self.ble_mock.add_r_sn(116, 2300000000001)

        self.ble_mock.add_r_int(140, 4)
        self.ble_mock.add_r_int(142, 40)
        self.ble_mock.add_r_int(144, 0)
        self.ble_mock.add_r_int(146, 38)

        self.ble_mock.add_r_int(1114, 10999)  # 2076.07
        self.ble_mock.add_r_int(1115, 3)
        self.ble_mock.add_r_int(1117, 10896)  # 2075.04
        self.ble_mock.add_r_int(1118, 3)

        self.ble_mock.add_r_int(1213, 0)
        self.ble_mock.add_r_int(1214, 0)
        self.ble_mock.add_r_int(1300, 499)
        self.ble_mock.add_r_int(1314, 2317)
        self.ble_mock.add_r_int(1315, 8)
        self.ble_mock.add_r_int(1500, 499)
        self.ble_mock.add_r_int(1511, 2298)

        self.ble_mock.add_r_int(2007, 0)
        self.ble_mock.add_r_int(2011, 1)
        self.ble_mock.add_r_int(2012, 1)
        self.ble_mock.add_r_int(2014, 0)
        self.ble_mock.add_r_int(2015, 4)
        self.ble_mock.add_r_int(2016, 5)
        self.ble_mock.add_r_int(2017, 0)
        self.ble_mock.add_r_int(2018, 4)
        self.ble_mock.add_r_int(2019, 10)
        self.ble_mock.add_r_int(2020, 1)
        self.ble_mock.add_r_int(2021, 1)
        self.ble_mock.add_r_int(2067, 3)
        self.ble_mock.add_r_int(2225, 1)

        self.ble_mock.add_r_int(6006, 89)

    async def test_ac60_main_and_packs(self):
        device = AC60()
        reader = DeviceReader(
            "00:11:00:11:00:11",
            device,
            asyncio.Future,
            ble_client=self.ble_mock,
        )

        data = await reader.read()

        self.assertIsNotNone(data)

        # Main fields
        self.assertEqual(data.get(FieldName.BATTERY_SOC.value), 100)
        self.assertAlmostEqual(
            float(data.get(FieldName.TIME_REMAINING.value)), 8610 / 60, places=4
        )
        self.assertEqual(data.get(FieldName.DEVICE_TYPE.value), "AC60")
        self.assertEqual(data.get(FieldName.VER_ARM.value), Decimal("2076.07"))
        self.assertEqual(data.get(FieldName.VER_DSP.value), Decimal("2075.04"))
        self.assertEqual(data.get(FieldName.VER_BMS.value), Decimal("1030.07"))
        self.assertEqual(data.get(FieldName.DC_INPUT_VOLTAGE.value), Decimal("0.0"))
        self.assertEqual(data.get(FieldName.DC_INPUT_CURRENT.value), Decimal("0.0"))
        self.assertEqual(data.get(FieldName.AC_INPUT_FREQUENCY.value), Decimal("49.9"))
        self.assertEqual(data.get(FieldName.AC_INPUT_VOLTAGE.value), Decimal("231.7"))
        self.assertEqual(data.get(FieldName.AC_INPUT_CURRENT.value), Decimal("0.8"))
        self.assertEqual(data.get(FieldName.AC_OUTPUT_FREQUENCY.value), Decimal("49.9"))
        self.assertEqual(data.get(FieldName.AC_OUTPUT_VOLTAGE.value), Decimal("229.8"))
        self.assertEqual(data.get(FieldName.CTRL_LED_MODE.value), AC60LedMode.OFF)
        self.assertEqual(data.get(FieldName.CTRL_ECO_DC.value), False)
        self.assertEqual(data.get(FieldName.CTRL_ECO_TIME_MODE_DC.value), EcoMode.HOURS4)
        self.assertEqual(data.get(FieldName.CTRL_ECO_MIN_POWER_DC.value), 5)
        self.assertEqual(data.get(FieldName.CTRL_ECO_AC.value), False)
        self.assertEqual(data.get(FieldName.CTRL_ECO_TIME_MODE_AC.value), EcoMode.HOURS4)
        self.assertEqual(data.get(FieldName.CTRL_ECO_MIN_POWER_AC.value), 10)
        self.assertEqual(
            data.get(FieldName.CTRL_CHARGING_MODE.value), ChargingMode.SILENT
        )
        self.assertEqual(
            data.get(FieldName.CTRL_DISPLAY_TIMEOUT.value), DisplayMode.MIN1
        )
        self.assertEqual(data.get(FieldName.CTRL_GRID_STABILIZING.value), True)
        self.assertEqual(data.get(FieldName.BATTERY_SOH.value), 89)

        # Pack 1 (AC60 internal)
        self.assertEqual(data.get(f"pack_1_{FieldName.PACK_TYPE.value}"), "AC60")
        self.assertEqual(data.get(f"pack_1_{FieldName.PACK_SN.value}"), 2300000000002)
        self.assertEqual(data.get(f"pack_1_{FieldName.PACK_VOLTAGE.value}"), Decimal("23.61"))
        self.assertEqual(data.get(f"pack_1_{FieldName.PACK_BATTERY_SOC.value}"), 100)
        self.assertEqual(data.get(f"pack_1_{FieldName.BATTERY_SOH.value}"), 84)
        self.assertEqual(data.get(f"pack_1_{FieldName.BATTERY_TEMPERATURE.value}"), Decimal("33"))
        self.assertEqual(data.get(f"pack_1_{FieldName.VER_BMS.value}"), Decimal("1030.07"))

        # Pack 2 (B80P expansion)
        self.assertEqual(data.get(f"pack_2_{FieldName.PACK_TYPE.value}"), "B80P")
        self.assertEqual(data.get(f"pack_2_{FieldName.PACK_SN.value}"), 2300000000003)
        self.assertEqual(data.get(f"pack_2_{FieldName.PACK_VOLTAGE.value}"), Decimal("23.59"))
        self.assertEqual(data.get(f"pack_2_{FieldName.PACK_BATTERY_SOC.value}"), 100)
        self.assertEqual(data.get(f"pack_2_{FieldName.BATTERY_SOH.value}"), 94)
        self.assertEqual(data.get(f"pack_2_{FieldName.BATTERY_TEMPERATURE.value}"), Decimal("25"))
        self.assertEqual(data.get(f"pack_2_{FieldName.VER_BMS.value}"), Decimal("1044.03"))

        # Empty slot 3 omitted
        self.assertFalse(any(k.startswith("pack_3_") for k in data))

        # Selector scanned 0, 1, 2 and restored back to 0 (pack 1)
        self.assertEqual(self.ble_mock.selector_writes, [0, 1, 2, 0])

    def test_ac60_field_layout_and_writes(self):
        device = AC60()
        number_fields = {f.name: f for f in device.get_number_fields()}
        sensor_names = {f.name for f in device.get_sensor_fields()}
        select_names = {f.name for f in device.get_select_fields()}
        switch_names = {f.name for f in device.get_switch_fields()}
        static_names = {f.name for f in device.static_fields}

        self.assertEqual(device.max_packs, 3)
        self.assertEqual(device.pack_settle_seconds, 0.25)

        self.assertEqual(
            (
                number_fields[FieldName.CTRL_ECO_MIN_POWER_DC.value].min,
                number_fields[FieldName.CTRL_ECO_MIN_POWER_DC.value].max,
            ),
            (5, 10),
        )
        self.assertEqual(
            (
                number_fields[FieldName.CTRL_ECO_MIN_POWER_AC.value].min,
                number_fields[FieldName.CTRL_ECO_MIN_POWER_AC.value].max,
            ),
            (10, 30),
        )
        self.assertNotIn(FieldName.CTRL_ECO_MIN_POWER_DC.value, sensor_names)
        self.assertNotIn(FieldName.CTRL_ECO_MIN_POWER_AC.value, sensor_names)
        self.assertIn(FieldName.CTRL_LED_MODE.value, select_names)
        self.assertIn(FieldName.CTRL_DISPLAY_TIMEOUT.value, select_names)
        self.assertIn(FieldName.CTRL_GRID_STABILIZING.value, switch_names)
        for sf in (FieldName.VER_ARM, FieldName.VER_DSP, FieldName.VER_BMS):
            self.assertIn(sf.value, static_names)

        # Register 2067 must remain in its own 1-reg block
        blocks_with_2067 = [
            r
            for r in device.polling_registers
            if r.starting_address <= 2067 < r.starting_address + r.quantity
        ]
        self.assertEqual(len(blocks_with_2067), 1)
        self.assertEqual((blocks_with_2067[0].starting_address, blocks_with_2067[0].quantity), (2067, 1))

        # Write commands
        self.assertEqual(
            bytes(device.build_write_command(FieldName.CTRL_LED_MODE.value, "MEDIUM")),
            bytes(WriteableRegister(2007, 1)),
        )
        self.assertEqual(
            bytes(device.build_write_command(FieldName.CTRL_LED_MODE.value, AC60LedMode.SOS)),
            bytes(WriteableRegister(2007, 3)),
        )
        self.assertEqual(
            bytes(device.build_write_command(FieldName.CTRL_ECO_MIN_POWER_DC.value, 6)),
            bytes(WriteableRegister(2016, 6)),
        )
        self.assertEqual(
            bytes(device.build_write_command(FieldName.CTRL_ECO_MIN_POWER_AC.value, 15)),
            bytes(WriteableRegister(2019, 15)),
        )
        self.assertEqual(
            bytes(device.build_write_command(FieldName.CTRL_DISPLAY_TIMEOUT.value, DisplayMode.MIN5)),
            bytes(WriteableRegister(2067, 4)),
        )
        self.assertEqual(
            bytes(device.build_write_command(FieldName.CTRL_GRID_STABILIZING.value, False)),
            bytes(WriteableRegister(2225, 0)),
        )
        self.assertEqual(bytes(device.get_pack_selector(1)), bytes(WriteableRegister(7000, 0)))
        self.assertEqual(bytes(device.get_pack_selector(2)), bytes(WriteableRegister(7000, 1)))
        self.assertEqual(bytes(device.get_pack_selector(3)), bytes(WriteableRegister(7000, 2)))

    async def test_ac60_soh_out_of_range(self):
        self.ble_mock.add_r_int(6006, 0)
        reader = DeviceReader(
            "00:11:00:11:00:11",
            AC60(),
            asyncio.Future,
            ble_client=self.ble_mock,
        )

        data = await reader.read()

        self.assertIsNotNone(data)
        self.assertNotIn(FieldName.BATTERY_SOH.value, data)
