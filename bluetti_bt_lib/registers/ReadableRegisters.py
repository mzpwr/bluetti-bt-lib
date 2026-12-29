import struct

from . import DeviceRegister, RegisterAction


class ReadableRegisters(DeviceRegister):
    def __init__(
        self, starting_address: int, quantity: int, slave_address: int = 1
    ):
        super().__init__(
            RegisterAction.READ,
            struct.pack("!HH", starting_address, quantity),
            slave_address,
        )
        self.starting_address = starting_address
        self.quantity = quantity

    def response_size(self):
        # 3 byte header
        # each returned field is actually 2 bytes (16-bit word)
        # 2 byte crc
        return 2 * self.quantity + 5

    def is_valid_response(self, response: bytes) -> bool:
        if not super().is_valid_response(response):
            return False
        if self.is_exception_response(response):
            return True
        return (
            len(response) == self.response_size()
            and response[2] == 2 * self.quantity
        )

    def parse_response(self, response: bytes):
        return bytes(response[3:-2])

    def __repr__(self):
        return f"ReadableRegisters(starting_address={self.starting_address}, quantity={self.quantity})"
