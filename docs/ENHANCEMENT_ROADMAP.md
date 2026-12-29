# Technical Debt, Known Bugs & Enhancement Roadmap

> **Last Updated:** 2026-12-29 (`mzpwr/bluetti-bt-lib` `main` @ `66c0754`, `mzpwr/hassio-bluetti-bt` `main` @ `1d7697a`)

This document tracks what has already been completed in `mzpwr/bluetti-bt-lib` (and companion HA fork `mzpwr/hassio-bluetti-bt`), what defects remain open, and the prioritized roadmap for upcoming waves.

---

## 1. Completed Milestones (Done ✅)

| Area | Item | Where Implemented |
|------|------|-------------------|
| **BLE & Encryption Reliability** | Move `encryption.reset()` & `encrypted_buffer.clear()` into `finally:` (Issue #114) | Wave 1 (`2c6be97`) |
| **BLE & Encryption Reliability** | Clear `unsecure_aes_key` & `unsecure_aes_iv` in `BluettiEncryption.reset()` (PR #98) | Wave 1 (`2c6be97`) |
| **BLE & Encryption Reliability** | Handle in-band encrypted `CHALLENGE` / `CHALLENGE_ACCEPTED` (PR #99) | Wave 1 (`2c6be97`) |
| **BLE & Encryption Reliability** | Guard `notify_future.done()` (PR #78) & catch `BleakError` on handshake writes (PR #81) | Wave 1 (`2c6be97`) |
| **BLE & Encryption Reliability** | Replace `except BaseException:` with `except Exception:` and fix mutable default args (`asyncio.Lock()`, etc.) | Wave 1–3 |
| **BLE & Encryption Reliability** | Event-driven ECDH handshake wait (`asyncio.Event` instead of `sleep(5)`) | Wave 3 (`7161402`) |
| **BLE & Encryption Reliability** | Fix `DeviceReader` pack-selector loop variable bug (`pack_selector`) | Wave 3 (`7161402`) |
| **HA Native Bluetooth** | Add `ble_device_provider` & `max_attempts` to `DeviceConnection` (eliminating raw `BleakScanner` scans on HA `hci0` that conflicted with `habluetooth`/`ef_ble`) + synchronous disconnect when `keep_alive_seconds <= 0` | PR #5 (`2aedfca`) |
| **Block A — BLE Performance & Hardening** | Register block coalescing (`MAX_REGISTER_GAP=8`, `MAX_REGISTER_QUANTITY=40`, automatic per-field Modbus exception fallback, Issue #68); stale GATT service cache recovery (`use_services_cache=False` single retry, Issue #111); multi-packet Modbus RTU reassembly & CRC-16 validation; `BleakClientMock` `+5` header fix | PR #7 (`66c0754`) |
| **Shared Connection & Encrypted Writes** | Unified `DeviceConnection` + encrypted `DeviceWriter` + `DeviceWriterConfig` export | Wave 3 + PR #3 |
| **Protocol & Field Types** | Configurable Modbus `slave_address` (PR #66), `IntField` (PR #88), `SignedDecimalField` (PR #104), `NumberField` + `WorkingMode` (PR #61), `DecimalField(offset=...)` (PR #108) | Wave 2 (`8ec8bb0`) |
| **Validated Devices & Controls** | `AC60`/`AC60P` voltage fix, charging mode, telemetry, ECO, BMS, `TIME_REMAINING`; `AC180P` PV/AC/ECO/BMS/SOH/temp/`TIME_REMAINING`; `Handsfree 1` full telemetry/controls + `"H1"` alias | PRs #2, #3, #4 |
| **Upstream Device Additions** | `AC500` 10× fix (#75), `AC50B` DC input (#101), `AC50P` (#110), `AP300` (#61), `CHARGER2` (#104), `EL300` (#96), `EP760` (#88), `FP` (#106) | Wave 4 (`13b6a43`) |
| **CLI & Packaging** | `bluetti-write` `-e` `store_true` & `-v 0` fixes; `setup.py` fallback version `"0.1.9"` | `2d4dff4` |
| **Home Assistant Integration Fork** | Synced `mzpwr/hassio-bluetti-bt` with upstream `a181c1d`, merged shared BLE semaphore, native `habluetooth` `ble_device_provider`, encrypted switch/select controls, 4-section UI grouping, `DeviceInfo.name` fixes, `Handsfree 1` config flow fix, `en.json`/`de.json` translations, and Block A bump (`66c0754`) | `mzpwr/hassio-bluetti-bt` PRs #1–#5 (`1d7697a`) |

---

## 2. Remaining Confirmed Bugs & Technical Debt

| # | Severity | Location | Issue |
|---|----------|----------|-------|
| 1 | **Medium** | `bluetti_bt_lib/bluetooth/device_writer.py` | **Write acknowledgment wait (Issue #105):** does not wait for the Modbus `0x06` echo response before finishing; relies on a fixed sleep in callers. |
| 2 | **Medium** | `bluetti_bt_lib/devices/ac300.py#L22` | `AC300` defines `POWER_GENERATION` on register `43`, colliding with `BaseDeviceV1`'s `BATTERY_SOC` (`43`) (`POWER_GENERATION` is reg `41` in `bluetti_mqtt`). |
| 3 | **Medium** | `bluetti_bt_lib/scripts/bluetti_parse.py#L36,L47` | **Off-by-1 register offset:** `readall` starts at register `0`, but `bluetti-parse` calls `device.parse(1, ...)`; also lacks `device is None` and `pack_*` guards. |
| 4 | **Low** | `bluetti_bt_lib/scripts/bluetti_readall.py#L64` | `export_hexdump_file` iterates `range(0, 20, 2)` on 40-char hex strings, truncating every 10-register block in `.txt` hexdumps in half. |
| 5 | **Low** | `bluetti_bt_lib/utils/bleak_client_mock.py` | `write_gatt_char` ignores `RegisterAction.WRITE` (read response buffer & header fixed in PR #7). |
| 6 | **Low** | `.github/workflows/test.yml` & `setup.py` | CI triggers on `push` only (missing `pull_request`); packaging still uses `setup.py` instead of `pyproject.toml`. |
| 7 | **Low** | `bluetti_bt_lib/devices/*.py` (`TIME_REMAINING`) | `1 / Decimal(60)` yields repeating decimal strings (e.g. `18.05000000000000000000000000`) in raw HA entity states; cosmetic quantization to 2 decimal places is optional. |

---

## 3. Prioritized Enhancement Roadmap (Next Waves)

### Block A — BLE Performance & Transport Hardening (`bluetti-bt-lib`) — Core Done ✅
- ✅ **Register Block Coalescing (`BluettiDevice`, Issue #68)** — merged in PR #7 (`66c0754`), live-verified on Cherkasy HA (~3–4 s per device).
- ✅ **Stale GATT Service Cache Recovery (Issue #111)** — merged in PR #7 (`66c0754`).
- ✅ **Modbus Multi-Packet Reassembly & CRC-16 Validation** — merged in PR #7 (`66c0754`).
- ⬜ *(Optional)* **Write-Ack Confirmation (Issue #105)** — await Modbus `0x06` write echo response in `DeviceWriter` when subscribed to notifications.

### Block B — Home Assistant Integration & Reliability (`mzpwr/hassio-bluetti-bt`)
1. ✅ **Version-controlled fork synced with upstream + live enhancements** (PRs #1–#5 merged into `mzpwr/hassio-bluetti-bt` `main`).
2. **Add `number.py` Platform for `NumberField`**
   - Expose writeable numeric controls (`NumberField` from `AP300` / future ECO min power & SOC range controls) as native Home Assistant `NumberEntity` sliders.
3. **HA BLE Concurrency & Retry Tuning (optional / when scaling to 4–5+ Bluetti devices)**
   - Expose or tune `MAX_CONCURRENT_BLE_CONNECTIONS` and `max_attempts` via integration options if needed on BT 4.0 dongles (`CSR8510 A10`) alongside persistent `ef_ble`.
4. *(Optional)* **HA Housekeeping**
   - Clean up unused `ef_ble` empty config entry (`Delta 2 Max`) or offline `remote_homeassistant` startup delay (user-approved only).

### Block C — CLI, Tooling, Packaging & CI Polish (`bluetti-bt-lib`)
1. Fix `bluetti-parse` off-by-1 & null/pack guards, `bluetti-readall` hexdump truncation, `bluetti-scan` clean exit, `AC300` register 43 collision, and `bleak_client_mock.py` write support.
2. Migrate packaging to `pyproject.toml` and trigger `.github/workflows/test.yml` on `pull_request` as well as `push` (plus optional `ruff`/`black` check).

### Future Hardware / Device Waves (Deferred per User Priority)
- **Elite 10 (`EL10`) & Elite 30 V2 (`EL30V2`) HA enablement** (after Block A GATT cache recovery is in place).
- **AC60 + B80P external battery pack support** (IoT V2 `get_pack_selector()` validation at register `7000` + pack telemetry).
- **EP600 signed grid export** (Issue #74, applying `IntField` like `EP760`).

---

## 4. Guide for Hardware Register Discovery & Contributions

1. **Identify protocol & encryption:** `bluetti-detect <MAC>`
2. **Capture baseline & single-variable state dumps:** run `bluetti-readall -m <MAC> -v <1|2> [-e]` before and after toggling one setting at a time.
3. **Diff register blocks** word-by-word to prove a 1:1 mapping — never assume register addresses match other models without live hardware verification.
4. **Verify read & write** on physical hardware and restore original device settings.
5. **Document & test:**
   - Keep canonical register/enum verification notes in the device module docstring.
   - Add unit tests under `tests/devices/<model>_test.py` and run all 6 CI unittest suites.
   - Always work on feature branches and submit Pull Requests (never push directly to `main`); clean up temporary `bluetti_data.*.json` dumps before committing.
