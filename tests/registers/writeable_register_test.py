import struct
import unittest

from bluetti_bt_lib.registers import WriteableRegister
from bluetti_bt_lib.registers.DeviceRegister import modbus_crc


def _with_crc(payload: bytes) -> bytes:
    return payload + struct.pack("<H", modbus_crc(payload))


class TestWriteableRegister(unittest.TestCase):
    def setUp(self):
        self.register = WriteableRegister(100, 1)

    def test_initialization(self):
        self.assertEqual(self.register.register_action.value, 6)
        self.assertEqual(self.register.cmd[1], 6)

    def test_parse_response(self):
        response = b"\x01\x03\x04\x00\x01\x00\x00\x79"
        parsed = self.register.parse_response(response)
        self.assertEqual(parsed, b"\x01\x00")

    def test_strict_write_ack_validation(self):
        exact_echo = bytes(self.register)
        self.assertTrue(self.register.is_valid_response(exact_echo))

        valid_exc = _with_crc(b"\x01\x86\x02")
        self.assertTrue(self.register.is_exception_response(valid_exc))
        self.assertTrue(self.register.is_valid_response(valid_exc))

        # Wrong echoed address (101 instead of 100)
        wrong_addr = bytes(WriteableRegister(101, 1))
        self.assertFalse(self.register.is_valid_response(wrong_addr))

        # Wrong echoed value (2 instead of 1)
        wrong_val = bytes(WriteableRegister(100, 2))
        self.assertFalse(self.register.is_valid_response(wrong_val))

        # Wrong slave address
        wrong_slave = bytes(WriteableRegister(100, 1, slave_address=2))
        self.assertFalse(self.register.is_valid_response(wrong_slave))

        # Wrong function code (READ response)
        wrong_func = _with_crc(b"\x01\x03\x00\x64\x00\x01")
        self.assertFalse(self.register.is_valid_response(wrong_func))
