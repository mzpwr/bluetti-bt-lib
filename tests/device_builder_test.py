import unittest

from bluetti_bt_lib.utils.device_builder import build_device
from bluetti_bt_lib.devices import DEVICES, Handsfree1


class TestDeviceBuilder(unittest.TestCase):
    def test_build(self):
        for name, cls in DEVICES.items():
            built = build_device(name + "12345678")
            self.assertIsInstance(built, cls)

    def test_handsfree1_aliases(self):
        self.assertIsInstance(build_device("Handsfree 12437000105117"), Handsfree1)
        self.assertIsInstance(build_device("H1000000000000"), Handsfree1)
