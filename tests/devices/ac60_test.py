import asyncio
from decimal import Decimal
import unittest

from bluetti_bt_lib.utils.bleak_client_mock import ClientMockNoEncryption
from bluetti_bt_lib.devices import AC60
from bluetti_bt_lib.enums import ChargingMode, EcoMode
from bluetti_bt_lib import DeviceReader, FieldName


class TestAC60(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self._createMock()

    def _createMock(self):
        # Validated registers from a real AC60
        self.ble_mock = ClientMockNoEncryption()

        self.ble_mock.add_r_int(102, 100)
        self.ble_mock.add_r_int(104, 8610)
        self.ble_mock.add_r_sstr(110, "AC60", 6)
        self.ble_mock.add_r_sn(116, 2329000819450)

        self.ble_mock.add_r_int(140, 4)
        self.ble_mock.add_r_int(142, 40)
        self.ble_mock.add_r_int(144, 0)
        self.ble_mock.add_r_int(146, 38)

        self.ble_mock.add_r_int(1213, 0)
        self.ble_mock.add_r_int(1214, 0)
        self.ble_mock.add_r_int(1300, 499)
        self.ble_mock.add_r_int(1314, 2317)
        self.ble_mock.add_r_int(1315, 8)
        self.ble_mock.add_r_int(1500, 499)
        self.ble_mock.add_r_int(1511, 2298)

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

        self.ble_mock.add_r_int(6006, 89)
        self.ble_mock.add_r_int(6175, 37471)
        self.ble_mock.add_r_int(6176, 1)

    async def test_ac60(self):
        device = AC60()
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
        self.assertEqual(data.get(FieldName.DEVICE_TYPE.value), "AC60")
        self.assertEqual(data.get(FieldName.DC_INPUT_VOLTAGE.value), Decimal("0.0"))
        self.assertEqual(data.get(FieldName.DC_INPUT_CURRENT.value), Decimal("0.0"))
        self.assertEqual(data.get(FieldName.AC_INPUT_FREQUENCY.value), Decimal("49.9"))
        self.assertEqual(data.get(FieldName.AC_INPUT_VOLTAGE.value), Decimal("231.7"))
        self.assertEqual(data.get(FieldName.AC_INPUT_CURRENT.value), Decimal("0.8"))
        self.assertEqual(data.get(FieldName.AC_OUTPUT_FREQUENCY.value), Decimal("49.9"))
        self.assertEqual(data.get(FieldName.AC_OUTPUT_VOLTAGE.value), Decimal("229.8"))
        self.assertEqual(data.get(FieldName.CTRL_ECO_DC.value), False)
        self.assertEqual(data.get(FieldName.CTRL_ECO_TIME_MODE_DC.value), EcoMode.HOURS4)
        self.assertEqual(data.get(FieldName.CTRL_ECO_MIN_POWER_DC.value), 5)
        self.assertEqual(data.get(FieldName.CTRL_ECO_AC.value), False)
        self.assertEqual(data.get(FieldName.CTRL_ECO_TIME_MODE_AC.value), EcoMode.HOURS4)
        self.assertEqual(data.get(FieldName.CTRL_ECO_MIN_POWER_AC.value), 10)
        self.assertEqual(
            data.get(FieldName.CTRL_CHARGING_MODE.value), ChargingMode.SILENT
        )
        self.assertEqual(data.get(FieldName.BATTERY_SOH.value), 89)
        self.assertEqual(data.get(FieldName.VER_BMS.value), Decimal("1030.07"))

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
