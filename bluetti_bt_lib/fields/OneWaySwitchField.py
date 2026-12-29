from typing import Any

from .DeviceField import DeviceField
from .FieldName import FieldName


class OneWaySwitchField(DeviceField):
    """Momentary write-only action field (e.g., power-off button)."""

    def __init__(self, name: FieldName, address: int, write_value: int = 1):
        super().__init__(name, address, 1)
        self.write_value = write_value

    def parse(self, data: bytes) -> bool:
        return int.from_bytes(data, "big") != 0

    def is_writeable(self) -> bool:
        return True

    def allowed_write_type(self, value: Any) -> bool:
        return isinstance(value, bool)
