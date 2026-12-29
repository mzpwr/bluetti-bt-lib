# Unified Technical Debt, Known Bugs & Enhancement Roadmap

> **Last Updated:** 2026-12-29  
> **Core Library Fork:** [`mzpwr/bluetti-bt-lib`](https://github.com/mzpwr/bluetti-bt-lib) (`main` @ `fb960f8`, 163/163 unit tests)  
> **HA Integration Fork:** [`mzpwr/hassio-bluetti-bt`](https://github.com/mzpwr/hassio-bluetti-bt) (`main` @ `20fac49`, open PR #7 @ `47bd445`)  
> **Upstream Audited:** `Patrick762/bluetti-bt-lib` (`0e11a80`, 26 open PRs, 60 public forks) · `Patrick762/hassio-bluetti-bt` (`a181c1d`, 9 open PRs, 93 public forks) · `Patrick762/bluetti-registers` (`a0e6ff6`)

This document is the single unified roadmap for both `mzpwr/bluetti-bt-lib` and `mzpwr/hassio-bluetti-bt`. It tracks completed milestones, confirmed defects across both repositories, upstream and public-fork ecosystem intelligence, a 5-device hardware capability matrix, prioritized future waves/phases, and the live hardware register discovery workflow.

---

## 1. Completed Milestones (Done ✅)

| Area | Item | Where Implemented |
|------|------|-------------------|
| **BLE & Encryption Reliability** | Move `encryption.reset()` & `encrypted_buffer.clear()` into `finally:` (Issue #114) | Wave 1 (`2c6be97`) |
| **BLE & Encryption Reliability** | Clear `unsecure_aes_key` & `unsecure_aes_iv` in `BluettiEncryption.reset()` (PR #98) | Wave 1 (`2c6be97`) |
| **BLE & Encryption Reliability** | Handle in-band encrypted `CHALLENGE` / `CHALLENGE_ACCEPTED` (PR #99) | Wave 1 (`2c6be97`) |
| **BLE & Encryption Reliability** | Guard `notify_future.done()` (PR #78) & catch `BleakError` on handshake writes (PR #81) | Wave 1 (`2c6be97`) |
| **BLE & Encryption Reliability** | Replace `except BaseException:` with `except Exception:` and fix mutable default args (`asyncio.Lock()`, etc.) | Waves 1–3 |
| **BLE & Encryption Reliability** | Event-driven ECDH handshake wait (`asyncio.Event` instead of `sleep(5)`) | Wave 3 (`7161402`) |
| **BLE & Encryption Reliability** | Fix `DeviceReader` pack-selector loop variable bug (`pack_selector`) | Wave 3 (`7161402`) |
| **HA Native Bluetooth** | Add `ble_device_provider` & `max_attempts` to `DeviceConnection` (eliminating raw `BleakScanner` scans on HA `hci0` that conflicted with `habluetooth`/`ef_ble`) + synchronous disconnect when `keep_alive_seconds <= 0` | PR #5 (`2aedfca`) |
| **Block A — BLE Performance & Hardening** | Register block coalescing (`MAX_REGISTER_GAP=8`, `MAX_REGISTER_QUANTITY=40`, automatic per-field Modbus exception fallback, Issue #68); stale GATT service cache recovery (`use_services_cache=False` single retry, Issue #111); multi-packet Modbus RTU reassembly & CRC-16 validation; Modbus `0x06` write-ack confirmation (`DeviceWriterConfig.ack_timeout=2.0`, Issue #105, live-verified ~45–106 ms); `BleakClientMock` `+5` header & `RegisterAction.WRITE` support | PR #7 (`66c0754`) + PR #9 (`fb960f8`) |
| **Shared Connection & Encrypted Writes** | Unified `DeviceConnection` + encrypted `DeviceWriter` + `DeviceWriterConfig` export | Wave 3 + PR #3 |
| **Protocol & Field Types** | Configurable Modbus `slave_address` (PR #66), `IntField` (PR #88), `SignedDecimalField` (PR #104), `NumberField` + `WorkingMode` (PR #61), `DecimalField(offset=...)` (PR #108) | Wave 2 (`8ec8bb0`) |
| **Validated Owned Devices & Controls** | `AC60`/`AC60P` voltage fix, charging mode, telemetry, ECO, BMS, `TIME_REMAINING`; `AC180P` PV/AC/ECO/BMS/SOH/temp/`TIME_REMAINING`; `Handsfree 1` full telemetry/encrypted controls + `"H1"` alias | PRs #2, #3, #4 |
| **Upstream Device Additions** | `AC500` 10× fix (#75), `AC50B` DC input (#101), `AC50P` (#110), `AP300` (#61), `CHARGER2` (#104), `EL300` (#96), `EP760` (#88), `FP` (#106) | Wave 4 (`13b6a43`) |
| **CLI & Packaging** | `bluetti-write` `-e` `store_true` & `-v 0` fixes; `setup.py` fallback version `"0.1.9"` | `2d4dff4` |
| **Home Assistant Integration Fork** | Synced `mzpwr/hassio-bluetti-bt` with upstream `a181c1d`; merged shared BLE semaphore, native `habluetooth` `ble_device_provider`, encrypted switch/select controls, 4-section UI grouping, `DeviceInfo.name` fixes, `Handsfree 1` config flow fix, valid `>= 3`-char Bluetooth manifest matchers, `en.json`/`de.json` translations, Block A bump (`66c0754`), and PR #7 write-ack bump (`fb960f8`) + removal of 0.5 s pre-disconnect sleep | `mzpwr/hassio-bluetti-bt` PRs #1–#6 (`20fac49`) + PR #7 (`47bd445`) |

---

## 2. Confirmed Remaining Bugs & Technical Debt

### 2.1 `mzpwr/bluetti-bt-lib`

| # | Severity | Location | Issue |
|---|----------|----------|-------|
| 1 | **Medium** | `bluetti_bt_lib/devices/ac300.py#L22` | `AC300` defines `POWER_GENERATION` on register `43`, colliding with `BaseDeviceV1`'s `BATTERY_SOC` (`43`) (`POWER_GENERATION` is reg `41` in `bluetti_mqtt`; confirmed in `bisonbet/bluetti-bt-lib`). |
| 2 | **Medium** | `bluetti_bt_lib/devices/el10.py` & `el30v2.py` | Community forks (`sidieje`, `nlimper`) report register `1511` mirrors grid input on V2 portables (`EL10`/`EL30V2`/`EL200V2`), while true `AC_OUTPUT_VOLTAGE` is at `1431`; needs live verification on `EL10` and `EL30V2`. Also `EL30V2` uses imprecise `DecimalField(TIME_REMAINING, 104, 4, 167)` instead of `1 / Decimal(60)`. |
| 3 | **Medium** | `bluetti_bt_lib/scripts/bluetti_parse.py#L36,L47` | **Off-by-1 register offset:** `readall` starts at register `0`, but `bluetti-parse` calls `device.parse(1, ...)`; also lacks `device is None` and `pack_*` guards. |
| 4 | **Low** | `bluetti_bt_lib/scripts/bluetti_readall.py#L64` | `export_hexdump_file` iterates `range(0, 20, 2)` on 40-char hex strings, truncating every 10-register block in `.txt` hexdumps in half. |
| 5 | **Low** | `bluetti_bt_lib/bluetooth/encryption.py` | Audit `DEBUG` log statements to guarantee zero AES/ECDH key material is ever logged (`nlimper`); handle unknown `MessageType` bytes and variable-length ECDSA `r`/`s` signatures (`cinderblock`). |
| 6 | **Low** | `.github/workflows/test.yml` & `setup.py` | CI triggers on `push` only (missing `pull_request`); packaging still uses `setup.py` instead of PEP 621 `pyproject.toml`. |
| 7 | **Low** | `bluetti_bt_lib/devices/*.py` (`TIME_REMAINING`) | `1 / Decimal(60)` yields repeating decimal strings (e.g. `18.05000000000000000000000000`) in raw HA entity states; optional quantization to 2 decimal places. |

### 2.2 `mzpwr/hassio-bluetti-bt`

| # | Severity | Location | Issue |
|---|----------|----------|-------|
| 1 | **High** | `custom_components/bluetti_bt/coordinator.py` & `OptionalDeviceConfig.py` | **Dead `max_retries` option:** `max_retries` (default `5`) is configurable in HA Options UI but never passed to `DeviceConnection(..., max_attempts=...)`, so every device silently retries `10` times — contributing to `CSR8510 A10` USB resets when a weak device (`EL10` @ `-82 dBm`) times out. |
| 2 | **High** | `custom_components/bluetti_bt/__init__.py` & `config_flow.py` | **Missing `async_unload_entry` & options update listener:** Reloading/disabling an entry cannot cleanly disconnect BLE clients, and changing polling options requires a full HA restart. |
| 3 | **High** | `custom_components/bluetti_bt/config_flow.py#L40` | `recognize_device()` does not pass `ble_device_provider` or use `ble_semaphore`, falling back to raw `BleakClient(address)` / `BleakScanner` — breaking ESPHome Bluetooth proxy onboarding and risking `ef_ble` contention. |
| 4 | **Medium** | `custom_components/bluetti_bt/switch.py` & `select.py` | Creates a fresh `DeviceConnection` per write instead of reusing `coordinator._connection`, still sleeps `await asyncio.sleep(5)` before refresh despite PR #9's 45–106 ms write-ack confirmation, and uses deprecated `async_timeout` instead of stdlib `asyncio.timeout`. |
| 5 | **Medium** | `sensor.py`, `binary_sensor.py`, `switch.py`, `select.py` | **Double `async_write_ha_state()` per poll:** `_set_available()` calls `async_write_ha_state()` right before updating the new value and calling `async_write_ha_state()` a second time. |
| 6 | **Medium** | `custom_components/bluetti_bt/coordinator.py` | No unreachable-device failure backoff/cooldown and logs repeated poll failures on every cycle instead of edge-triggered failure/recovery logging. |
| 7 | **Low** | `translations/en.json`, `types/Field*.py`, `sensor.py` | `en.json#L45` contains German `"AC Output eingeschaltet"`; `b_c` missing from `en.json`; `FieldCategory.py` missing `CTRL_LED_MODE`, `BATTERY_SOC_RANGE_START/END`, `CTRL_WORKING_MODE`, `CTRL_CHARGE_FROM_GRID`, `WIFI_NAME`; `FieldDeviceClass`/`FieldStateClass` missing `PV_S3_*`, `TOTAL_*`, `HOUSE_LOAD_POWER`, `B_*` (PR #253); pack `DeviceInfo` missing `via_device=(DOMAIN, config.address)`. |

---

## 3. Ecosystem Audit Summary (Upstream PRs, `bluetti-registers` & 153 Public Forks)

Both upstream `main` branches have had **zero new commits** since `2026-08-30` (`bluetti-bt-lib`) and `2026-11-08` (`hassio-bluetti-bt`). Active work has moved into new upstream PRs and several community forks:

### 3.1 New Upstream PRs & Issues (Candidates to Cherry-Pick or Adapt)

| Repo | PR / Issue | Author | Summary | Priority for `mzpwr` |
|------|------------|--------|---------|----------------------|
| `hassio-bluetti-bt` | **PR #234** | `@happytechca` | **`number.py` platform** for `NumberField` sliders + `soc_range_start < soc_range_end` validation | **High** |
| `hassio-bluetti-bt` | **PR #264** | `@Punkoivan` | Bluetooth discovery via `{ "manufacturer_id": 19522, "connectable": true }` (`0x4C42` = `"BL"`) for passive scanners / BT proxies | **High** |
| `hassio-bluetti-bt` | **PR #277** | `@geoffwatts` | Manual device setup fallback in `config_flow.py` when `recognize_device()` fails (created for `EL10` over ESPHome BT proxies) | **High** |
| `hassio-bluetti-bt` | **PR #253** | `@mikwhe` | Missing device/state classes & translations for `EP760` / new `FieldName`s | **Medium** |
| `hassio-bluetti-bt` | **PR #273** | `@matteobombardi` | `AC200M + B230` pack setup pattern (reference for `AC60 + B80P`) | **Medium** |
| `hassio-bluetti-bt` | **PR #263** | `@wolph` | `Handsfree 2` detection & name sanitization | **Low–Med** |
| `bluetti-bt-lib` | **PR #116** | `@ouaibe` | Clean standalone `E200V2` device (split from #49) | **Low–Med** |
| `bluetti-bt-lib` | **PR #119** | `@RRAlex` | Add `AC_INPUT_FREQUENCY (1300)` to `EL100V2` | **Low** |
| `bluetti-bt-lib` | **PR #120** | `@mikwhe` | `EP760` register alignment (supersedes #88) | **Low** |
| `bluetti-bt-lib` | **Issue #121** | Community | `AC2P`: add `CTRL_CHARGING_MODE (2020)` | **Low** |
| `bluetti-bt-lib` | **PR #118** | `@ouaibe` | Optional persistent connection in `DeviceReader` | **Superseded** (`DeviceConnection` + `keep_alive_seconds` already implemented) |

### 3.2 Standout Innovations from Active Public Forks

| Fork | Key Ideas / Findings Beyond Current `mzpwr` Repos |
|------|---------------------------------------------------|
| **`sidieje/bluetti-bt-lib` (+308) & `sidieje/hassio-bluetti-bt` (+202)** | • **Static register session caching** (`DEVICE_TYPE`, `DEVICE_SN`, `VER_BMS`, `WIFI_NAME` read once per session — saves ~2 Modbus round-trips/poll).<br>• **Rich `EL30V2` profile** (`1315`, `1431`, `2008`, `2067`, `6175`, `NumberField` ECO/SOC sliders) & `EL10` `1431` vs `1511` AC output finding.<br>• **`OneWaySwitchField` + `button.py`** (for momentary commands like `CTRL_POWER_OFF`).<br>• **`pack_slots.py`** (auto-enable occupied pack slots, disable empty ones).<br>• **`HACS.yml` + `hassfest_validation.yml`** CI workflows.<br>• Confirms IoT V2 pack selector (`7000`) is still unverified across the entire community. |
| **`wannessels/bluetti-bt-lib` (+16) & `wannessels/hassio-bluetti-bt` (+12)** | • **Live HA options reload without restart** (`async_unload_entry` + options update listener).<br>• Live-verified `EL30V2` display timeout (`2067`) & SOC range (`2022`/`2023`), and proved `WorkingMode (2005)` does **not** hold on `EL30V2`. |
| **`nlimper/bluetti-bt-lib` (+27)** | • **Strict Modbus response validation** (match register/length, discard stale replies, clean abort on timeout) + **no key material in logs**.<br>• Verified V2 register candidates on `EL200V2`: `BATTERY_CHARGING_STATUS (103)`, `CHARGE/DISCHARGE_TIME_REMAINING (104/105)`, 32-bit lifetime energy counters (`150` DC out, `152` AC out, `154` PV, `156` AC in, `167` battery discharge @ 0.01 kWh), `AC_OUTPUT_VOLTAGE/CURRENT (1431/1432)`, `CTRL_GRID_CHARGE (2008)`. |
| **`GuiPoM/bluetti-bt-lib` (+15) & `GuiPoM/hassio-bluetti-bt` (+17)** | • Route `recognize_device()` and BLE connections through HA Bluetooth / ESPHome proxies; delayed GATT discovery handling. |
| **`cinderblock/bluetti-bt-lib` (+16)** | • Unknown encryption `MessageType` safety, variable-length ECDSA `r`/`s` signature parsing, `verify_checksum()` boolean return, grid max input current (`2272`). |
| **`spencer012/hassio-bluetti-bt`** | • Edge-triggered poll failure logging (report once on failure / once on recovery). |
| **`bisonbet/bluetti-bt-lib`** | • Confirmed `AC300` register `43 → 41` `POWER_GENERATION` fix. |
| **`Patrick762/bluetti-registers`** | • Standard `bt2` table highlights `1512` (`ac_1_o_c`), `1510`/`1313` (phase power), and `6101` (`b_type` BMS pack type) as probe candidates. |

---

## 4. Hardware Capability Gap Matrix — Owned Bluetti Devices

> **Hardware Validation Policy:** Never assume register addresses match another model without live hardware verification (`bluetti-readall` diffs + live read/write verification). Below distinguishes **Already Live-Validated**, **Community-Verified on This Exact Model**, and **Candidate Registers to Probe**.

| Device | Currently Live-Validated in `mzpwr` | High-Value Additions to Probe & Enable | Hardware Notes & Cautions |
|--------|-------------------------------------|----------------------------------------|---------------------------|
| **`EL30V2`** *(Encrypted)* | **16 fields:** SOC, imprecise `TIME_REMAINING (104, 4, 167)`, DC/AC in/out power, `AC_INPUT_VOLTAGE (1314)`, AC/DC/ECO/Charging Mode/Power Lifting controls. | **Community-verified on `EL30V2` (`wannessels`/`sidieje`):**<br>• Fix `TIME_REMAINING` (`1 / Decimal(60)`).<br>• `AC_INPUT_CURRENT (1315)`, **`AC_OUTPUT_VOLTAGE (1431)`**, `CTRL_GRID_CHARGE_ON (2008)`, `CTRL_DISPLAY_TIMEOUT (2067)`, `VER_BMS (6175)`.<br>• `NumberField` sliders: `BATTERY_SOC_RANGE_START/END (2022/2023)` (5–100%), `CTRL_ECO_MIN_POWER_DC (2016)` (5–20 W), `CTRL_ECO_MIN_POWER_AC (2019)` (10–40 W).<br>**Candidates to probe:**<br>• `DC_INPUT_VOLTAGE/CURRENT (1213/1214)`, `AC_INPUT_FREQUENCY (1300)`, `AC_OUTPUT_FREQUENCY (1500)`, `AC_OUTPUT_CURRENT (1432/1512)`, `POWER_GENERATION (154)` + energy counters (`150/152/156/167`), `BATTERY_SOH (6006)`, `BATTERY_TEMPERATURE (6007)`, `BATTERY_CHARGING_STATUS (103)`, `CTRL_POWER_OFF (2013)`, `WIFI_NAME (12002)`, Max AC Grid Current (`2272`/app setting). | **Do NOT add `WorkingMode (2005)`** — confirmed invalid on `EL30V2`.<br>**Verify `1431` vs `1511`** on live hardware under load and grid pass-through. |
| **`AC60` + `B80P`** *(Plain)* | **24 fields:** SOC, Time Remaining, DC/AC power, PV V/A, AC in Hz/V/A, AC out Hz/V, full AC/DC/ECO/Charging Mode/Power Lifting controls, `BATTERY_SOH`, `VER_BMS`. | **Flagship feature — `B80P` Expansion Battery Pack Support:**<br>• Live-diff `6000–7500` with `B80P` connected vs detached to confirm IoT V2 pack selector (`7000`?) and unlock `PACK_BATTERY_SOC`, `PACK_VOLTAGE`, `PACK_SOH`, `PACK_TEMPERATURE`, `PACK_SN`, `PACK_TYPE`, `PACK_CELL_VOLTAGES`, `PACK_VER_BMS` (`max_packs=2`).<br>**Candidates to probe on `AC60`:**<br>• `POWER_GENERATION (154)` + lifetime energy counters (`150/152/156/167`).<br>• `CTRL_DISPLAY_TIMEOUT (2067)`, `CTRL_POWER_OFF (2013)` button, `BATTERY_SOC_RANGE_START/END (2022/2023)`, `CTRL_GRID_STABILIZING` / `CTRL_UPS_MODE (2005)` / `CTRL_GRID_CHARGE (2008)`.<br>• `CTRL_ECO_MIN_POWER_DC/AC (2016/2019)` writability (`NumberField`).<br>• `AC_OUTPUT_CURRENT (1512/1432)`, `BATTERY_CHARGING_STATUS (103)`, `B_TYPE (6101)`, `VER_ARM`/`VER_DSP`, wireless pad / DC output sub-telemetry. | `BATTERY_TEMPERATURE (6007)` already confirmed `0` on standalone `AC60`; check if pack block exposes `B80P` temperature separately. Mirror validated `AC60` changes to `AC60P`. |
| **`AC180P`** *(Plain)* | **25 fields:** Same as `AC60` + `BATTERY_TEMPERATURE (6007)`. | **High-value probes:**<br>• **`BATTERY_SOC_RANGE_START/END (2022/2023)` as `NumberField(5..100)`** (already TODO in `ac180p.py`, used in `sidieje`; test after setting limits in Bluetti app).<br>• **`CTRL_GRID_STABILIZING`** (Grid Enhancement Mode in Bluetti app), `CTRL_DISPLAY_TIMEOUT (2067)`, `CTRL_POWER_OFF (2013)` button, `CTRL_UPS_MODE (2005)` / `CTRL_GRID_CHARGE (2008)`.<br>• `POWER_GENERATION (154)` + lifetime energy counters (`150/152/156/167`), `AC_OUTPUT_CURRENT (1512/1432)`, `BATTERY_CHARGING_STATUS (103)`, `CTRL_ECO_MIN_POWER_DC/AC (2016/2019)` writability, `VER_ARM`/`VER_DSP`. | No dedicated expansion-pack comm bus (expansion batteries connect via DC charging port). |
| **`EL10`** *(Encrypted)* | **28 fields:** SOC, Time Remaining, `POWER_GENERATION (154)`, PV/AC in/out, `CTRL_LED_MODE (2007)` (OFF/COLD/WARM/SOS), full AC/DC/ECO controls (writable ECO min power `UIntField`), Charging Mode, Power Lifting, SOC range `2022/2023`, `CTRL_DISPLAY_TIMEOUT (2067)`, `VER_BMS`. | **Immediate upgrades (once `number.py` lands):**<br>• Convert writable `CTRL_ECO_MIN_POWER_DC` (5–10 W), `CTRL_ECO_MIN_POWER_AC` (15–30 W), and `BATTERY_SOC_RANGE_START/END (2022/2023)` to `NumberField` sliders.<br>**Probes to run:**<br>• **Verify `AC_OUTPUT_VOLTAGE` (`1431` vs `1511`)** (`sidieje` reports `1511` mirrors grid input on `EL10`) + `AC_OUTPUT_CURRENT (1432/1512)`.<br>• `BATTERY_SOH (6006)`, `BATTERY_TEMPERATURE (6007)`, `BATTERY_CHARGING_STATUS (103)`, `CTRL_GRID_CHARGE (2008)`, `CTRL_POWER_OFF (2013)`, lifetime energy counters (`150/152/156/167`). | On weak BLE links (`-82 dBm`), do not re-enable `EL10` until failure backoff + `max_retries` wiring (or ESPHome BT proxy / BT 5.x adapter) is in place. |
| **`Handsfree 1`** *(Encrypted)* | **26 fields:** SOC, Time Remaining (`104, 1`), `POWER_GENERATION (154)`, DC/AC in/out power, PV V/A, AC in Hz/V/A, AC out Hz/V, full encrypted AC/DC/ECO/Charging Mode/Power Lifting controls, `BATTERY_SOH`, `BATTERY_TEMPERATURE`, `VER_BMS`. | **Probes to run:**<br>• **Audit `TIME_REMAINING (104)` unit** (`0.1 h` vs `1 / Decimal(60)`) against the Bluetti app during active charge/discharge.<br>• `CTRL_DISPLAY_TIMEOUT (2067)`, `BATTERY_SOC_RANGE_START/END (2022/2023)`, `CTRL_ECO_MIN_POWER_DC/AC (2016/2019)` writability (`NumberField`), `CTRL_POWER_OFF (2013)`, `CTRL_GRID_CHARGE (2008)`.<br>• `AC_OUTPUT_CURRENT (1512/1432)`, `BATTERY_CHARGING_STATUS (103)`, lifetime energy counters (`150/152/156/167`), and check if USB-C / USB-A DC output breakdown is exposed. | Already far ahead of upstream & all public forks. |

---

## 5. Prioritized Enhancement Roadmap — `mzpwr/bluetti-bt-lib`

### Wave 5 — Polling Speed, Proxy Support & Protocol Hardening *(High Priority)*
1. **Static Register Session Caching** *(inspired by `sidieje`)*
   - Mark immutable registers (`DEVICE_TYPE`, `DEVICE_SN`, `VER_ARM`, `VER_DSP`, `VER_BMS`, `WIFI_NAME`) as static/cacheable in `DeviceReader` (read once on first successful poll, serve from cache thereafter, with explicit cache-invalidation method).
   - Cuts ~2 Modbus round-trips per poll (removing isolated `6175` and `110–119` reads on steady-state polls), reducing BLE air-time by ~20%.
2. **Inject `ble_device_provider` & `max_attempts` into `recognize_device()`** *(inspired by `GuiPoM`)*
   - Enables HA `config_flow.py` to use `bluetooth.async_ble_device_from_address()` instead of raw `BleakScanner` scans and unlocks ESPHome Bluetooth proxy onboarding.
3. **Strict Response Matching, Log Scrubbing & Crypto Hardening** *(inspired by `nlimper`, `cinderblock`)*
   - Validate Modbus response register/length match and discard stale/mismatched frames cleanly.
   - Audit `encryption.py` / `device_connection.py` to ensure zero AES/ECDH key material is logged.
   - Handle unknown encryption `MessageType` bytes without raising and accept variable-length ECDSA `r`/`s` signature layouts.
4. **Add `OneWaySwitchField` (Momentary Actions)** *(inspired by `sidieje`)*
   - Support momentary write-only actions like `CTRL_POWER_OFF (2013)` for HA `ButtonEntity` rendering.

### Wave 6 — Owned 5-Device Probes & Feature Parity *(High Priority)*
1. **`EL30V2` Full Profile Upgrade:** Live-probe and add community-verified registers (`1315`, `1431`, `2008`, `2067`, `6175`, `NumberField` ECO/SOC controls, `TIME_REMAINING` fix) plus candidate telemetry (`1213/1214`, `1300`, `1500`, `154`, `6006/6007`, `12002`).
2. **`AC60` + `B80P` IoT V2 Expansion Battery Pack Support:** Live-diff `6000–7500` with `B80P` connected vs detached; implement `BaseDeviceV2.get_pack_selector()`, `pack_slots` detection, and `AC60`/`AC60P` pack telemetry (`max_packs=2`).
3. **Cross-Model Parity Sweep (`AC180P`, `AC60`, `EL10`, `Handsfree 1`):** Upgrade writable ECO/SOC fields to `NumberField`, verify `EL10` `AC_OUTPUT_VOLTAGE` (`1431` vs `1511`) and `Handsfree 1` `TIME_REMAINING` scaling, and probe `POWER_GENERATION`/energy counters, `CTRL_DISPLAY_TIMEOUT`, `CTRL_GRID_STABILIZING`/`CTRL_GRID_CHARGE`, `CTRL_POWER_OFF`, `AC_OUTPUT_CURRENT`, `BATTERY_CHARGING_STATUS`, and `EL10` SOH/temp.

### Wave 7 — Community Sync, Bugfixes, CLI & Packaging Polish *(Medium–Low Priority)*
1. **Confirmed Bugfixes:** `AC300` register `43 → 41` collision; `bluetti-parse` off-by-1 & null/pack guards; `bluetti-readall` hexdump truncation (`range(0, 40, 2)`); `bluetti-scan` clean exit; optional `TIME_REMAINING` 2-decimal quantization.
2. **Selective Upstream PRs:** `E200V2` (PR #116), `EL100V2` `AC_INPUT_FREQUENCY` (PR #119), `AC2P` `CTRL_CHARGING_MODE` (Issue #121), `Handsfree 2` (PR #263 companion), `EP600` signed `IntField` (Issue #74), and `EP760` PR #120 diff review.
3. **Modern Packaging & CI:** Migrate `setup.py` → PEP 621 `pyproject.toml`; trigger `.github/workflows/test.yml` on `pull_request` + `push` and add `ruff` lint check.

---

## 6. Prioritized Enhancement Roadmap — `mzpwr/hassio-bluetti-bt`

### Phase 1 — BLE Resilience, Adapter Protection & Lifecycle Fixes *(High Priority)*
1. **Wire `config.max_retries` + Unreachable-Device Exponential Backoff (`coordinator.py`)**
   - Pass `max_attempts=config.max_retries` (sensible default `2`–`3` instead of `10`) into `DeviceConnection`.
   - Back off failing devices (e.g., 60 s → 120 s → 300 s cap, resetting immediately on recovery or manual refresh) so a weak/offline station cannot trigger `CSR8510 A10` `hardware error 0x58` USB resets.
2. **Clean Entry Unload & Live Options Reload (`__init__.py` & `config_flow.py`)** *(inspired by `wannessels`)*
   - Implement `async_unload_entry()` + `entry.add_update_listener()` so changing polling interval, timeout, or max retries applies **immediately without restarting HA**.
3. **Edge-Triggered Poll Failure Logging** *(inspired by `spencer012`)*
   - Log `WARNING` once when a device enters failure state, quiet subsequent retries to `DEBUG`, and log `INFO` once on recovery.
4. **HA-Native `config_flow.py`, Manufacturer-ID Discovery & Manual Fallback** *(inspired by `GuiPoM`, PR #264, PR #277)*
   - Pass `ble_device_provider` + `ble_semaphore` into `recognize_device()`.
   - Add `{ "manufacturer_id": 19522, "connectable": true }` to `manifest.json` for passive scanners & ESPHome BT proxies.
   - Add manual model + encryption fallback step when automatic recognition fails.

### Phase 2 — New Entity Platforms & Write UX Modernization *(High Priority)*
1. **Add `number.py` Platform (`Platform.NUMBER`)** *(PR #234 / `sidieje`)*
   - Render `NumberField` controls (`BATTERY_SOC_RANGE_START/END`, writable `CTRL_ECO_MIN_POWER_DC/AC`, grid max current) as HA sliders with min/max/step and `soc_range_start < soc_range_end` validation.
2. **Add `button.py` Platform (`Platform.BUTTON`)** *(inspired by `sidieje`)*
   - Render `OneWaySwitchField` actions (e.g., `CTRL_POWER_OFF`) as safe `ButtonEntity` (`EntityCategory.CONFIG`).
3. **Fast, Shared-Connection Writes & Entity Cleanup (`switch.py`, `select.py`, `number.py`, `button.py`, `sensor.py`, `binary_sensor.py`)**
   - Reuse `coordinator._connection` (under per-device `lock` + global `ble_semaphore`) instead of opening a fresh `DeviceConnection` per write.
   - Reduce post-write `await asyncio.sleep(5)` to ~1–1.5 s now that `bluetti-bt-lib` PR #9 confirms Modbus `0x06` write-ack in ~45–106 ms.
   - Replace deprecated `async_timeout` with stdlib `asyncio.timeout` and fix the double `async_write_ha_state()` bug on every poll.

### Phase 3 — Battery Pack UX, Diagnostics, Metadata & CI *(Medium Priority)*
1. **Dynamic Battery Pack Slot Management (`pack_slots.py` + `via_device`)** *(supports `AC60 + B80P`)*
   - Set `via_device=(DOMAIN, config.address)` on pack sub-devices and auto-enable occupied pack slots while disabling empty slots.
2. **Metadata, Device/State Classes & Translation Cleanup** *(includes PR #253)*
   - Fix `en.json` German typo (`"AC Output eingeschaltet"` → `"AC Output on"`), add missing `b_c` and `number`/`button` translations across `en.json`/`de.json`/`pt-BR.json`, and complete `FieldCategory.py`, `FieldDeviceClass.py`, and `FieldStateClass.py`.
3. **HA Diagnostics (`diagnostics.py`) & CI Quality Gates**
   - Add redacted `diagnostics.py` (poll timings, error counts, BLE RSSI/adapter source, coalesced block counts) and GitHub Actions `hassfest_validation.yml` + `HACS.yml` + `pull_request` test triggers.

---

## 7. BLE Hardware Infrastructure Note (Scaling to 5+ Bluetti Devices)

BT 4.0 dongles (`CSR8510 A10`) have tight controller link/buffer limits when juggling persistent `ef_ble` + 5 Bluetti stations + Xiaomi BLE. Alongside software backoff and static register caching:
- **Best range fix (for distant `EL10` @ `-82 dBm`):** Add an inexpensive **ESP32 ESPHome Bluetooth Proxy** near `EL10` — once Phase 1 routes `recognize_device()` + `DeviceConnection` through HA Bluetooth proxies (with `manufacturer_id: 19522`), HA offloads `EL10` automatically with zero load on `hci0`.
- **Best local dongle upgrade:** Replace `CSR8510 A10` (BT 4.0) with a HA-recommended **BT 5.0/5.3** USB adapter (e.g., **ASUS USB-BT500** / RTL8761B or **TP-Link UB500**).

---

## 8. Recommended Sprint Execution Order

1. **Merge open `mzpwr/hassio-bluetti-bt` [PR #7](https://github.com/mzpwr/hassio-bluetti-bt/pull/7)** (pins `bluetti-bt-lib@fb960f8` write-ack) once the stability soak confirms clean logs.
2. **Sprint 1 — Reliability & Performance:** `hassio-bluetti-bt` Phase 1 (`max_retries` wiring, failure backoff, `async_unload_entry` + live options reload, edge-triggered logging, `manufacturer_id: 19522`, proxy-safe `config_flow`) + `bluetti-bt-lib` Wave 5 (static register caching, `recognize_device` provider, response validation & log scrubbing).
3. **Sprint 2 — New Platforms & `EL30V2` Upgrade:** `hassio-bluetti-bt` Phase 2 (`number.py`, `button.py`, fast shared writes, `asyncio.timeout`, double-state-write fix) + live-probe and upgrade `EL30V2` + convert `EL10` writable fields to `NumberField`.
4. **Sprint 3 — `AC60 + B80P` Pack Discovery & 5-Device Parity:** Live-probe `AC60` with `B80P` connected vs detached for IoT V2 pack support (`pack_slots.py` + `via_device`), then complete the cross-model parity sweep across `AC180P`, `AC60`/`AC60P`, `EL10`, and `Handsfree 1`.
5. **Sprint 4 — Polish & Community Sync:** `diagnostics.py`, `hassfest`/`HACS` CI, `pyproject.toml`, `AC300`/CLI bugfixes, and selective upstream PRs (`#116`, `#119`, `#121`, `#253`, `#263`).

---

## 9. Guide for Hardware Register Discovery & Contributions

1. **Identify protocol & encryption:** `bluetti-detect <MAC>`
2. **Capture baseline & single-variable state dumps:** run `bluetti-readall -m <MAC> -v <1|2> [-e]` before and after toggling one setting (or plugging/unplugging a `B80P` pack) at a time.
3. **Diff register blocks** word-by-word to prove a 1:1 mapping — never assume register addresses match other models without live hardware verification.
4. **Verify read & write** on physical hardware and restore original device settings.
5. **Document, test & PR:**
   - Keep canonical register/enum verification notes in the device module docstring.
   - Add unit tests under `tests/devices/<model>_test.py` and run all 6 CI unittest suites.
   - Include documentation updates inside every functionality PR, always work on feature branches (never push directly to `main`), and remove temporary `bluetti_data.*.json` dumps before committing.
