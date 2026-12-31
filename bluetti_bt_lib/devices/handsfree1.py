"""Handsfree 1 device (BaseDeviceV2, encryption required).

Hardware-validated over encrypted BLE on Handsfree 1 (register addresses in parentheses):
  Status: TIME_REMAINING(104, 0.1 h), DC/AC_OUTPUT_POWER(140,142), DC/AC_INPUT_POWER(144,146),
          POWER_GENERATION(154), DC_INPUT_VOLTAGE/CURRENT(1213,1214),
          AC_INPUT_FREQUENCY/VOLTAGE/CURRENT(1300,1314,1315),
          AC_OUTPUT_FREQUENCY/VOLTAGE(1500,1511).
  Versions: VER_ARM(1114), VER_DSP(1117), VER_BMS(6175) — statically cached (24 h TTL).
            Note: VER_IOT lives at 11014..11015 (e.g. 9046.04) and is not exposed.
  Controls (encrypted write validated): CTRL_AC(2011), CTRL_DC(2012),
            CTRL_ECO_DC/AC(2014,2017), CTRL_ECO_TIME_MODE_DC/AC(2015,2018),
            CTRL_ECO_MIN_POWER_DC(2016, NumberField 5–10 W),
            CTRL_ECO_MIN_POWER_AC(2019, NumberField 10–30 W),
            CTRL_CHARGING_MODE(2020), CTRL_POWER_LIFTING(2021),
            CTRL_DISPLAY_TIMEOUT(2067, DisplayMode),
            CTRL_GRID_STABILIZING(2225, Grid Self-Adaptation Mode).
  BMS: BATTERY_SOH(6006), BATTERY_TEMPERATURE(6007, offset=-40), VER_BMS(6175).

Wave 6f live-hardware validations (encrypted Modbus 0x06 write-ack 44–75 ms + readback):
  - VER_ARM(1114) = 2150.04, VER_DSP(1117) = 2149.04, VER_BMS(6175) = 2149.04
    (matches Bluetti app 1:1; VER_IOT at 11014..11015 = 9046.04 documented only).
  - CTRL_ECO_MIN_POWER_DC(2016, 5–10 W) & CTRL_ECO_MIN_POWER_AC(2019, 10–30 W): writable
    NumberField sliders (5->6->5 and 10->15->10 verified).
  - CTRL_DISPLAY_TIMEOUT(2067, DisplayMode): 4/4 values round-tripped
    (SEC30=2, MIN1=3, MIN5=4, NEVER=5).
  - CTRL_GRID_STABILIZING(2225): 1->0 (1.5 s settle)->1 verified.
  - TIME_REMAINING(104): Bluetti app hides remaining time for Handsfree 1; kept at 0.1 h
    (consistent with 268.8 Wh capacity) for existing HA entity compatibility.
  - Excluded / unavailable: no LED torch (2007), no SOC limits (2022/2023),
    no System Switch Recovery (2226), Bluetooth-only (12000+ returns exc 0x02).
  - Grid Self-Adaptation sub-threshold settings are intentionally not polled.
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


class Handsfree1(BaseDeviceV2):
    def __init__(self):
        super().__init__(
            [
                DecimalField(FieldName.TIME_REMAINING, 104, 1),
                UIntField(FieldName.DC_OUTPUT_POWER, 140),
                UIntField(FieldName.AC_OUTPUT_POWER, 142),
                UIntField(FieldName.DC_INPUT_POWER, 144),
                UIntField(FieldName.AC_INPUT_POWER, 146),
                DecimalField(FieldName.POWER_GENERATION, 154, 1),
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
                NumberField(FieldName.CTRL_ECO_MIN_POWER_AC, 2019, min=10, max=30),
                SelectField(FieldName.CTRL_CHARGING_MODE, 2020, ChargingMode),
                SwitchField(FieldName.CTRL_POWER_LIFTING, 2021),
                SelectField(FieldName.CTRL_DISPLAY_TIMEOUT, 2067, DisplayMode),
                SwitchField(FieldName.CTRL_GRID_STABILIZING, 2225),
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
