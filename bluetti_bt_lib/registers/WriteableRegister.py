import struct

from . import DeviceRegister, RegisterAction


class WriteableRegister(DeviceRegister):
    def __init__(self, address: int, value: int, slave_address: int = 1):
        super().__init__(
            RegisterAction.WRITE,
            struct.pack("!HH", address, value),
            slave_address,
        )
        self.address = address
        self.value = value

    def response_size(self):
        return 8

    def is_valid_response(self, response: bytes) -> bool:
        if not super().is_valid_response(response):
            return False
        if self.is_exception_response(response):
            return True
        return (
            len(response) == 8
            and response[2:4] == self.cmd[2:4]
            and response[4:6] == self.cmd[4:6]
        )

    def parse_response(self, response: bytes):
        return bytes(response[4:6])

    def __repr__(self):
        return f"WriteableRegister(address={self.address}, value={self.value:#04x})"
