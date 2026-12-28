"""Handsfree 1 device (BaseDeviceV2, encryption required).

Hardware-validated over encrypted BLE on Handsfree 12437000105117
(register addresses in parentheses):
  Status: TIME_REMAINING(104), DC/AC_OUTPUT_POWER(140,142), DC/AC_INPUT_POWER(144,146),
          POWER_GENERATION(154), DC_INPUT_VOLTAGE/CURRENT(1213,1214),
          AC_INPUT_FREQUENCY/VOLTAGE/CURRENT(1300,1314,1315),
          AC_OUTPUT_FREQUENCY/VOLTAGE(1500,1511).
  Controls (encrypted write validated): CTRL_AC(2011), CTRL_DC(2012),
            CTRL_ECO_DC/AC(2014,2017), CTRL_ECO_TIME_MODE_DC/AC(2015,2018),
            CTRL_CHARGING_MODE(2020), CTRL_POWER_LIFTING(2021).
  Read-only config sensors: CTRL_ECO_MIN_POWER_DC(2016), CTRL_ECO_MIN_POWER_AC(2019).
  BMS: BATTERY_SOH(6006), BATTERY_TEMPERATURE(6007, offset=-40), VER_BMS(6175).
"""

from decimal import Decimal

from ..base_devices import BaseDeviceV2
from ..enums import ChargingMode, EcoMode
from ..fields import (
    FieldName,
    UIntField,
    DecimalField,
    SwitchField,
    SelectField,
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
                UIntField(FieldName.CTRL_ECO_MIN_POWER_DC, 2016),
                SwitchField(FieldName.CTRL_ECO_AC, 2017),
                SelectField(FieldName.CTRL_ECO_TIME_MODE_AC, 2018, EcoMode),
                UIntField(FieldName.CTRL_ECO_MIN_POWER_AC, 2019),
                SelectField(FieldName.CTRL_CHARGING_MODE, 2020, ChargingMode),
                SwitchField(FieldName.CTRL_POWER_LIFTING, 2021),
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
