"""EL10 upper SOC charging limit presets (register 2083, high byte = %)."""

from enum import Enum, unique


@unique
class EL10SocMaxLevel(Enum):
    PCT80 = 0x5000  # 20480 (80%)
    PCT85 = 0x5500  # 21760 (85%)
    PCT90 = 0x5A00  # 23040 (90%)
    PCT95 = 0x5F00  # 24320 (95%)
    PCT100 = 0x6400  # 25600 (100%)
