"""EL10 DC input source selection (register 2269)."""

from enum import Enum, unique


@unique
class EL10DcInputSource(Enum):
    OTHER = 1
    PV = 2
