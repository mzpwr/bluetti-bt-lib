# bluetti-bt-lib
Inofficial Library for basic communication to bluetti powerstations.
Core functions based on https://github.com/warhammerkid/bluetti_mqtt

The current [Roadmap for this project and repositories using this library can be found here](https://github.com/users/Patrick762/projects/4).  
Fork architecture, PR tracking, and enhancement roadmap live in [`docs/README.md`](docs/README.md).

## Disclaimer
This library is provided without any warranty or support by Bluetti. I do not take responsibility for any problems it may cause in all cases. Use it at your own risk.

## Projects using this library

- [Home Assistant Integration (upstream)](https://github.com/Patrick762/hassio-bluetti-bt) / [mzpwr fork](https://github.com/mzpwr/hassio-bluetti-bt)
- MQTT Server (planned)
- [UPS Server (NUT compatible)](https://github.com/Patrick762/nut-server-bluetti)

## Supported Powerstations and data

Validated

|Device Name|total_battery_percent|dc_input_power|ac_input_power|dc_output_power|ac_output_power|
|-----------|---------------------|--------------|--------------|---------------|---------------|
|AC60       |✅                   |✅            |✅            |✅             |✅             |
|AC70       |✅                   |✅            |✅            |✅             |✅             |
|AC180      |✅                   |✅            |✅            |✅             |✅             |
|AC180P     |✅                   |✅            |✅            |✅             |✅             |
|EB3A       |✅                   |✅            |✅            |✅             |✅             |
|EP600      |✅                   |PV            |Grid          |❌             |AC Phases      |
|Handsfree 1|✅                   |✅            |✅            |✅             |✅             |

Added and mostly validated by contributors (some are moved here from the HA Integration https://github.com/Patrick762/hassio-bluetti-bt):


|Device Name|Contributor                                                                            |total_battery_percent|dc_input_power |ac_input_power |dc_output_power|ac_output_power|
|-----------|---------------------------------------------------------------------------------------|---------------------|---------------|---------------|---------------|---------------|
|AC2A       |[@ruanmed](https://github.com/ruanmed)                                                 |✅                   |✅             |✅             |✅             |✅             |
|AC50B      |[@goetzc](https://github.com/goetzc), [@JNaytech](https://github.com/JNaytech)         |✅                   |✅             |✅             |✅             |✅             |
|AC50P      |[@oliren](https://github.com/oliren)                                                   |✅                   |✅             |✅             |✅             |✅             |
|AC60       |[@mzpwr](https://github.com/mzpwr)                                                     |✅                   |✅             |✅             |✅             |✅             |
|AC60P      |[@mzpwr](https://github.com/mzpwr)                                                     |✅                   |✅             |✅             |✅             |✅             |
|AC70P      |[@matthewpucc](https://github.com/matthewpucc)                                         |✅                   |✅             |✅             |✅             |✅             |
|AC180P     |@Patrick762, [@maitredede](https://github.com/maitredede), [@mzpwr](https://github.com/mzpwr)|✅             |✅             |✅             |✅             |✅             |
|AC200L     |bluetti-mqtt                                                                           |✅                   |✅             |✅             |✅             |✅             |
|AC200M     |bluetti-mqtt                                                                           |✅                   |✅             |✅             |✅             |✅             |
|AC200PL    |[@0x4E4448](https://github.com/0x4E4448)                                               |✅                   |✅             |✅             |✅             |✅             |
|AC300      |bluetti-mqtt                                                                           |✅                   |✅             |✅             |✅             |✅             |
|AC500      |bluetti-mqtt                                                                           |✅                   |✅             |✅             |✅             |✅             |
|AP300      |[@seaburger](https://github.com/seaburger), [@happytechca](https://github.com/happytechca)|✅                |✅             |✅             |✅             |✅             |
|CHARGER2   |[@sidieje](https://github.com/sidieje)                                                 |✅                   |✅             |❌             |✅             |❌             |
|EL30V2     |[@dgudim](https://github.com/dgudim)                                                   |✅                   |✅             |✅             |✅             |✅             |
|EL100V2    |[@seaburger](https://github.com/seaburger), [lesolas20](https://github.com/lesolas20)  |✅                   |✅             |✅             |✅             |✅             |
|EL300      |[@suiciety](https://github.com/suiciety)                                               |✅                   |✅             |✅             |✅             |✅             |
|EP500      |bluetti-mqtt                                                                           |✅                   |✅             |✅             |✅             |✅             |
|EP500P     |bluetti-mqtt                                                                           |✅                   |✅             |✅             |✅             |✅             |
|EP760      |[@Apfuntimes](https://github.com/Apfuntimes)                                           |✅                   |PV             |Grid           |❌             |AC Phases      |
|EP800      |[@jhagenk](https://github.com/jhagenk)                                                 |✅                   |❌             |❌             |❌             |❌             |
|Handsfree 2|[@pablogiaccaglia](https://github.com/pablogiaccaglia)                                 |✅                   |✅             |✅             |✅             |✅             |
|PR30V2     |@gentoo90                                                                              |✅                   |✅             |✅             |✅             |✅             |
|PR100V2    |shares PR30V2 register layout (pending validation)                                     |✅                   |✅             |✅             |✅             |✅             |
|EL10       |[sidieje](https://github.com/sidieje), [@mzpwr](https://github.com/mzpwr)              |✅                   |✅             |✅             |✅             |✅             |
|FP         |[@rgw3d](https://github.com/rgw3d), [@madsciencetist](https://github.com/madsciencetist)|✅                   |✅             |✅             |✅             |✅             |

## Controls

Validated:

|Device Name|ctrl_ac|ctrl_dc|ctrl_charging_mode|ctrl_power_lifting|ctrl_eco (AC/DC)|
|-----------|-------|-------|------------------|------------------|----------------|
|AC60       |✅     |✅     |✅                |✅                |✅              |
|AC180P     |✅     |✅     |✅                |✅                |✅              |
|EB3A       |✅     |✅     |✅                |✅                |✅              |
|EP600      |✅     |❌     |❌                |❌                |❌              |
|Handsfree 1|✅     |✅     |✅                |✅                |✅              |

Added and mostly validated by contributors:
|Device Name|Contributor                                              |ctrl_ac|ctrl_dc|ctrl_ups_mode|soc_range_start|soc_range_end|
|-----------|---------------------------------------------------------|-------|-------|-------------|---------------|-------------|
|AC60P      |[@mzpwr](https://github.com/mzpwr)                       |✅     |✅     |❌           |❌             |❌           |
|AC200L     |bluetti-mqtt, [@seaburger](https://github.com/seaburger) |✅     |✅     |✅           |❌             |❌           |
|AP300      |[@happytechca](https://github.com/happytechca)           |✅     |✅     |✅           |✅             |✅           |
|EL30V2     |[@x3ccd4828](https://github.com/x3ccd4828)               |✅     |✅     |❌           |❌             |❌           |
|Handsfree 2|[@pablogiaccaglia](https://github.com/pablogiaccaglia)   |✅     |✅     |❌           |❌             |❌           |
|FP         |[@rgw3d](https://github.com/rgw3d), [@madsciencetist](https://github.com/madsciencetist)|✅     |✅     |✅           |❌             |❌           |

## Battery pack data

|Device Name|voltage|battery_soc|cell_voltages|
|-----------|-------|-----------|-------------|
|AC300      |✅     |✅         |✅           |

## Installation

```bash
pip install bluetti-bt-lib
```

## Commands for testing

Commands included in this library should only be used for testing.

### Scan for supported devices

The scanner discovers Bluetti devices by Bluetooth name. Without `-t`/`-s`, it stops after the first device found; with `-t SECONDS` (or `-s SECONDS`), it scans for that duration and lists all devices (deduplicated by address).

```bash
usage: bluetti-scan [-h] [-t SECONDS] [-f REGEX] [-r REGEX]

Detect Bluetti devices by Bluetooth name

options:
  -h, --help            show this help message and exit
  -t SECONDS, --timeout SECONDS, -s SECONDS, --scan-time SECONDS
                        Scan for this many seconds and list all discovered devices.
                        If omitted, stop after the first device is found.
  -f REGEX, --filter REGEX
                        Only show devices whose Bluetooth name matches this regex
  -r REGEX, --regex REGEX
                        Custom regex to match device name (replaces built-in device list)
```

Examples:

```bash
# Stop at first device (legacy behaviour)
bluetti-scan

# Scan for 15 seconds and list all devices
bluetti-scan -t 15

# Only devices whose name matches (e.g. AC60 or EP600)
bluetti-scan -t 10 -f "AC60|EP600"
```

Example output (one line per device): `['EB3A', '00:00:00:00:00:00']`

### Detect device type by mac address

```bash
usage: bluetti-detect [-h] mac

Detect bluetti devices

positional arguments:
  mac         Mac-address of the powerstation

options:
  -h, --help  show this help message and exit
```

Example:

```bash
bluetti-detect 00:00:00:00:00:00
```

Example output: `Device type is 'EB3A' with iot version 1 and serial 0000000000000. Full name: EB3A0000000000000`

### Read device data for supported devices

```bash
usage: bluetti-read [-h] [-m MAC] [-t TYPE] [-e]

Read data from Bluetti devices

options:
  -h, --help            show this help message and exit
  -m MAC, --mac MAC     Mac-address of the powerstation
  -t TYPE, --type TYPE  Type of the powerstation (AC70 f.ex.)
  -e, --encryption      Use encryption (required for some devices, e.g. Handsfree 1)
```

Examples:

```bash
bluetti-read -m 00:00:00:00:00:00 -t EB3A
bluetti-read -m 00:00:00:00:00:00 -t "Handsfree 1" -e
```

Example output:
```bash
FieldName.DEVICE_TYPE: EB3A
FieldName.DEVICE_SN: 0000000000000
FieldName.BATTERY_SOC: 92%
FieldName.DC_INPUT_POWER: 0W
FieldName.AC_INPUT_POWER: 0W
FieldName.AC_OUTPUT_POWER: 0W
FieldName.DC_OUTPUT_POWER: 0W
FieldName.CTRL_AC: False
FieldName.CTRL_DC: True
FieldName.CTRL_LED_MODE: LedMode.OFF
FieldName.CTRL_POWER_OFF: False
FieldName.CTRL_ECO: False
FieldName.CTRL_ECO_TIME_MODE: EcoMode.HOURS1
FieldName.CTRL_CHARGING_MODE: ChargingMode.STANDARD
FieldName.CTRL_POWER_LIFTING: False
```

### Write to supported device

```bash
usage: bluetti-write [-h] [-m MAC] [-t TYPE] [--on] [--off] [-v VALUE] [-s SELECT] [-e] field

Write to bluetti device

positional arguments:
  field                 Field name (ctrl_ac, ctrl_dc, ctrl_led_mode, ...)

options:
  -h, --help            show this help message and exit
  -m MAC, --mac MAC     Mac-address of the powerstation
  -t TYPE, --type TYPE  Type of the powerstation (AC70 f.ex.)
  --on                  Set field on (true)
  --off                 Set field off (false)
  -v VALUE, --value VALUE
                        Value to write (integer)
  -s SELECT, --select SELECT
                        Value to write to a Select/Enum field (e.g. COLD, STANDARD)
  -e, --encryption      Use encryption (required for e.g. EL10, Handsfree 1)
```

Examples:

```bash
bluetti-write -m 00:00:00:00:00:00 -t EB3A --on ctrl_ac
bluetti-write -m 00:00:00:00:00:00 -t EL10 -e -s COLD ctrl_led_mode
```

## Adding fields

To add new fields, you can use the `bluetti-detect` command to first find out which version of iot protocol is used and if it uses encryption.

After you got this information, you can use the `bluetti-readall` command to read every registry and save the data to a json file and a hexdump (10 bytes per line). You should also note all values you see in the app to later compare the data.

Here's how to use the `bluetti-readall` command:

```bash
usage: bluetti-readall [-h] [-m MAC] [-v VERSION] [-e]

Detect bluetti devices

options:
  -h, --help            show this help message and exit
  -m MAC, --mac MAC     Mac-address of the powerstation
  -v VERSION, --version VERSION
                        IoT protocol version
  -e, --encryption      Use encryption (required for some devices, e.g. Handsfree 1)
```

With the separate tool at [bluetti-bt-raw-reader](https://github.com/Patrick762/bluetti-bt-raw-reader) you can view those values in a more understandable way.

You can also share the output with me using [this form](https://forms.gle/ewp7DYigtaN3ZLc68)


To test added fields with the created json file, use `bluetti-parse`:

```bash
usage: bluetti-parse [-h] file

Parse readall output files

positional arguments:
  file        JSON file of the powerstation readall output

options:
  -h, --help  show this help message and exit
```
