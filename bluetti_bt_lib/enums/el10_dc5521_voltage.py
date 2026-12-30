"""EL10 DC5521 port output voltage presets (register 2085)."""

from enum import Enum, unique


@unique
class EL10Dc5521Voltage(Enum):
    V13_5 = 1
    V12_5 = 2
