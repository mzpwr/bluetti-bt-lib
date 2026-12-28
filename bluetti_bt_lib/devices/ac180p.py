from decimal import Decimal

from ..base_devices import BaseDeviceV2
from ..enums import ChargingMode, EcoMode
from ..fields import (
    FieldName,
    UIntField,
    SwitchField,
    SelectField,
    DecimalField,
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
                # TODO SoC limits: both registers read 0 on a unit without limits
                # set in the app (IoT protocol 2004). Enable them once a read
                # after setting limits in the app confirms the mapping.
                # UIntField(FieldName.BATTERY_SOC_RANGE_START, 2022, min=0, max=100),
                # UIntField(FieldName.BATTERY_SOC_RANGE_END, 2023, min=0, max=100),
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
