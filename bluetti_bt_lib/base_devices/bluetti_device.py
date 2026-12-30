from typing import Any, List

from ..registers import ReadableRegisters, WriteableRegister
from ..fields import (
    DeviceField,
    FieldName,
    BoolField,
    BoolFieldNonZero,
    SwitchField,
    OneWaySwitchField,
    SelectField,
    NumberField,
)


class BluettiDevice:
    # Modbus slave address; override in subclasses (e.g., AP300 uses 0)
    slave_address = 1
    # Coalescing limits for ReadableRegisters polling blocks
    MAX_REGISTER_GAP = 8
    MAX_REGISTER_QUANTITY = 40
    # Delay after writing pack selector before reading pack telemetry
    pack_settle_seconds: float = 3.0
    # Fields whose values are immutable or rarely change (cached per DeviceReader session)
    STATIC_FIELD_NAMES: frozenset[str] = frozenset(
        {
            FieldName.DEVICE_TYPE.value,
            FieldName.DEVICE_SN.value,
            FieldName.VER_ARM.value,
            FieldName.VER_DSP.value,
            FieldName.VER_BMS.value,
            FieldName.WIFI_NAME.value,
        }
    )

    def __init__(
        self,
        fields: List[DeviceField],
        pack_fields: List[DeviceField] | None = None,
        max_packs: int = 0,
    ):
        self.fields = list(fields)
        self.pack_fields = list(pack_fields) if pack_fields is not None else []
        self.max_packs = max_packs

        self.fields.sort(key=lambda f: f.address)
        self.pack_fields.sort(key=lambda f: f.address)

        self.static_fields: List[DeviceField] = [
            f for f in self.fields if f.name in self.STATIC_FIELD_NAMES
        ]
        self.dynamic_fields: List[DeviceField] = [
            f for f in self.fields if f.name not in self.STATIC_FIELD_NAMES
        ]

        self.polling_registers: List[ReadableRegisters] = self._coalesce_fields(
            self.fields
        )
        self.static_polling_registers: List[ReadableRegisters] = (
            self._coalesce_fields(self.static_fields)
        )
        self.dynamic_polling_registers: List[ReadableRegisters] = (
            self._coalesce_fields(self.dynamic_fields)
        )
        self.pack_polling_registers: List[ReadableRegisters] = []

        # Check if we even have battery pack fields defined
        if len(self.pack_fields) == 0 or max_packs == 0:
            return

        # Optimize amount of registers to separately request
        self.pack_polling_registers = self._coalesce_fields(self.pack_fields)

    def _coalesce_fields(
        self, fields: List[DeviceField]
    ) -> List[ReadableRegisters]:
        """Merge contiguous or nearby fields into range reads respecting Modbus limits."""
        if not fields:
            return []

        ordered = sorted(fields, key=lambda f: f.address)
        groups: List[ReadableRegisters] = []
        start = ordered[0].address
        end = start + ordered[0].size

        for field in ordered[1:]:
            f_start = field.address
            f_end = field.address + field.size
            candidate_end = max(end, f_end)
            if (
                f_start - end <= self.MAX_REGISTER_GAP
                and candidate_end - start <= self.MAX_REGISTER_QUANTITY
            ):
                end = candidate_end
            else:
                groups.append(
                    ReadableRegisters(start, end - start, self.slave_address)
                )
                start, end = f_start, f_end

        groups.append(ReadableRegisters(start, end - start, self.slave_address))
        return groups

    def get_individual_registers_for_range(
        self,
        starting_address: int,
        quantity: int,
        pack: bool = False,
    ) -> List[ReadableRegisters]:
        """Return single-field ReadableRegisters covering fields within a range."""
        source = self.pack_fields if pack else self.fields
        r = range(starting_address, starting_address + quantity)
        seen: set[tuple[int, int]] = set()
        result: List[ReadableRegisters] = []
        for f in source:
            if f.address in r and f.address + f.size - 1 in r:
                key = (f.address, f.size)
                if key not in seen:
                    seen.add(key)
                    result.append(
                        ReadableRegisters(f.address, f.size, self.slave_address)
                    )
        return result

    def get_polling_registers(self) -> List[ReadableRegisters]:
        """Returns all registers required to poll device fields"""
        return self.polling_registers

    def get_dynamic_polling_registers(self) -> List[ReadableRegisters]:
        """Returns registers required to poll non-static device fields"""
        return self.dynamic_polling_registers

    def get_static_polling_registers(self) -> List[ReadableRegisters]:
        """Returns registers required to poll static/metadata device fields"""
        return self.static_polling_registers

    def get_pack_polling_registers(self) -> List[ReadableRegisters]:
        """Returns all registers required to poll device battery pack fields"""
        return self.pack_polling_registers

    def get_full_registers_range(self) -> List[ReadableRegisters]:
        """Returns all registers which are tested with the readall command"""
        raise NotImplementedError

    def get_device_type_registers(self) -> List[ReadableRegisters]:
        """Returns the register storing the type of the device"""
        raise NotImplementedError

    def get_device_sn_registers(self) -> List[ReadableRegisters]:
        """Returns the register storing the serial number of the device"""
        raise NotImplementedError

    def get_iot_version(self) -> int:
        """Get the IoT protocol version of the device"""
        raise NotImplementedError

    def get_pack_selector(self, pack: int) -> WriteableRegister:
        """Returns the register to request a specific battery pack"""
        raise NotImplementedError

    def is_pack_present(self, pack_data: dict, pack_num: int) -> bool:
        """Return whether parsed data for a pack slot represents an installed pack."""
        return True

    def parse(
        self, starting_address: int, data: bytes, pack_num: int | None = None
    ) -> dict:
        """Parse data"""

        # Offsets and size are counted in 2 byte chunks, so for the range we
        # need to divide the byte size by 2
        data_size = int(len(data) / 2)

        source_fields = self.pack_fields if pack_num is not None else self.fields

        # Filter out fields not in range
        r = range(starting_address, starting_address + data_size)
        fields = [
            f
            for f in source_fields
            if f.address in r and f.address + f.size - 1 in r
        ]

        # Parse fields
        parsed = {}
        for f in fields:
            data_start = 2 * (f.address - starting_address)
            field_data = data[data_start : data_start + 2 * f.size]
            value = f.parse(field_data)
            if not f.in_range(value):
                continue
            if pack_num is not None:
                parsed[f"pack_{str(pack_num)}_{f.name}"] = value
            else:
                parsed[f.name] = value

        return parsed

    def build_write_command(self, name: str, value: Any) -> WriteableRegister | None:
        """Build a command to write values to the device"""

        matches = [f for f in self.fields if f.name == name]
        fields = [f for f in matches if f.is_writeable()]

        if len(fields) == 0:
            return None

        field = next(iter(fields))

        # Convert value to an integer if its not already
        if isinstance(field, SelectField):
            if isinstance(value, field.e):
                value = value.value
            elif not isinstance(value, int):
                value = field.e[value].value
        elif isinstance(field, SwitchField):
            value = 1 if value else 0
        elif isinstance(field, OneWaySwitchField):
            value = field.write_value
        elif isinstance(field, NumberField):
            value = int(value)
        else:
            value = int(value)

        return WriteableRegister(field.address, value, self.slave_address)

    def get_bool_fields(self):
        """Returns all bool fields for this device"""
        return [
            f
            for f in self.fields
            if (isinstance(f, BoolField) or isinstance(f, BoolFieldNonZero))
            and not isinstance(f, SwitchField)
        ]

    def get_switch_fields(self):
        """Returns all switch fields for this device"""
        return [f for f in self.fields if isinstance(f, SwitchField)]

    def get_one_way_switch_fields(self):
        """Returns all momentary one-way switch (button) fields for this device"""
        return [f for f in self.fields if isinstance(f, OneWaySwitchField)]

    def get_select_fields(self):
        """Returns all select fields for this device"""
        return [f for f in self.fields if isinstance(f, SelectField)]

    def get_number_fields(self):
        """Returns all number (slider) fields for this device"""
        return [f for f in self.fields if isinstance(f, NumberField)]

    def get_sensor_fields(self):
        """Returns all sensor fields for this device"""
        return [
            f
            for f in self.fields
            if not isinstance(f, BoolField)
            and not isinstance(f, BoolFieldNonZero)
            and not isinstance(f, SwitchField)
            and not isinstance(f, OneWaySwitchField)
            and not isinstance(f, SelectField)
            and not isinstance(f, NumberField)
        ]
