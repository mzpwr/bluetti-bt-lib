# Architecture & Technical Reference

This document describes the current architecture of `mzpwr/bluetti-bt-lib` (`main` @ `66c0754`).

---

## 1. Repository Layout

```text
bluetti-bt-lib/
├── bluetti_bt_lib/
│   ├── __init__.py                 # Public exports (BluettiDevice, DeviceConnection, Reader/Writer, Recognizer, build_device, enums, fields)
│   ├── const.py                    # GATT UUIDs (NOTIFY_UUID=ff01, WRITE_UUID=ff02)
│   ├── base_devices/               # Protocol base classes
│   │   ├── bluetti_device.py       # Abstract BluettiDevice (register block coalescing, parse, write command builder, field classifiers, slave_address)
│   │   ├── base_device_v1.py       # IoT Protocol V1 base (device type @ 10, SN @ 17, SOC @ 43, pack selector @ 3006)
│   │   └── base_device_v2.py       # IoT Protocol V2 base (device type @ 110, SN @ 116, SOC @ 102)
│   ├── bluetooth/                  # BLE transport, connection management, recognition, encryption
│   │   ├── device_connection.py    # DeviceConnection (shared BleakClient + BluettiEncryption, ble_device_provider, max_attempts, GATT cache recovery, fragment reassembly)
│   │   ├── device_reader.py        # DeviceReader & DeviceReaderConfig (shared/standalone connect, Modbus CRC reassembly, exception fallback, sync/deferred disconnect)
│   │   ├── device_writer.py        # DeviceWriter & DeviceWriterConfig (plain & encrypted writes with Modbus 0x06 ack confirmation)
│   │   ├── device_recognizer.py    # recognize_device() probing V2/V1 × encrypted/plain
│   │   └── encryption.py           # BluettiEncryption (ECDH SECP256R1 + ECDSA + AES-128-CBC)
│   ├── devices/                    # 34 device classes (35 registry keys incl. "H1" alias) + DEVICES registry + DEVICE_NAME_RE
│   ├── enums/                      # 10 exported enum modules (+ frequency_mode.py unexported TODO)
│   ├── fields/                     # 16 DeviceField implementations + FieldName (123 members) + FieldUnit (81 entries)
│   ├── registers/                  # Modbus RTU framing (DeviceRegister, ReadableRegisters, WriteableRegister) with configurable slave_address
│   ├── scripts/                    # 6 CLI entrypoints (scan, detect, read, readall, write, parse) + ReadallData
│   └── utils/                      # device_builder, device_info, privacy (mac_loggable), bleak_client_mock
├── docs/                           # Architecture, PR audit, and enhancement roadmap
├── tests/                          # 36 unittest modules (163 test cases across 6 CI suites)
├── .github/workflows/              # test.yml (push CI) & python-publish.yml (release → PyPI)
├── Dockerfile.test                 # Containerized unittest runner
├── setup.py / requirements.txt     # Packaging (fallback VERSION="0.1.9") & runtime dependencies
└── format.sh / test.sh             # Local formatting (black --target-version py310) & Docker test helper
```

---

## 2. System Architecture & Data Flow

```mermaid
flowchart TD
    Caller["Caller (HA Integration / CLI / NUT Server)"]
    Builder["utils/device_builder.py\nbuild_device(name)"]
    Recognizer["bluetooth/device_recognizer.py\nrecognize_device(mac)"]
    Device["devices/<model>.py\n(inherits BaseDeviceV1 / BaseDeviceV2)"]
    Conn["bluetooth/device_connection.py\nDeviceConnection\n(ble_device_provider / max_attempts)"]
    Reader["bluetooth/device_reader.py\nDeviceReader"]
    Writer["bluetooth/device_writer.py\nDeviceWriter"]
    Enc["bluetooth/encryption.py\nBluettiEncryption"]
    Reg["registers/\nReadableRegisters & WriteableRegister"]
    BLE["Bleak / bleak-retry-connector\nGATT ff01 (notify) & ff02 (write)"]
    Fields["fields/\nDeviceField.parse() & in_range()"]

    Caller --> Recognizer
    Caller --> Builder
    Builder --> Device
    Recognizer --> Reader
    Caller --> Conn
    Caller --> Reader
    Caller --> Writer
    Reader --> Conn
    Writer --> Conn
    Reader --> Device
    Writer --> Device
    Device --> Reg
    Reader --> Reg
    Writer --> Reg
    Conn --> Enc
    Conn --> BLE
    BLE -->|"Raw / AES-CBC payload"| Conn
    Conn -->|"Decrypted Modbus payload"| Reader
    Reader -->|"parse(addr, body)"| Device
    Device --> Fields
    Fields -->|"dict[field_name, value]"| Caller
```

### Public API Surface (`bluetti_bt_lib/__init__.py`)
- `BluettiDevice`
- `DeviceConnection`
- `DeviceReader`, `DeviceReaderConfig`
- `DeviceWriter`, `DeviceWriterConfig`
- `DeviceRecognizerResult`, `recognize_device`
- `build_device`
- `DeviceField`, `FieldName`, `FieldUnit`, `get_unit`
- `IntField`, `SignedDecimalField`, `NumberField`
- Enums: `ChargingMode`, `DisplayMode`, `EL10LedMode`, `EcoMode`, `LedMode`, `OutputMode`, `SplitPhaseMode`, `UpsMode`, `UpsModeV2`, `WorkingMode`

---

## 3. Protocol & Transport Layers

### 3.1 BLE Characteristics (`bluetti_bt_lib/const.py`)
| Constant | UUID | Direction | Role |
|----------|------|-----------|------|
| `NOTIFY_UUID` | `0000ff01-0000-1000-8000-00805f9b34fb` | Device → Client | Handshake messages & Modbus responses |
| `WRITE_UUID` | `0000ff02-0000-1000-8000-00805f9b34fb` | Client → Device | Handshake replies & Modbus commands |

### 3.2 `DeviceConnection` & Native HA Bluetooth Integration
`DeviceConnection` owns the `BleakClientWithServiceCache` and `BluettiEncryption` session:
- **`ble_device_provider`**: Optional `Callable[[], BLEDevice | None]`. When provided (e.g., Home Assistant's `bluetooth.async_ble_device_from_address(hass, address, connectable=True)`), `DeviceConnection` resolves the `BLEDevice` directly from `habluetooth` without starting raw `BleakScanner` scans on `hci0`, and forwards a fresh-device `ble_device_callback` to `bleak_retry_connector.establish_connection()`.
- **`max_attempts`**: Configurable retry cap passed to `establish_connection()` (defaults to `10` for backward compatibility).
- **Stale GATT service cache recovery (Issue #111)**: If `start_notify` fails with `BleakCharacteristicNotFoundError` (or `"Characteristic ... was not found"`), `DeviceConnection.connect()` (and standalone `DeviceReader`) disconnects and retries once with `use_services_cache=False` to force fresh GATT service discovery.
- **Event-driven handshake**: Uses `asyncio.Event` (`_handshake_complete`) created before `start_notify()` so ECDH completes in ~1–1.5 s instead of polling with `sleep(5)`.
- **Clean teardown**: When `DeviceReaderConfig.keep_alive_seconds <= 0`, `DeviceReader.read()` awaits `connection.disconnect()` synchronously in `finally:` before returning; when `keep_alive_seconds > 0`, it schedules a cancellable deferred disconnect task.

### 3.3 Register Block Coalescing & Modbus RTU Framing (`bluetti_bt_lib/base_devices/` & `registers/`)
- **Register block coalescing (`BluettiDevice._coalesce_fields`)**: Contiguous or nearby fields within `MAX_REGISTER_GAP = 8` (capped at `MAX_REGISTER_QUANTITY = 40` registers per request) are merged into multi-register `ReadableRegisters` blocks for both device and pack polling, automatically deduplicating overlapping addresses. If any device returns a Modbus exception (`0x83`) or empty response for a multi-field block, `DeviceReader` automatically falls back to reading the individual fields in that range.
- **Multi-packet Modbus reassembly & CRC-16 validation (`DeviceReader._on_data`)**: Incoming BLE notification packets are buffered until `current_registers.response_size()` bytes arrive (or a valid 5-byte Modbus exception frame is detected), then verified with `is_valid_response()` (CRC-16) before resolving `notify_future`.
- **Write-ack confirmation (`DeviceWriter`, Issue #105)**: `DeviceWriterConfig.ack_timeout` (default `2.0 s`, set `0` to disable) waits for the 8-byte Modbus `0x06` echo (verified by CRC-16) over shared `DeviceConnection` notifications or standalone `NOTIFY_UUID` subscriptions, returning `False` on `0x86` Modbus exceptions or invalid CRC while falling back cleanly for non-echoing firmware.
- All register operations wrap standard Modbus RTU frames with little-endian Modbus CRC-16 (`crcmod.predefined.mkCrcFun("modbus")`) and configurable `slave_address` (`1` default, `0` for 2nd-gen IoT devices like `AP300`):

- **Read Holding Registers (`RegisterAction.READ = 0x03`, `ReadableRegisters`)**:
  - Request (8 bytes): `[slave_addr][0x03][start_hi][start_lo][qty_hi][qty_lo][crc_lo][crc_hi]`
  - Expected response size: `2 * quantity + 5` bytes (`[addr][0x03][byte_count][data...][crc_lo][crc_hi]`)
  - Payload slice: `response[3:-2]`
- **Write Single Register (`RegisterAction.WRITE = 0x06`, `WriteableRegister`)**:
  - Request (8 bytes): `[slave_addr][0x06][addr_hi][addr_lo][val_hi][val_lo][crc_lo][crc_hi]`
  - Expected response size: `8` bytes
  - Payload slice: `response[4:6]`

### 3.4 IoT Protocol V1 vs V2 (`bluetti_bt_lib/base_devices/`)

| Aspect | `BaseDeviceV1` (IoT v1) | `BaseDeviceV2` (IoT v2) |
|--------|-------------------------|-------------------------|
| Device Type Register | `10` (`StringField`, 6 words) | `110` (`SwapStringField`, 6 words) |
| Serial Number Register | `17` (`SerialNumberField`, 4 words) | `116` (`SerialNumberField`, 4 words) |
| Battery SOC Register | `43` (`UIntField`, `0..100`) | `102` (`UIntField`, `0..100`) |
| Base Power Fields | `36` DC in, `37` AC in, `38` AC out, `39` DC out | None in base (defined per model, typically `140–146`) |
| `readall` Scan Range | `0..8000` (step 10) | `0..20000` (step 10) |
| Battery Pack Selector | `WriteableRegister(3006, pack)` | Not implemented (`# TODO test` at `7000`) |
| Typical Models | `EB3A`, `AC200L/M/PL`, `AC300`, `AC500`, `EP500/P` | `AC2A/P`, `AC50B/P`, `AC60/P`, `AC70/P`, `AC180/P/T`, `AP300`, `CHARGER2`, `EL10`, `EL30V2`, `EL100V2`, `EL300`, `EP600/760/800/2000`, `FP`, `Handsfree 1/2`, `PR30V2`, `PR100V2` |

### 3.5 Encryption Handshake (`bluetti_bt_lib/bluetooth/encryption.py`)
Encrypted devices wrap Modbus payloads in AES-128-CBC after an authenticated ECDH (SECP256R1) key exchange. Pre-key-exchange frames use magic header `0x2a2a` (`"**"`) and a 2-byte additive checksum (`hexsum`). Both `DeviceConnection` and `DeviceReader` handle fragmented AES frames, in-band encrypted `CHALLENGE` refreshes, `InvalidSignature` restarts, and full `reset()` clearing both secure and unsecure AES keys/IVs.

```mermaid
sequenceDiagram
    participant C as Client (DeviceConnection)
    participant D as Bluetti Device (BLE)

    C->>D: start_notify(NOTIFY_UUID ff01)
    D-->>C: CHALLENGE (2a2a 0104 <4B seed> <csum>)
    Note over C: unsecure_iv = MD5(reversed(seed))<br/>unsecure_key = unsecure_iv XOR LOCAL_AES_KEY
    C->>D: CHALLENGE_REPLY (2a2a 0204 <iv[8:12]> <csum>)
    D-->>C: CHALLENGE_ACCEPTED (2a2a 0301 00 <csum>)
    D-->>C: AES_CBC(unsecure_key, unsecure_iv, PEER_PUBKEY: 2a2a 0480 <64B pubkey + 64B ECDSA sig> <csum>)
    Note over C: Verify ECDSA-SHA256(pubkey + unsecure_iv) with PUBLIC_KEY_K2<br/>Generate ephemeral SECP256R1 keypair<br/>Sign(my_pubkey + unsecure_iv) with PRIVATE_KEY_L1
    C->>D: AES_CBC(unsecure_key, unsecure_iv, MY_PUBKEY: 2a2a 0580 <64B pubkey + 64B sig> <csum>)
    D-->>C: AES_CBC(unsecure_key, unsecure_iv, PUBKEY_ACCEPTED: 2a2a 0601 00 <csum>)
    Note over C: secure_aes_key = ECDH(my_privkey, peer_pubkey)<br/>_handshake_complete.set()
    loop Per Register Read / Write
        C->>D: [2B len][4B rand_iv_seed] + AES_CBC(secure_aes_key, MD5(iv_seed), modbus_cmd)
        D-->>C: [2B len][4B rand_iv_seed] + AES_CBC(secure_aes_key, MD5(iv_seed), modbus_resp)
    end
```

---

## 4. Field & Enum Type System

### 4.1 Field Classes (`bluetti_bt_lib/fields/`)

| Field Class | Words | Parsing Behavior | Writeable | Category (`BluettiDevice`) |
|-------------|-------|------------------|-----------|----------------------------|
| `DeviceField` | var | Abstract base (`parse`, `is_writeable`, `allowed_write_type`, `in_range`) | `False` | — |
| `UIntField` | 1 | Big-endian `uint16`, optional `multiplier`, `min`/`max`, optional `writeable=True` | Optional | Sensor |
| `IntField` | 1 | Big-endian signed `int16` (`!h`), optional `multiplier`, `min`/`max` | `False` | Sensor |
| `DecimalField` | 1 | `Decimal(uint16) / 10**scale * Decimal(multiplier) + Decimal(offset)`, optional `min`/`max` | `False` | Sensor |
| `SignedDecimalField` | 1 | Signed `int16` (`!h`) scaled by `10**scale * multiplier` | `False` | Sensor |
| `DecimalArrayField` | `size` | List of `Decimal` values (`size` × `uint16 / 10**scale`); used for cell voltages | `False` | Sensor |
| `NumberField` | 1 | Writeable numeric register (`int`/`float` → `uint16`, `min`/`max`/`step`) | `True` (`int`/`float`) | Number |
| `BoolField` | 1 | `0` → `False`, `1` → `True`, any other value → `None` | `False` | Bool |
| `BoolFieldNonZero` | 1 | `1` → `True`, any other value (e.g. `3` on AC2P) → `False` | `False` | Bool |
| `SwitchField` | 1 | Subclass of `BoolField`; writes `1`/`0` for `True`/`False` | `True` (`bool`) | Switch |
| `EnumField` | 1 | Maps `uint16` to `Enum` member (`None` if invalid) | `False` | Sensor |
| `SelectField` | 1 | Subclass of `EnumField`; writes `enum_member.value` | `True` (`Enum`) | Select |
| `StringField` | `size` | ASCII decode stripping trailing `\x00` | `False` | Sensor |
| `SwapStringField` | `size` | Byte-pairs swapped before ASCII decode (IoT V2 strings) | `False` | Sensor |
| `SerialNumberField` | 4 | 4 × `uint16` little-endian word order into 64-bit integer | `False` | Sensor |
| `VersionField` | 2 | 2 × `uint16` little-endian word order divided by `100` (`Decimal`) | `False` | Sensor |

**Field Name Registry & Units:**
- `FieldName` (`bluetti_bt_lib/fields/FieldName.py`): **123** unique enum values.
- `FieldUnit` (`bluetti_bt_lib/fields/FieldUnit.py`): **81** unit mappings (`W`, `V`, `A`, `Hz`, `%`, `kWh`, `h`, `°C`) via `get_unit()`.

### 4.2 Enums (`bluetti_bt_lib/enums/`)
| Enum | Exported | Values |
|------|----------|--------|
| `ChargingMode` | Yes | `STANDARD=0`, `SILENT=1`, `TURBO=2`, `CUSTOM=4` |
| `DisplayMode` | Yes | `SEC30=2`, `MIN1=3`, `MIN5=4`, `NEVER=5` |
| `EcoMode` | Yes | `HOURS1=1`, `HOURS2=2`, `HOURS3=3`, `HOURS4=4` |
| `EL10LedMode` | Yes | `OFF=0`, `COLD=1`, `WARM=2`, `SOS=3` |
| `LedMode` | Yes | `LOW=1`, `HIGH=2`, `SOS=3`, `OFF=4` |
| `OutputMode` | Yes | `STOP=0`, `INVERTER_OUTPUT=1`, `BYPASS_OUTPUT_C=2`, `BYPASS_OUTPUT_D=3`, `LOAD_MATCHING=4` |
| `SplitPhaseMode` | Yes | `SLAVE=0`, `MASTER=1` |
| `UpsMode` | Yes | `CUSTOMIZED=1`, `PV_PRIORITY=2`, `STANDARD=3`, `TIME_CONTROL=4` |
| `UpsModeV2` | Yes | `CUSTOMIZED=1`, `PV_PRIORITY=2`, `STANDARD=3`, `TIME_CONTROL=4` |
| `WorkingMode` | Yes | `CUSTOM=1`, `SELF_CONSUMPTION=2`, `BACKUP=4`, `TIME_OF_USE=5` |
| `FrequencyMode` | **No** (`# TODO`) | `H50=1`, `H60=2` (not imported in `enums/__init__.py`) |

---

## 5. Supported Device Matrix (`main` @ `66c0754` — 34 Models / 35 Registry Keys)

| Device | Base | Total Fields | Switches | Selects | Numbers | Bools | Slave | Packs | Notes |
|--------|------|--------------|----------|---------|---------|-------|-------|-------|-------|
| `AC2A` | V2 | 11 | 0 | 0 | 0 | 3 | 1 | 0 | Read-only status |
| `AC2P` | V2 | 14 | 3 | 0 | 0 | 3 | 1 | 0 | `BoolFieldNonZero` on shared regs `2011/2012/2021` |
| `AC50B` | V2 | 8 | 0 | 0 | 0 | 0 | 1 | 0 | Includes `DC_INPUT_POWER` @ 144 (PR #101) |
| `AC50P` | V2 | 11 | 3 | 0 | 0 | 0 | 1 | 0 | Added from PR #110 |
| `AC60` | V2 | 27 | 5 | 3 | 0 | 0 | 1 | 0 | Live-validated (PRs #2 & #4); `BATTERY_TEMPERATURE` omitted (reg 6007 reads 0) |
| `AC60P` | V2 | 27 | 5 | 3 | 0 | 0 | 1 | 0 | Mirrors validated `AC60` layout |
| `AC70` | V2 | 26 | 5 | 3 | 0 | 0 | 1 | 0 | Rich sensor + ECO/charging/power-lifting controls |
| `AC70P` | V2 | 14 | 0 | 0 | 0 | 0 | 1 | 0 | Sensors only |
| `AC180` | V2 | 25 | 5 | 3 | 0 | 0 | 1 | 0 | Rich sensor + controls |
| `AC180P` | V2 | 28 | 5 | 3 | 0 | 0 | 1 | 0 | Live-validated (PR #108 + PR #4): PV, AC freq/curr, ECO, SOH, temp, BMS, time remaining |
| `AC180T` | V2 | 14 | 0 | 0 | 0 | 0 | 1 | 0 | Sensors only |
| `AC200L` | V1 | 22 | 3 | 2 | 0 | 0 | 1 | 0 | Sensors + AC/DC/UPS/grid controls |
| `AC200M` | V1 | 17 | 3 | 1 | 0 | 0 | 1 | 0 | Write timing issue noted in upstream #105 |
| `AC200PL` | V1 | 17 | 3 | 1 | 0 | 0 | 1 | 0 | Same pattern as AC200M |
| `AC300` | V1 | 25 | 2 | 1 | 0 | 1 | 1 | 4 | **Open bug:** reg `43` collides (`BATTERY_SOC` vs `POWER_GENERATION`) |
| `AC500` | V1 | 23 | 2 | 2 | 0 | 1 | 1 | 0 | Fixed 10× scale on regs `71`/`74` (PR #75) |
| `AP300` | V2 | 24 | 6 | 3 | 2 | 0 | **0** | 0 | Full model from PR #61 + `slave_address=0` (PR #66) |
| `CHARGER2` | V2 | 17 | 0 | 0 | 0 | 0 | 1 | 0 | Added from PR #104 (`SignedDecimalField`) |
| `EB3A` | V1 | 19 | 5 | 3 | 0 | 0 | 1 | 0 | Validated V1 reference device |
| `EL10` | V2 | 31 | 5 | 5 | 0 | 0 | 1 | 0 | Encrypted V2; includes `CTRL_LED_MODE` (`EL10LedMode`) |
| `EL30V2` | V2 | 19 | 5 | 3 | 0 | 0 | 1 | 0 | Encrypted V2; sensors + AC/DC/ECO/charging/power-lifting controls |
| `EL100V2` | V2 | 26 | 5 | 4 | 0 | 0 | 1 | 0 | Full sensors, controls, SOC range, display timeout, BMS, WiFi |
| `EL300` | V2 | 19 | 5 | 3 | 0 | 0 | 1 | 0 | Encrypted V2 (PR #96) |
| `EP500` | V1 | 23 | 2 | 2 | 0 | 1 | 1 | 0 | Split-phase + UPS controls |
| `EP500P` | V1 | 23 | 2 | 2 | 0 | 1 | 1 | 0 | Split-phase + UPS controls |
| `EP600` | V2 | 48 | 1 | 0 | 0 | 1 | 1 | 0 | 3-phase grid/AC/SM/PV; signed export issue (#74) |
| `EP760` | V2 | 33 | 3 | 0 | 0 | 0 | 1 | 0 | Updated from PR #88 (`IntField`, PV3, grid limits) |
| `EP800` | V2 | 3 | 0 | 0 | 0 | 0 | 1 | 0 | Base V2 fields only |
| `EP2000` | V2 | 26 | 0 | 0 | 0 | 2 | 1 | 0 | 3-phase grid/AC/PV sensors |
| `FP` | V2 | 34 | 7 | 4 | 0 | 0 | 1 | 0 | FridgePower encrypted V2 (PR #106, `UpsModeV2`) |
| `Handsfree 1` (`H1`) | V2 | 29 | 5 | 3 | 0 | 0 | 1 | 0 | Live-validated encrypted V2 (PR #3); registered under both `"Handsfree 1"` and `"H1"` |
| `Handsfree 2` | V2 | 17 | 2 | 0 | 0 | 0 | 1 | 0 | Encrypted V2; includes `CTRL_AC` & `CTRL_DC` |
| `PR30V2` | V2 | 8 | 0 | 0 | 0 | 0 | 1 | 0 | Basic V2 power sensors |
| `PR100V2` | V2 | 8 | 0 | 0 | 0 | 0 | 1 | 0 | Premium 100 V2 basic power + AC input voltage |

---

## 6. CLI Tools (`bluetti_bt_lib/scripts/`)

Installed via `console_scripts` in `setup.py`:

| Command | Module | Purpose | Remaining Limitations |
|---------|--------|---------|-----------------------|
| `bluetti-scan [-t SEC] [-f REGEX] [-r REGEX]` | `bluetti_scan.py` | Scan BLE advertisements matching `DEVICE_NAME_RE` or custom regex | Timeout handler calls `exit()` abruptly |
| `bluetti-detect <mac>` | `bluetti_detect.py` | Probe IoT version, encryption, type, and SN | Prints `WARNING` logs only |
| `bluetti-read -m <mac> -t <type> [-e]` | `bluetti_read.py` | Poll all registers for a device class | Uses standalone `DeviceReader` |
| `bluetti-readall -m <mac> -v <1\|2> [-e]` | `bluetti_readall.py` | Dump entire register space (10 regs/req) to JSON + `.txt` hexdump | `export_hexdump_file` truncates 40-char hex strings (`range(0, 20, 2)`) |
| `bluetti-write -m <mac> -t <type> ... <field>` | `bluetti_write.py` | Write a switch/select/int field (`-e` & `-v 0` fixed) | — |
| `bluetti-parse <file>` | `bluetti_parse.py` | Parse a `bluetti-readall` JSON dump offline | **Off-by-1 bug:** `readall` starts at reg `0`, but `parse()` passes `starting_address=1`; lacks `device is None` and `pack_*` guards |

---

## 7. Testing, CI/CD & Packaging

- **Unit Tests (`tests/`)**: **36 modules, 163 passing tests** across 6 `unittest discover` suites (`tests`, `tests/fields`, `tests/registers`, `tests/base_devices`, `tests/devices`, `tests/bluetooth`).
  - Covers fields, registers (`slave_address`), register coalescing & pack coalescing, encryption key exchange (`key_exchange_test.py`), `DeviceConnection` (callbacks, fragment buffering, `ble_device_provider`, `max_attempts`, Issue #111 GATT cache recovery), `DeviceReader` & `DeviceWriter` shared/standalone connections (20-byte chunked Modbus reassembly, CRC-16 rejection, Modbus exception fallback, `0x06` write-ack echo & `0x86` rejection), and dedicated device suites (`ac60`, `ac60p`, `ac180p`, `ap300`, `charger2`, `el10`, `el300`, `ep600`, `ep760`, `ep2000`, `fp`, `handsfree1`).
- **CI (`.github/workflows/test.yml`)**: Runs all 6 unittest suites on `push` (still missing `pull_request` trigger).
- **Packaging (`setup.py` / `requirements.txt`)**: Fallback `VERSION = os.getenv("LIB_VERSION") or "0.1.9"` supports direct pip/GitHub installs; migration to `pyproject.toml` is tracked in Block C.
