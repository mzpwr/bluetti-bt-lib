from enum import Enum, unique


@unique
class AC60LedMode(Enum):
    OFF = 0
    MEDIUM = 1
    HIGH = 2
    SOS = 3
