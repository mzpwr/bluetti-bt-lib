"""AC60 device (BaseDeviceV2, unencrypted). Single source of reference for AC60.

Hardware-validated fields (register addresses in parentheses):
  Status: TIME_REMAINING(104, minutes->hours), DC/AC_OUTPUT_POWER(140,142),
          DC/AC_INPUT_POWER(144,146), DC_INPUT_VOLTAGE/CURRENT(1213,1214),
          AC_INPUT_FREQUENCY/VOLTAGE/CURRENT(1300,1314,1315),
          AC_OUTPUT_FREQUENCY/VOLTAGE(1500,1511), BATTERY_SOH(6006, combined average).
  Versions: VER_ARM(1114), VER_DSP(1117), VER_BMS(6175, pack 1 internal).
  Controls: CTRL_LED_MODE(2007, AC60LedMode: OFF=0, MEDIUM=1, HIGH=2, SOS=3),
            CTRL_AC(2011), CTRL_DC(2012), CTRL_ECO_DC/AC(2014,2017),
            CTRL_ECO_TIME_MODE_DC/AC(2015,2018),
            CTRL_ECO_MIN_POWER_DC(2016, NumberField 5–10 W),
            CTRL_ECO_MIN_POWER_AC(2019, NumberField 10–30 W),
            CTRL_CHARGING_MODE(2020), CTRL_POWER_LIFTING(2021),
            CTRL_DISPLAY_TIMEOUT(2067, DisplayMode),
            CTRL_GRID_STABILIZING(2225, Grid Self-Adaptation Mode).
  Expansion packs (IoT V2 selector at 7000, 0-indexed, slots 0..2; writing 3 returns exc 0x02):
    Slot 0 (pack_1): internal AC60 pack; Slot 1 (pack_2): ext. B80P #1; Slot 2 (pack_3): ext. #2.
    Pack fields: PACK_TYPE(6101), PACK_SN(6107), PACK_VOLTAGE(6111, 0.01 V),
                 PACK_BATTERY_SOC(6113), BATTERY_SOH(6114),
                 BATTERY_TEMPERATURE(6120, offset -40 C), VER_BMS(6175).
    Empty slots report empty PACK_TYPE, 0 V, 0% SOC, and BMS 0.00 and are skipped by DeviceReader.
    Settle time after writing 7000 is <= 0.15 s (BaseDeviceV2 uses 0.25 s).

Wave 6e live-hardware validations (Modbus 0x06 write-ack ~104–105 ms + readback):
  - VER_ARM(1114) = 2076.07, VER_DSP(1117) = 2075.04,
    Pack 1 VER_BMS(6175) = 1030.07, Pack 2 (B80P) VER_BMS(6175) = 1044.03.
  - CTRL_LED_MODE(2007): 4/4 states verified (OFF=0, MEDIUM=1, HIGH=2, SOS=3).
  - CTRL_ECO_MIN_POWER_DC(2016, 5–10 W) & CTRL_ECO_MIN_POWER_AC(2019, 10–30 W): writable sliders.
  - CTRL_DISPLAY_TIMEOUT(2067, DisplayMode): 4/4 values round-tripped (SEC30=2, MIN1=3, MIN5=4, NEVER=5).
  - CTRL_GRID_STABILIZING(2225): 1:1 app diff + write-ack verified.
  - Excluded: 6007 (main BATTERY_TEMPERATURE reads 0; per-pack temps live at 6120/6121),
    B80P physical DC button state (not exposed in AC60's readable Modbus register map).
"""

from decimal import Decimal

from ..base_devices import BaseDeviceV2
from ..enums import AC60LedMode, ChargingMode, DisplayMode, EcoMode
from ..fields import (
    DecimalField,
    FieldName,
    NumberField,
    SelectField,
    SerialNumberField,
    SwapStringField,
    SwitchField,
    UIntField,
    VersionField,
)


class AC60(BaseDeviceV2):
    def __init__(self):
        super().__init__(
            [
                DecimalField(FieldName.TIME_REMAINING, 104, 0, 1 / Decimal(60)),
                UIntField(FieldName.DC_OUTPUT_POWER, 140),
                UIntField(FieldName.AC_OUTPUT_POWER, 142),
                UIntField(FieldName.DC_INPUT_POWER, 144),
                UIntField(FieldName.AC_INPUT_POWER, 146),
                VersionField(FieldName.VER_ARM, 1114),
                VersionField(FieldName.VER_DSP, 1117),
                DecimalField(FieldName.DC_INPUT_VOLTAGE, 1213, 1),
                DecimalField(FieldName.DC_INPUT_CURRENT, 1214, 1),
                DecimalField(FieldName.AC_INPUT_FREQUENCY, 1300, 1),
                DecimalField(FieldName.AC_INPUT_VOLTAGE, 1314, 1),
                DecimalField(FieldName.AC_INPUT_CURRENT, 1315, 1),
                DecimalField(FieldName.AC_OUTPUT_FREQUENCY, 1500, 1),
                DecimalField(FieldName.AC_OUTPUT_VOLTAGE, 1511, 1),
                SelectField(FieldName.CTRL_LED_MODE, 2007, AC60LedMode),
                SwitchField(FieldName.CTRL_AC, 2011),
                SwitchField(FieldName.CTRL_DC, 2012),
                SwitchField(FieldName.CTRL_ECO_DC, 2014),
                SelectField(FieldName.CTRL_ECO_TIME_MODE_DC, 2015, EcoMode),
                NumberField(FieldName.CTRL_ECO_MIN_POWER_DC, 2016, min=5, max=10),
                SwitchField(FieldName.CTRL_ECO_AC, 2017),
                SelectField(FieldName.CTRL_ECO_TIME_MODE_AC, 2018, EcoMode),
                NumberField(FieldName.CTRL_ECO_MIN_POWER_AC, 2019, min=10, max=30),
                SelectField(FieldName.CTRL_CHARGING_MODE, 2020, ChargingMode),
                SwitchField(FieldName.CTRL_POWER_LIFTING, 2021),
                SelectField(FieldName.CTRL_DISPLAY_TIMEOUT, 2067, DisplayMode),
                SwitchField(FieldName.CTRL_GRID_STABILIZING, 2225),
                UIntField(FieldName.BATTERY_SOH, 6006, min=1, max=100),
                VersionField(FieldName.VER_BMS, 6175),
            ],
            [
                SwapStringField(FieldName.PACK_TYPE, 6101, 6),
                SerialNumberField(FieldName.PACK_SN, 6107),
                DecimalField(FieldName.PACK_VOLTAGE, 6111, 2, min=Decimal("1")),
                UIntField(FieldName.PACK_BATTERY_SOC, 6113, min=0, max=100),
                UIntField(FieldName.BATTERY_SOH, 6114, min=1, max=100),
                DecimalField(
                    FieldName.BATTERY_TEMPERATURE,
                    6120,
                    0,
                    offset=-40,
                    min=Decimal(-39),
                    max=Decimal(100),
                ),
                VersionField(FieldName.VER_BMS, 6175),
            ],
            max_packs=3,
        )
