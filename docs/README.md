# bluetti-bt-lib Repository Documentation

> **Last Updated:** 2026-12-30  
> **Repository:** [`mzpwr/bluetti-bt-lib`](https://github.com/mzpwr/bluetti-bt-lib) (`main` @ `25102e2` + Wave 6d `EL10` upgrade, forked from [`Patrick762/bluetti-bt-lib`](https://github.com/Patrick762/bluetti-bt-lib))  
> **Companion HA Integration Fork:** [`mzpwr/hassio-bluetti-bt`](https://github.com/mzpwr/hassio-bluetti-bt) (`main` @ `17b4e83`, tag `0.2.9` — Phases 1–2 & Waves 6a–6c Done ✅)

This documentation suite provides an architectural, operational, and strategic reference for `mzpwr/bluetti-bt-lib` — including upstream PR reconciliation status, completed fork milestones, confirmed remaining defects, and the prioritized enhancement roadmap.

---

## Documentation Index

| Document | Purpose |
|----------|---------|
| **[ARCHITECTURE.md](ARCHITECTURE.md)** | System architecture, BLE/Modbus/ECDH-AES encryption protocols, `DeviceConnection` & `ble_device_provider`, register coalescing, static register caching, GATT cache recovery, strict Modbus CRC reassembly, write-ack confirmation, field & enum type system (including `OneWaySwitchField`), supported device matrix (34 models / 35 registry keys), CLI tools, and test infrastructure (185 tests). |
| **[OPEN_PULL_REQUESTS.md](OPEN_PULL_REQUESTS.md)** | Audit of upstream `Patrick762/bluetti-bt-lib` PRs and `mzpwr/bluetti-bt-lib` PRs (#1–#9), showing what has already been integrated into `mzpwr/bluetti-bt-lib` `main` versus what remains open/pending. |
| **[ENHANCEMENT_ROADMAP.md](ENHANCEMENT_ROADMAP.md)** | Unified roadmap for both `mzpwr/bluetti-bt-lib` and `mzpwr/hassio-bluetti-bt` — completed milestones, confirmed defects, upstream & public-fork ecosystem audit, 5-device hardware capability matrix, prioritized Waves 5–7 / Phases 1–3, and hardware register discovery guidelines. |

---

## Executive Summary

### What `bluetti-bt-lib` Does
`bluetti-bt-lib` is an asynchronous Python library built on `bleak` and `bleak-retry-connector` for communicating with Bluetti portable power stations and home backup systems over Bluetooth Low Energy (BLE) using Modbus RTU framing (with optional ECDH + AES-128-CBC encryption). It serves as the core transport and register-parsing layer for [`hassio-bluetti-bt`](https://github.com/mzpwr/hassio-bluetti-bt) and [`nut-server-bluetti`](https://github.com/Patrick762/nut-server-bluetti).

### Key Milestones Completed in `mzpwr/bluetti-bt-lib`

1. **Waves 1–4 Upstream PR Consolidation (`2c6be97`–`13b6a43`)**
   - Integrated critical BLE & encryption fixes (**#98**, **#99**, **#78**, **#81**, Issue **#114** `finally:` cleanup, `asyncio.Event` handshake wait, mutable default argument fixes, `except Exception:`).
   - Integrated protocol & field extensions: configurable `slave_address` (**#66**), `DecimalField` `offset` (**#108**), `NumberField` + `WorkingMode` (**#61**), `IntField` (**#88**), `SignedDecimalField` (**#104**).
   - Added shared persistent `DeviceConnection` and unified encrypted `DeviceWriter` (**#60**).
   - Integrated device additions & register fixes: `AC500` 10× fix (**#75**), `AC50B` DC input (**#101**), `EL300` (**#96**), `FP` (**#106**), `AC50P` (**#110**), `AP300` (**#61**), `CHARGER2` (**#104**), `EP760` (**#88**), `AC180P` (**#108**).
2. **Hardware-Validated Device PRs (#2, #3, #4)**
   - **PR #2**: Validated `AC60` / `AC60P` telemetry (`AC_INPUT_VOLTAGE` decimal fix, `DC_INPUT_VOLTAGE/CURRENT`, `AC_OUTPUT_VOLTAGE/FREQUENCY`, `BATTERY_SOH`) and `CTRL_CHARGING_MODE` (`2020`).
   - **PR #3**: Validated `Handsfree 1` telemetry, encrypted controls (`CTRL_AC`, `CTRL_DC`, `CTRL_CHARGING_MODE`, `CTRL_POWER_LIFTING`, ECO controls), `"H1"` device alias, and encrypted `DeviceWriter` hardening.
   - **PR #4**: Validated `TIME_REMAINING` (reg `104`, minutes → hours), `AC_INPUT_FREQUENCY/CURRENT`, full ECO controls, and `VER_BMS` on `AC180P`, `AC60`, and `AC60P`.
3. **Home Assistant Native Bluetooth Compatibility (PR #5 & `2d4dff4`)**
   - Added `setup.py` fallback version (`"0.1.9"`) so direct GitHub/pip installs from HA `manifest.json` succeed without `LIB_VERSION`.
   - **PR #5**: Added optional `ble_device_provider` and `max_attempts` to `DeviceConnection` (forwarding `ble_device_callback` to `bleak_retry_connector`) so HA integrations use `bluetooth.async_ble_device_from_address()` instead of raw `BleakScanner` scans, plus synchronous `disconnect()` when `keep_alive_seconds <= 0`.
4. **Block A — BLE Performance & Transport Hardening (PR #7 & PR #9)**
   - **Register Block Coalescing (`BluettiDevice`, Issue #68)**: Merges contiguous/nearby registers (`MAX_REGISTER_GAP = 8`, `MAX_REGISTER_QUANTITY = 40`) with automatic per-field Modbus exception fallback, cutting `AC180P`/`AC60`/`Handsfree 1`/`EL10` from 27–31 requests down to 10 requests (~3–4 s live polls on HA).
   - **Stale GATT Service Cache Recovery (Issue #111)**: Automatically catches missing-characteristic errors (`0000ff01` not found) and retries once with `use_services_cache=False`.
   - **Modbus Multi-Packet Reassembly & CRC-16 Validation**: Buffers multi-packet BLE notification fragments until `response_size()` (or valid 5-byte `0x83` exception frames) and verifies Modbus CRC-16 before resolving futures.
   - **Modbus `0x06` Write-Ack Confirmation (`DeviceWriter`, Issue #105)**: Waits up to `ack_timeout` (default `2.0 s`) for the 8-byte Modbus `0x06` echo (or rejects on 5-byte `0x86` exception / invalid CRC) across both shared `DeviceConnection` and standalone plain/encrypted writes, preventing premature disconnects.
5. **Wave 5 — Static Register Caching, HA-Native Recognizer, Strict Modbus & Crypto Hardening**
   - **Static Register Session Caching (`BluettiDevice`, `DeviceReader`)**: Splits `STATIC_FIELD_NAMES` (`DEVICE_TYPE`, `DEVICE_SN`, `VER_ARM`, `VER_DSP`, `VER_BMS`, `WIFI_NAME`) from dynamic polling blocks with a configurable 24-hour TTL (`static_cache_ttl_seconds = 86400.0`), explicit `invalidate_static_cache()`, and offline safety (never serves stale cache when dynamic reads fail).
   - **HA-Native `recognize_device()`**: Accepts `ble_device_provider` and `max_attempts`, reuses a single `DeviceConnection` across `DEVICE_TYPE` + `DEVICE_SN` reads, and guarantees disconnect in `finally:`.
   - **Strict Modbus Response Validation**: Validates slave address, function code, `ReadableRegisters` byte count (`2 * quantity`), and `WriteableRegister` echoed address/value; cleanly discards stale/mismatched frames before resolving futures.
   - **Crypto & Log Hygiene Hardening**: Removes plaintext AES key/IV hex logging from `encryption.py`, returns `bool` from `Message.verify_checksum()` (dropping corrupt handshake frames), safely handles empty/unknown `MessageType`, and supports variable-length/DER ECDSA signatures (`raw_ecdsa_to_der()`).
   - **`OneWaySwitchField`**: Adds momentary write-only action field (`get_one_way_switch_fields()`) for Home Assistant `ButtonEntity` support.
6. **GATT `WRITE_UUID` Verification, Fast-Abort & Cache Invalidation Fix (PR #12, `d774bd0`, tag `0.1.9`)**
   - Verifies both `NOTIFY_UUID` and `WRITE_UUID` exist on connect (calling `client.clear_cache()` + retrying with `use_services_cache=False` when missing).
   - `DeviceReader._async_send_command()` logs concrete exception types/messages and re-raises `BleakError`/`BleakCharacteristicNotFoundError` to abort immediately instead of looping through fallback individual reads on a broken GATT session.
   - `DeviceReader` and `DeviceWriter` call `connection.invalidate_services_cache()` on GATT errors / write timeouts so the next reconnect bypasses stale cached services.
7. **Wave 6a — `EL10` Upper SOC Charging Limit Preset Select (PR #13, `5efaf03`)**
   - 5-state live Bluetti app diff (`80/85/90/95/100%`) confirmed `BATTERY_SOC_RANGE_END` lives at register `2083` (`limit << 8`, `EL10SocMaxLevel`: `PCT80`..`PCT100`) and verified encrypted Modbus `0x06` write-ack on `EL10`.
   - Removed unused `2022`/`2023` fields from `EL10`, added enum-instance support for `SelectField` in `BluettiDevice.build_write_command()`, and added `tests/devices/el10_test.py`.
8. **Wave 6b — `EL30V2` Hardware-Verified Profile Upgrade (PR #14, `dad19b5`)**
   - Live-probed `1,310` registers on `EL30V2` (grid-on & grid-off diff): fixed `TIME_REMAINING (104)` (`1 / Decimal(60)`), replaced grid-mirroring `1511` with `AC_OUTPUT_VOLTAGE (1431)`, added `POWER_GENERATION (154)`, PV/AC telemetry (`1213/1214/1300/1315/1500`), `BATTERY_SOH (6006)`, `VER_BMS (6175)`, `WIFI_NAME (12002)`, write-verified `NumberField` `2022`/`2023` & `SelectField(DisplayMode)` `2067` (~30 ms write-ack), and added `tests/devices/el30v2_test.py`.
9. **Wave 6c — `AC180P` Hardware-Verified Profile Upgrade (PR #15, `25102e2`)**
   - Live-probed `674` registers across 16 ranges on `AC180P`: added `VER_ARM (1114)` & `VER_DSP (1117)`, upgraded `CTRL_ECO_MIN_POWER_DC (2016, 5–10 W)` & `CTRL_ECO_MIN_POWER_AC (2019, 15–30 W)` to writable `NumberField` sliders, added `CTRL_DISPLAY_TIMEOUT (2067, DisplayMode)` (4/4 states verified + write-ack), `CTRL_GRID_STABILIZING (2225)` (1:1 diff + write-ack), and new `FieldName.CTRL_SYSTEM_SWITCH_RECOVERY (2226)` (1:1 diff + `1→0→1` write-ack & 2.5 s settle without app PIN); removed unused `2022`/`2023` TODOs; expanded `tests/devices/ac180p_test.py`.
10. **Wave 6d — `EL10` Hardware-Verified Profile Upgrade (`feat/wave6d-el10-profile-upgrade`)**
    - Live-probed `585` registers on encrypted `EL10`: added `VER_ARM (1114)` & `VER_DSP (1117)`, upgraded `CTRL_ECO_MIN_POWER_DC (2016, 5–10 W)` & `CTRL_ECO_MIN_POWER_AC (2019, 15–30 W)` to `NumberField` sliders, added `EL10Dc5521Voltage` (`2085`), `CTRL_GRID_STABILIZING (2225)`, `CTRL_SYSTEM_SWITCH_RECOVERY (2226)`, and `EL10DcInputSource` (`2269`); documented grid protection thresholds `2258..2265` without polling; expanded `tests/devices/el10_test.py`.
11. **Upstream `0.2.0` Context (PR #94)**
   - Upstream `@Patrick762` continues iterating on `0.2.0` (`importer.py` + `bluetti-registers`). This fork maintains a stable, backward-compatible `0.1.x` line for production Home Assistant use while keeping `mzpwr_scan_and_cli_improvements` open for upstream PR #53.
