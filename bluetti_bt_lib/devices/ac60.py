"""AC60 device (BaseDeviceV2, unencrypted).

Hardware-validated fields (register addresses in parentheses):
  Status: DC/AC_OUTPUT_POWER(140,142), DC/AC_INPUT_POWER(144,146),
          DC_INPUT_VOLTAGE/CURRENT(1213,1214), AC_INPUT_VOLTAGE(1314, scale=1),
          AC_OUTPUT_FREQUENCY/VOLTAGE(1500,1511), BATTERY_SOH(6006).
  Controls: CTRL_AC(2011), CTRL_DC(2012), CTRL_CHARGING_MODE(2020),
            CTRL_POWER_LIFTING(2021).
  Note: Register 6007 (BATTERY_TEMPERATURE) reads 0 on standalone AC60 (not exposed).
"""

from ..base_devices import BaseDeviceV2
from ..enums import ChargingMode
from ..fields import FieldName, UIntField, DecimalField, SwitchField, SelectField


class AC60(BaseDeviceV2):
    def __init__(self):
        super().__init__(
            [
                UIntField(FieldName.DC_OUTPUT_POWER, 140),
                UIntField(FieldName.AC_OUTPUT_POWER, 142),
                UIntField(FieldName.DC_INPUT_POWER, 144),
                UIntField(FieldName.AC_INPUT_POWER, 146),
                DecimalField(FieldName.DC_INPUT_VOLTAGE, 1213, 1),
                DecimalField(FieldName.DC_INPUT_CURRENT, 1214, 1),
                DecimalField(FieldName.AC_INPUT_VOLTAGE, 1314, 1),
                DecimalField(FieldName.AC_OUTPUT_FREQUENCY, 1500, 1),
                DecimalField(FieldName.AC_OUTPUT_VOLTAGE, 1511, 1),
                SwitchField(FieldName.CTRL_AC, 2011),
                SwitchField(FieldName.CTRL_DC, 2012),
                SelectField(FieldName.CTRL_CHARGING_MODE, 2020, ChargingMode),
                SwitchField(FieldName.CTRL_POWER_LIFTING, 2021),
                UIntField(FieldName.BATTERY_SOH, 6006, min=1, max=100),
            ],
        )
