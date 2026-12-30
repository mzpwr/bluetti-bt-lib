import asyncio
from decimal import Decimal
import unittest

from bluetti_bt_lib import DeviceReader, FieldName
from bluetti_bt_lib.devices import AC60P
from bluetti_bt_lib.enums import AC60LedMode, ChargingMode, DisplayMode, EcoMode
from bluetti_bt_lib.registers import WriteableRegister
from tests.devices.ac60_test import AC60PackBankMock, build_pack_bank


class TestAC60P(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self._createMock()

    def _createMock(self):
        pack_banks = {
            0: build_pack_bank(0, "AC60P", 2300000000012, 2361, 100, 84, 73, 37471, 1),
            1: build_pack_bank(1, "B80P", 2300000000013, 2359, 100, 94, 65, 38867, 1),
            2: build_pack_bank(2, "", 0, 0, 0, 0, 0, 0, 0),
        }
        self.ble_mock = AC60PackBankMock(pack_banks, initial_selector=1)

        self.ble_mock.add_r_int(102, 100)
        self.ble_mock.add_r_int(104, 8610)
        self.ble_mock.add_r_sstr(110, "AC60P", 6)
        self.ble_mock.add_r_sn(116, 2300000000011)

        self.ble_mock.add_r_int(140, 4)
        self.ble_mock.add_r_int(142, 40)
        self.ble_mock.add_r_int(144, 0)
        self.ble_mock.add_r_int(146, 38)

        self.ble_mock.add_r_int(1114, 10999)
        self.ble_mock.add_r_int(1115, 3)
        self.ble_mock.add_r_int(1117, 10896)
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

    async def test_ac60p(self):
        device = AC60P()
        reader = DeviceReader(
            "00:11:00:11:00:11",
            device,
            asyncio.Future,
            ble_client=self.ble_mock,
        )

        data = await reader.read()

        self.assertIsNotNone(data)
        self.assertEqual(data.get(FieldName.BATTERY_SOC.value), 100)
        self.assertAlmostEqual(
            float(data.get(FieldName.TIME_REMAINING.value)), 8610 / 60, places=4
        )
        self.assertEqual(data.get(FieldName.DEVICE_TYPE.value), "AC60P")
        self.assertEqual(data.get(FieldName.VER_ARM.value), Decimal("2076.07"))
        self.assertEqual(data.get(FieldName.VER_DSP.value), Decimal("2075.04"))
        self.assertEqual(data.get(FieldName.VER_BMS.value), Decimal("1030.07"))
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
        self.assertEqual(data.get(f"pack_1_{FieldName.PACK_TYPE.value}"), "AC60P")
        self.assertEqual(data.get(f"pack_2_{FieldName.PACK_TYPE.value}"), "B80P")
        self.assertEqual(data.get(f"pack_2_{FieldName.VER_BMS.value}"), Decimal("1044.03"))
        self.assertFalse(any(k.startswith("pack_3_") for k in data))
        self.assertEqual(self.ble_mock.selector_writes, [0, 1, 2, 0])
        self.assertEqual(
            bytes(device.build_write_command(FieldName.CTRL_ECO_MIN_POWER_AC.value, 15)),
            bytes(WriteableRegister(2019, 15)),
        )

    async def test_ac60p_soh_out_of_range(self):
        self.ble_mock.add_r_int(6006, 0)
        reader = DeviceReader(
            "00:11:00:11:00:11",
            AC60P(),
            asyncio.Future,
            ble_client=self.ble_mock,
        )

        data = await reader.read()

        self.assertIsNotNone(data)
        self.assertNotIn(FieldName.BATTERY_SOH.value, data)
