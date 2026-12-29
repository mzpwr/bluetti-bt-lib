import struct
import crcmod.predefined
from enum import Enum

modbus_crc = crcmod.predefined.mkCrcFun("modbus")


class RegisterAction(Enum):
    READ = 3
    WRITE = 6


class DeviceRegister:
    def __init__(
        self, register_action: RegisterAction, data: bytes, slave_address: int = 1
    ):
        self.register_action = register_action
        self.slave_address = slave_address

        self.cmd = bytearray(len(data) + 4)
        self.cmd[0] = slave_address
        self.cmd[1] = register_action.value
        self.cmd[2:-2] = data
        struct.pack_into("<H", self.cmd, -2, modbus_crc(self.cmd[:-2]))

    def response_size(self) -> int:
        """Returns the expected response size in bytes"""
        raise NotImplementedError()

    def __iter__(self):
        """Provide an iter implemention so that bytes(cmd) works"""
        return iter(self.cmd)

    def is_exception_response(self, response: bytes) -> bool:
        """Checks the response code to see if it's a MODBUS exception for this request"""
        if len(response) < 2:
            return False
        return (
            response[0] == self.slave_address
            and response[1] == self.register_action.value + 0x80
        )

    def is_valid_crc(self, response: bytes) -> bool:
        """Validates the Modbus RTU CRC-16 checksum"""
        if len(response) < 3:
            return False

        crc = modbus_crc(response[0:-2])
        crc_bytes = crc.to_bytes(2, byteorder="little")
        return response[-2:] == crc_bytes

    def is_valid_response(self, response: bytes) -> bool:
        """Validates slave address, function code, length, and CRC-16"""
        if len(response) < 5:
            return False

        if response[0] != self.slave_address:
            return False

        if self.is_exception_response(response):
            return len(response) == 5 and self.is_valid_crc(response)

        if response[1] != self.register_action.value:
            return False

        return self.is_valid_crc(response)

    def parse_response(self, response: bytes):
        """Returns the raw body of the response"""
        raise NotImplementedError()
