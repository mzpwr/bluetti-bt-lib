import asyncio
import logging
from typing import Any, Callable, List

from bleak.backends.device import BLEDevice

from ..base_devices import BluettiDevice, BaseDeviceV1, BaseDeviceV2
from ..bluetooth import DeviceConnection, DeviceReader, DeviceReaderConfig
from ..devices import DEVICE_NAME_RE
from ..fields import FieldName

_LOGGER = logging.getLogger(__name__)


class DeviceRecognizerResult:
    def __init__(
        self, name: str, iot_version: int, encrypted: bool, sn: int | None = None
    ):
        self.name = name
        self.iot_version = iot_version
        self.encrypted = encrypted
        self.sn = sn
        self.full_name = name + str(sn)


async def recognize_device(
    mac: str,
    future_builder_method: Callable[[], asyncio.Future[Any]],
    ble_device_provider: Callable[[], BLEDevice | None] | None = None,
    max_attempts: int = 10,
) -> DeviceRecognizerResult | None:
    """Identify a Bluetti device's model, IoT version, encryption mode, and serial number.

    Reuses a single DeviceConnection per probe candidate across the DEVICE_TYPE and
    DEVICE_SN reads, and guarantees disconnect on exit.
    """
    # Since we don't know the type we use the base device
    bluetti_devices: List[BluettiDevice] = [
        BaseDeviceV2(),
        BaseDeviceV1(),
    ]

    for bluetti_device in bluetti_devices:
        for use_encryption, timeout in ((True, 15), (False, 8)):
            connection = DeviceConnection(
                mac,
                use_encryption=use_encryption,
                ble_device_provider=ble_device_provider,
                max_attempts=max_attempts,
            )
            device_reader = DeviceReader(
                mac,
                bluetti_device,
                future_builder_method,
                DeviceReaderConfig(
                    timeout=timeout,
                    use_encryption=use_encryption,
                    keep_alive_seconds=5,
                    cache_static_fields=False,
                ),
                connection=connection,
            )

            try:
                # We only need 6 registers to get the device type
                data = await device_reader.read(
                    bluetti_device.get_device_type_registers(),
                )

                if data is None:
                    continue

                type_data = data.get(FieldName.DEVICE_TYPE.value)

                if type_data is None:
                    _LOGGER.error("No data in device type type_data")
                    continue

                if not isinstance(type_data, str):
                    _LOGGER.error("Invalid data in device type type_data")
                    continue

                if type_data == "":
                    continue

                if DEVICE_NAME_RE.match(type_data + "12345678") is None:
                    # Some V2 Devices populate the V1 register for type, so we need to check here
                    _LOGGER.warning("Device has populated type_data with trash data")
                    continue

                data = await device_reader.read(
                    bluetti_device.get_device_sn_registers(),
                )

                if data is None:
                    return DeviceRecognizerResult(
                        type_data,
                        bluetti_device.get_iot_version(),
                        use_encryption,
                        "000000000000",  # Use dummy SN
                    )

                sn_data = data.get(FieldName.DEVICE_SN.value)

                if not isinstance(sn_data, int) or sn_data == "":
                    return DeviceRecognizerResult(
                        type_data,
                        bluetti_device.get_iot_version(),
                        use_encryption,
                        "000000000000",  # Use dummy SN
                    )

                return DeviceRecognizerResult(
                    type_data,
                    bluetti_device.get_iot_version(),
                    use_encryption,
                    sn_data,
                )
            finally:
                if (
                    device_reader._disconnect_task is not None
                    and not device_reader._disconnect_task.done()
                ):
                    device_reader._disconnect_task.cancel()
                await connection.disconnect()

    return None
