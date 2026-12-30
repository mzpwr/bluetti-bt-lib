from typing import List

from . import BluettiDevice
from ..fields import DeviceField
from ..fields import FieldName, SwapStringField, UIntField, SerialNumberField
from ..registers import ReadableRegisters, WriteableRegister


class BaseDeviceV2(BluettiDevice):
    # Live-verified on AC60 + B80P: register 7000 settles in <= 0.15 s
    pack_settle_seconds: float = 0.25
    def __init__(
        self,
        additional_fields: List[DeviceField] = [],
        pack_fields: List[DeviceField] = [],
        max_packs: int = 0,
    ):
        super().__init__(
            [
                SwapStringField(FieldName.DEVICE_TYPE, 110, 6),
                SerialNumberField(FieldName.DEVICE_SN, 116),
                UIntField(FieldName.BATTERY_SOC, 102, min=0, max=100),
            ]
            + additional_fields,
            pack_fields,
            max_packs,
        )

    def get_full_registers_range(self) -> List[ReadableRegisters]:
        return [
            ReadableRegisters(i, 10, self.slave_address) for i in range(0, 20000, 10)
        ]

    def get_device_type_registers(self) -> List[ReadableRegisters]:
        return [
            ReadableRegisters(110, 6, self.slave_address),
        ]

    def get_device_sn_registers(self) -> List[ReadableRegisters]:
        return [
            ReadableRegisters(116, 4, self.slave_address),
        ]

    def get_iot_version(self) -> int:
        return 2

    def get_pack_selector(self, pack: int) -> WriteableRegister:
        # IoT V2 pack selector at 7000 is 0-indexed (pack 1 -> 0, pack 2 -> 1, ...)
        return WriteableRegister(7000, pack - 1, self.slave_address)

    def is_pack_present(self, pack_data: dict, pack_num: int) -> bool:
        prefix = f"pack_{pack_num}_"
        if f"{prefix}{FieldName.PACK_VOLTAGE.value}" in pack_data:
            return True
        return bool(pack_data.get(f"{prefix}{FieldName.PACK_TYPE.value}"))
