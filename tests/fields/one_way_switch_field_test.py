import unittest

from bluetti_bt_lib.fields import FieldName, OneWaySwitchField


class TestOneWaySwitchField(unittest.TestCase):
    def setUp(self):
        self.field = OneWaySwitchField(FieldName.CTRL_POWER_OFF, 2013)

    def test_is_writeable(self):
        self.assertTrue(self.field.is_writeable())

    def test_allowed_write_type(self):
        self.assertTrue(self.field.allowed_write_type(True))
        self.assertTrue(self.field.allowed_write_type(False))
        self.assertFalse(self.field.allowed_write_type(1))
        self.assertFalse(self.field.allowed_write_type("on"))

    def test_default_and_custom_write_value(self):
        self.assertEqual(self.field.write_value, 1)
        custom = OneWaySwitchField(FieldName.CTRL_POWER_OFF, 2013, write_value=2)
        self.assertEqual(custom.write_value, 2)

    def test_parse(self):
        self.assertFalse(self.field.parse(b"\x00\x00"))
        self.assertTrue(self.field.parse(b"\x00\x01"))
