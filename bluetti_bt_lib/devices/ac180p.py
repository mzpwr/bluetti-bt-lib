"""AC180P device. BaseDeviceV2, plain BLE (no encryption). Single source of reference for AC180P.

Hardware-verified register map (AC180P2349001455280, IoT protocol 2004, 674 readable registers):
  0–19, 100–166 (status/power/energy), 700–705, 720–768, 1100–1153 (device/SN/versions),
  1200–1239 (DC/PV in), 1300–1330 (AC in), 1400–1447 (AC bypass out), 1500–1529 (AC inverter out),
  2000–2067 (primary controls; 2068+ unmapped), 2200–2241 (extended controls),
  3000–3026, 6000–6030, 6100–6203 (BMS), 6300–6351, 7000–7004.

Key live-hardware validations:
  - Firmware versions match the Bluetti app 1:1: VER_ARM (1114) = 2089.04,
    VER_DSP (1117) = 2088.03, VER_BMS (6175) = 1039.01.
  - CTRL_ECO_MIN_POWER_DC (2016, app range 5–10 W) & CTRL_ECO_MIN_POWER_AC (2019, app range
    15–30 W): writable NumberField sliders, Modbus 0x06 write-ack & readback verified (30–75 ms).
  - CTRL_DISPLAY_TIMEOUT (2067, DisplayMode): 4/4 states verified via app diffs
    (SEC30=2, MIN1=3, MIN5=4, NEVER=5) + Modbus 0x06 write-ack (30–75 ms). Note: reg 2068 is
    unmapped, so 2067 must remain in its own polling block not extending past 2067.
  - CTRL_GRID_STABILIZING (2225, Grid Enhancement Mode): 1:1 app diff + write-ack (60–104 ms).
  - CTRL_SYSTEM_SWITCH_RECOVERY (2226): 1:1 app diff + full 1->0->1 write-ack & 2.5 s settle
    verification (45–75 ms). The Bluetti app prompts for PIN (default 888888) when re-enabling,
    but this is purely a UI safeguard — Modbus 0x06 requires no PIN.
  - AC output split across bypass (1430–1432) and inverter (1510–1512) paths; reg 1511 kept
    unchanged pending further load characterization.
  - Excluded: 2005 (no UPS mode in app), 2022/2023 (no SOC limits in app),
    12002 (Bluetooth-only; 11000+/12000+ return Modbus exc 0x02), 2013 (power-off untested).
"""

from decimal import Decimal

from ..base_devices import BaseDeviceV2
from ..enums import ChargingMode, DisplayMode, EcoMode
from ..fields import (
    DecimalField,
    FieldName,
    NumberField,
    SelectField,
    SwitchField,
    UIntField,
    VersionField,
)


class AC180P(BaseDeviceV2):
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
                SwitchField(FieldName.CTRL_AC, 2011),
                SwitchField(FieldName.CTRL_DC, 2012),
                SwitchField(FieldName.CTRL_ECO_DC, 2014),
                SelectField(FieldName.CTRL_ECO_TIME_MODE_DC, 2015, EcoMode),
                NumberField(FieldName.CTRL_ECO_MIN_POWER_DC, 2016, min=5, max=10),
                SwitchField(FieldName.CTRL_ECO_AC, 2017),
                SelectField(FieldName.CTRL_ECO_TIME_MODE_AC, 2018, EcoMode),
                NumberField(FieldName.CTRL_ECO_MIN_POWER_AC, 2019, min=15, max=30),
                SelectField(FieldName.CTRL_CHARGING_MODE, 2020, ChargingMode),
                SwitchField(FieldName.CTRL_POWER_LIFTING, 2021),
                SelectField(FieldName.CTRL_DISPLAY_TIMEOUT, 2067, DisplayMode),
                SwitchField(FieldName.CTRL_GRID_STABILIZING, 2225),
                SwitchField(FieldName.CTRL_SYSTEM_SWITCH_RECOVERY, 2226),
                UIntField(FieldName.BATTERY_SOH, 6006, min=1, max=100),
                # Raw value is offset by 40, a raw 0 means no sensor
                DecimalField(
                    FieldName.BATTERY_TEMPERATURE,
                    6007,
                    0,
                    offset=-40,
                    min=Decimal(-39),
                    max=Decimal(100),
                ),
                VersionField(FieldName.VER_BMS, 6175),
            ],
        )
