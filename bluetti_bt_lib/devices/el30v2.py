"""EL30V2 device. BaseDeviceV2, encryption required. Single source of reference for EL30V2.

Hardware-verified register ranges (EL30V22633138476062, 1310 registers):
  100–199 (status/energy), 1100–1179 (device/SN), 1200–1339 (DC/AC input),
  1400–1459 & 1500–1539 (AC out), 2000–2099 & 2200–2309 (controls), 3000–3019,
  6000–6059, 6100–6199 & 6300–6499 (BMS/cells), 11000–11199 (extended),
  12000–12099 (Wi-Fi config).

Key live-hardware validations:
  - TIME_REMAINING (104): minutes -> hours via 1 / Decimal(60) (replaces imprecise 167/10000).
  - AC_OUTPUT_VOLTAGE (1431 vs 1511): with AC output off and grid transitioning 234.0 V -> 0 V,
    reg 1511 mirrored grid input (232.3 V -> 1.1 V) while reg 1431 correctly read 0.0 V.
  - Controls 2022 (BATTERY_SOC_RANGE_START), 2023 (BATTERY_SOC_RANGE_END), and 2067
    (CTRL_DISPLAY_TIMEOUT): encrypted Modbus 0x06 write-ack (~30 ms) and readback verified.
  - Excluded pending verification: 2005 (WorkingMode invalid on EL30V2 per community),
    2008 & 2207 (both read 1 with Charge from Grid off — re-test when AC grid is available),
    2013 (power-off button not tested), 6007 (reads 0; BMS temps live at 6120/6121/6320).
  - Kept read-only for now: 2016 (no ECO Min Power DC in Bluetti app), 2019 (range pending).
"""

from decimal import Decimal

from ..base_devices import BaseDeviceV2
from ..enums import ChargingMode, DisplayMode, EcoMode
from ..fields import (
    DecimalField,
    FieldName,
    NumberField,
    SelectField,
    SwapStringField,
    SwitchField,
    UIntField,
    VersionField,
)


class EL30V2(BaseDeviceV2):
    def __init__(self):
        super().__init__(
            [
                DecimalField(FieldName.TIME_REMAINING, 104, 0, 1 / Decimal(60)),
                UIntField(FieldName.DC_OUTPUT_POWER, 140),
                UIntField(FieldName.AC_OUTPUT_POWER, 142),
                UIntField(FieldName.DC_INPUT_POWER, 144),
                UIntField(FieldName.AC_INPUT_POWER, 146),
                DecimalField(FieldName.POWER_GENERATION, 154, 1),
                DecimalField(FieldName.DC_INPUT_VOLTAGE, 1213, 1),
                DecimalField(FieldName.DC_INPUT_CURRENT, 1214, 1),
                DecimalField(FieldName.AC_INPUT_FREQUENCY, 1300, 1),
                DecimalField(FieldName.AC_INPUT_VOLTAGE, 1314, 1),
                DecimalField(FieldName.AC_INPUT_CURRENT, 1315, 1),
                DecimalField(FieldName.AC_OUTPUT_VOLTAGE, 1431, 1),
                DecimalField(FieldName.AC_OUTPUT_FREQUENCY, 1500, 1),
                SwitchField(FieldName.CTRL_AC, 2011),
                SwitchField(FieldName.CTRL_DC, 2012),
                SwitchField(FieldName.CTRL_ECO_DC, 2014),
                SelectField(FieldName.CTRL_ECO_TIME_MODE_DC, 2015, EcoMode),
                UIntField(FieldName.CTRL_ECO_MIN_POWER_DC, 2016),
                SwitchField(FieldName.CTRL_ECO_AC, 2017),
                SelectField(FieldName.CTRL_ECO_TIME_MODE_AC, 2018, EcoMode),
                UIntField(FieldName.CTRL_ECO_MIN_POWER_AC, 2019),
                SelectField(FieldName.CTRL_CHARGING_MODE, 2020, ChargingMode),
                SwitchField(FieldName.CTRL_POWER_LIFTING, 2021),
                NumberField(FieldName.BATTERY_SOC_RANGE_START, 2022, min=0, max=100),
                NumberField(FieldName.BATTERY_SOC_RANGE_END, 2023, min=0, max=100),
                SelectField(FieldName.CTRL_DISPLAY_TIMEOUT, 2067, DisplayMode),
                UIntField(FieldName.BATTERY_SOH, 6006, min=1, max=100),
                VersionField(FieldName.VER_BMS, 6175),
                SwapStringField(FieldName.WIFI_NAME, 12002, 16),
            ],
        )
