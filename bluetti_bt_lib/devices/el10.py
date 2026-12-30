"""EL10 device. BaseDeviceV2, encryption required. Single source of reference for EL10.

Attributes (addresses in parentheses):
  Status: TIME_REMAINING(104), DC/AC_OUTPUT_POWER(140,142), DC/AC_INPUT_POWER(144,146),
          POWER_GENERATION(154), DC_INPUT_VOLTAGE/CURRENT(1213,1214), AC_INPUT_FREQUENCY(1300),
          AC_INPUT_VOLTAGE/CURRENT(1314,1315), AC_OUTPUT_FREQUENCY(1500), AC_OUTPUT_VOLTAGE(1511).
  Controls: CTRL_LED_MODE(2007), CTRL_AC(2011), CTRL_DC(2012), CTRL_ECO_DC/AC(2014,2017),
            CTRL_ECO_TIME_MODE_DC/AC(2015,2018), CTRL_ECO_MIN_POWER_DC(2016), CTRL_ECO_MIN_POWER_AC(2019),
            CTRL_CHARGING_MODE(2020), CTRL_POWER_LIFTING(2021),
            CTRL_DISPLAY_TIMEOUT(2067), BATTERY_SOC_RANGE_END(2083).
  BMS: VER_BMS(6175).

Register block ranges: 100–179 (status), 1100–1159 (device/SN), 1200–1339 (DC/AC input),
1400–1439 & 1500–1539 (AC out), 2000–2094 & 2200–2289 (controls), 6000–6039, 6100–6199 &
6300–6499 (BMS/cells), 11000–11019 (extended).

Upper SOC charging limit (BATTERY_SOC_RANGE_END at 2083): EL10SocMaxLevel encodes the limit
in the high byte (limit << 8, low byte 0) with 5 app presets: PCT80=0x5000 (20480),
PCT85=0x5500 (21760), PCT90=0x5A00 (23040), PCT95=0x5F00 (24320), PCT100=0x6400 (25600).
Read/write confirmed via 5-state Bluetti app diff + encrypted Modbus 0x06 write-ack.
Registers 2022/2023 read 0 across all 5 states and are unused on EL10 (no min SOC limit).

LED torch (CTRL_LED_MODE at 2007): EL10LedMode OFF=0, COLD=1, WARM=2, SOS=3. Read/write;
write confirmed. Other LED-related addresses from readall diff: 103 (block 101) = on/off only
(1=off, 2=on), read-only; 161 = correlates, not exposed.

Per manual: ECO time 1h–4h (EcoMode); ECO min power DC 5–10W, AC 15–30W.
"""

from decimal import Decimal

from ..base_devices import BaseDeviceV2
from ..enums import (
    ChargingMode,
    DisplayMode,
    EcoMode,
    EL10LedMode,
    EL10SocMaxLevel,
)
from ..fields import (
    FieldName,
    UIntField,
    DecimalField,
    SwitchField,
    SelectField,
    VersionField,
)


class EL10(BaseDeviceV2):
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
                DecimalField(FieldName.AC_OUTPUT_FREQUENCY, 1500, 1),
                DecimalField(FieldName.AC_OUTPUT_VOLTAGE, 1511, 1),
                SelectField(
                    FieldName.CTRL_LED_MODE, 2007, EL10LedMode
                ),  # LED torch: off=0, cold=1, warm=2, sos=3
                SwitchField(FieldName.CTRL_AC, 2011),
                SwitchField(FieldName.CTRL_DC, 2012),
                SwitchField(FieldName.CTRL_ECO_DC, 2014),
                SelectField(FieldName.CTRL_ECO_TIME_MODE_DC, 2015, EcoMode),  # 1h–4h
                UIntField(
                    FieldName.CTRL_ECO_MIN_POWER_DC,
                    2016,
                    min=5,
                    max=10,
                    writeable=True,
                ),  # 5W–10W
                SwitchField(FieldName.CTRL_ECO_AC, 2017),
                SelectField(FieldName.CTRL_ECO_TIME_MODE_AC, 2018, EcoMode),  # 1h–4h
                UIntField(
                    FieldName.CTRL_ECO_MIN_POWER_AC,
                    2019,
                    min=15,
                    max=30,
                    writeable=True,
                ),  # 15W–30W
                SelectField(FieldName.CTRL_CHARGING_MODE, 2020, ChargingMode),
                SwitchField(FieldName.CTRL_POWER_LIFTING, 2021),
                SelectField(FieldName.CTRL_DISPLAY_TIMEOUT, 2067, DisplayMode),
                SelectField(FieldName.BATTERY_SOC_RANGE_END, 2083, EL10SocMaxLevel),
                VersionField(FieldName.VER_BMS, 6175),
            ],
        )
