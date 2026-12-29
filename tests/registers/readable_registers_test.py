import struct
import unittest

from bluetti_bt_lib.registers import ReadableRegisters
from bluetti_bt_lib.registers.DeviceRegister import modbus_crc


def _with_crc(payload: bytes) -> bytes:
    crc = struct.pack("<H", modbus_crc(payload))
    return payload + crc


class TestReadableRegisters(unittest.TestCase):
    def setUp(self):
        self.register = ReadableRegisters(100, 2)

    def test_initialization(self):
        self.assertEqual(self.register.register_action.value, 3)
        self.assertEqual(self.register.cmd[1], 3)

    def test_response_size(self):
        self.assertEqual(self.register.response_size(), 9)

    def test_parse_response(self):
        response = b"\x01\x03\x04\x00\x64\x00\x00\x79\x84"
        parsed = self.register.parse_response(response)
        self.assertEqual(parsed, b"\x00\x64\x00\x00")

    def test_strict_response_validation(self):
        valid = _with_crc(b"\x01\x03\x04\x00\x64\x00\x00")
        self.assertTrue(self.register.is_valid_response(valid))

        valid_exc = _with_crc(b"\x01\x83\x02")
        self.assertTrue(self.register.is_exception_response(valid_exc))
        self.assertTrue(self.register.is_valid_response(valid_exc))

        # Wrong slave address
        wrong_slave = _with_crc(b"\x02\x03\x04\x00\x64\x00\x00")
        self.assertFalse(self.register.is_valid_response(wrong_slave))

        # Wrong function code (0x06 instead of 0x03)
        wrong_func = _with_crc(b"\x01\x06\x04\x00\x64\x00\x00")
        self.assertFalse(self.register.is_valid_response(wrong_func))

        # Wrong byte count (2 bytes instead of 4)
        wrong_count = _with_crc(b"\x01\x03\x02\x00\x64")
        self.assertFalse(self.register.is_valid_response(wrong_count))

        # Bad CRC
        self.assertFalse(self.register.is_valid_response(valid[:-2] + b"\xde\xad"))
