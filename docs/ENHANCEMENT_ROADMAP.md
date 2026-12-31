# Unified Technical Debt, Known Bugs & Enhancement Roadmap

> **Last Updated:** 2026-12-30  
> **Core Library Fork:** [`mzpwr/bluetti-bt-lib`](https://github.com/mzpwr/bluetti-bt-lib) (`main` @ `3dfc45b`, PR #16 — Wave 6d `EL10` upgrade Done ✅)  
> **HA Integration Fork:** [`mzpwr/hassio-bluetti-bt`](https://github.com/mzpwr/hassio-bluetti-bt) (`main` @ `1ca8036`, tag `0.2.10`, PRs #1–#14 — Phases 1–2 & Waves 6a–6d Done ✅)  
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
| **Wave 5 — Caching, Recognizer & Protocol Hardening** | Static register session caching (`STATIC_FIELD_NAMES`, 24h TTL `86400 s`, `invalidate_static_cache()`, offline-safe); HA-native `recognize_device(ble_device_provider=..., max_attempts=...)` reusing one `DeviceConnection`; strict Modbus slave/func/byte-count/echo validation & stale-frame discard; zero AES key/IV logging, `verify_checksum() -> bool`, unknown `MessageType` & DER/variable-length ECDSA signature support; `OneWaySwitchField` | Wave 5 (`7f5fb35`) |
| **GATT `WRITE_UUID` Verification & Fast-Abort Fix** | Verify both `NOTIFY_UUID` and `WRITE_UUID` on connect (`clear_cache()` + `use_services_cache=False` retry); log concrete exception details & re-raise `BleakError`/`BleakCharacteristicNotFoundError` in `DeviceReader._async_send_command()`; call `invalidate_services_cache()` on GATT errors and write timeouts | PR #12 (`d774bd0`, tag `0.1.9`) |
| **Wave 6a — `EL10` SOC Max Level Select** | 5-state live diff (`80/85/90/95/100%`) confirmed `BATTERY_SOC_RANGE_END` is register `2083` (`limit << 8`, `EL10SocMaxLevel`), verified encrypted Modbus `0x06` write-ack on `EL10`, removed unused `2022`/`2023` registers, added enum-instance support in `build_write_command()` & `tests/devices/el10_test.py` | PR #13 (`5efaf03`) |
| **Wave 6b — `EL30V2` Profile Upgrade** | Live-probed `1,310` registers (`EL30V2`): fixed `TIME_REMAINING (104)` (`1 / Decimal(60)`), switched `AC_OUTPUT_VOLTAGE` `1511 → 1431` (proven live during grid outage), added `POWER_GENERATION (154)`, `DC_INPUT_VOLTAGE/CURRENT (1213/1214)`, `AC_INPUT_FREQUENCY/CURRENT (1300/1315)`, `AC_OUTPUT_FREQUENCY (1500)`, `BATTERY_SOH (6006)`, `VER_BMS (6175)`, `WIFI_NAME (12002)`, write-verified `NumberField` `2022`/`2023` & `SelectField(DisplayMode)` `2067` (~30 ms write-ack), added `tests/devices/el30v2_test.py` | PR #14 (`dad19b5`) |
| **Wave 6c — `AC180P` Profile Upgrade** | Live-probed `674` registers across 16 ranges (`AC180P`, IoT protocol `2004`): added `VER_ARM (1114)` (`2089.04`) & `VER_DSP (1117)` (`2088.03`), upgraded `CTRL_ECO_MIN_POWER_DC (2016)` (`5–10 W`) & `CTRL_ECO_MIN_POWER_AC (2019)` (`15–30 W`) to writable `NumberField` sliders, added `CTRL_DISPLAY_TIMEOUT (2067)` (`DisplayMode`, 4/4 states verified + write-ack), `CTRL_GRID_STABILIZING (2225)` (1:1 diff + write-ack), and new `CTRL_SYSTEM_SWITCH_RECOVERY (2226)` (1:1 diff + `1→0→1` write-ack & 2.5 s settle without app PIN); removed unused `2022`/`2023` TODOs; expanded `tests/devices/ac180p_test.py` | PR #15 (`25102e2`) |
| **Wave 6d — `EL10` Profile Upgrade** | Live-probed `585` registers on encrypted `EL10`: added `VER_ARM (1114)` & `VER_DSP (1117)` (cached 24 h), upgraded `CTRL_ECO_MIN_POWER_DC (2016, 5–10 W)` & `CTRL_ECO_MIN_POWER_AC (2019, 15–30 W)` to `NumberField` sliders, added `CTRL_DC5521_VOLTAGE (2085, EL10Dc5521Voltage)`, `CTRL_GRID_STABILIZING (2225)`, `CTRL_SYSTEM_SWITCH_RECOVERY (2226)`, and `CTRL_DC_INPUT_SOURCE (2269, EL10DcInputSource)` — all verified via 1:1 app diffs + encrypted Modbus `0x06` write-ack; documented grid protection thresholds `2258..2265` without polling | PR #16 (`3dfc45b`) |
| **Wave 6e — `AC60`/`AC60P` + `B80P` Expansion Packs** | First live-verified IoT V2 expansion-pack selector (`7000`, 0-indexed slots `0..2`, `0.25 s` settle, empty-slot skipping, pack 1 `VER_BMS` sync); added `VER_ARM (1114)` & `VER_DSP (1117)`, `AC60LedMode` (`CTRL_LED_MODE`, `2007`: OFF=0/MEDIUM=1/HIGH=2/SOS=3), `NumberField` ECO min power (`2016` 5–10 W, `2019` 10–30 W), `CTRL_DISPLAY_TIMEOUT (2067)`, `CTRL_GRID_STABILIZING (2225)`, and per-pack `PACK_TYPE`, `PACK_SN`, `PACK_VOLTAGE`, `PACK_BATTERY_SOC`, `BATTERY_SOH`, `BATTERY_TEMPERATURE`, `VER_BMS` (`max_packs=3`) | `feat/wave6e-ac60-packs-profile-upgrade` |
| **Home Assistant Integration Fork** | Synced with upstream `a181c1d`; merged shared BLE semaphore, native `habluetooth` `ble_device_provider`, encrypted controls, 4-section UI grouping, Block A & write-ack bumps, Wave 5 pin (`7f5fb35`), **Phase 1 (`0.2.4`)**, **Phase 2 (`0.2.5`)**, **Wave 6a `EL10` SOC High select (`0.2.6`, `5efaf03`)**, **percentage captions `80%–100%` (`0.2.7`)**, **Wave 6b `EL30V2` pin (`0.2.8`, `dad19b5`)**, **Wave 6c `AC180P` pin (`0.2.9`, `25102e2`)**, and **Wave 6d `EL10` pin (`0.2.10`, `3dfc45b`)** | `mzpwr/hassio-bluetti-bt` PRs #1–#14 (`1ca8036`, tag `0.2.10`) |

---

## 2. Confirmed Remaining Bugs & Technical Debt

### 2.1 `mzpwr/bluetti-bt-lib`

| # | Severity | Location | Issue |
|---|----------|----------|-------|
| 1 | **Medium** | `bluetti_bt_lib/devices/ac300.py#L22` | `AC300` defines `POWER_GENERATION` on register `43`, colliding with `BaseDeviceV1`'s `BATTERY_SOC` (`43`) (`POWER_GENERATION` is reg `41` in `bluetti_mqtt`; confirmed in `bisonbet/bluetti-bt-lib`). |
| 2 | **Medium** | `bluetti_bt_lib/devices/el10.py` & `el30v2.py` | Community forks (`sidieje`, `nlimper`) report register `1511` mirrors grid input on V2 portables (`EL10`/`EL30V2`/`EL200V2`), while true `AC_OUTPUT_VOLTAGE` is at `1431`; needs live verification on `EL10` and `EL30V2`. Also `EL30V2` uses imprecise `DecimalField(TIME_REMAINING, 104, 4, 167)` instead of `1 / Decimal(60)`. |
| 3 | **Medium** | `bluetti_bt_lib/scripts/bluetti_parse.py#L36,L47` | **Off-by-1 register offset:** `readall` starts at register `0`, but `bluetti-parse` calls `device.parse(1, ...)`; also lacks `device is None` and `pack_*` guards. |
| 4 | **Low** | `bluetti_bt_lib/scripts/bluetti_readall.py#L64` | `export_hexdump_file` iterates `range(0, 20, 2)` on 40-char hex strings, truncating every 10-register block in `.txt` hexdumps in half. |
| 5 | **Low** | `.github/workflows/test.yml` & `setup.py` | CI triggers on `push` only (missing `pull_request`); packaging still uses `setup.py` instead of PEP 621 `pyproject.toml`. |
| 6 | **Low** | `bluetti_bt_lib/devices/*.py` (`TIME_REMAINING`) | `1 / Decimal(60)` yields repeating decimal strings (e.g. `18.05000000000000000000000000`) in raw HA entity states; optional quantization to 2 decimal places. |

### 2.2 `mzpwr/hassio-bluetti-bt`

| # | Severity | Location | Issue |
|---|----------|----------|-------|
| 1 | **High** | `custom_components/bluetti_bt/types/FieldCategory.py` (import time) | **Library-mismatch startup crash:** Top-level `FieldName.<NEW>` references (e.g., `FieldName.CTRL_DC5521_VOLTAGE`) raise `AttributeError` at import time and abort integration setup for **all** Bluetti devices if the installed `bluetti-bt-lib` lags behind `hassio-bluetti-bt` (observed on Cherkasy HA `0.2.10` when an in-place `custom_components/bluetti_bt.bak` folder shadowed `manifest.json` and skipped upgrading from `25102e2` to `3dfc45b`; can also happen if `pip` cannot fetch a new GitHub archive offline). |
| 2 | **Low** | `translations/en.json`, `types/Field*.py`, `sensor.py` | `en.json#L45` contains German `"AC Output eingeschaltet"`; `b_c` missing from `en.json`; `FieldCategory.py` missing `CTRL_LED_MODE`, `BATTERY_SOC_RANGE_START/END`, `CTRL_WORKING_MODE`, `CTRL_CHARGE_FROM_GRID`, `WIFI_NAME`; `FieldDeviceClass`/`FieldStateClass` missing `PV_S3_*`, `TOTAL_*`, `HOUSE_LOAD_POWER`, `B_*` (PR #253); pack `DeviceInfo` missing `via_device=(DOMAIN, config.address)`. |

*(Note: Previously listed Phase 2 write/state defects — per-write `DeviceConnection`, hardcoded `sleep(5)`, deprecated `async_timeout`, and double `async_write_ha_state()` — were resolved in `hassio-bluetti-bt` PR #9 / tag `0.2.5`.)*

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
| **`EL30V2`** *(Encrypted)* | **29 fields:** SOC, fixed `TIME_REMAINING (104, 1/60)`, `POWER_GENERATION (154)`, PV/DC/AC in/out power & V/I/Hz, **`AC_OUTPUT_VOLTAGE (1431)`** (grid-mirror `1511` fixed!), AC/DC/ECO/Charging Mode/Power Lifting, **`BATTERY_SOC_RANGE_START/END (2022/2023)` `NumberField` sliders**, **`CTRL_DISPLAY_TIMEOUT (2067)`**, `BATTERY_SOH (6006)`, `VER_BMS (6175)`, `WIFI_NAME (12002)`. | **Deferred for follow-up app diffs:**<br>• `Charge from Grid` (`2008`/`2207` both read `1` while off; re-test when AC grid returns).<br>• Lifetime energy counters (`150/152/156`), `CTRL_POWER_OFF (2013)`, `CTRL_ECO_MIN_POWER_AC (2019)` range, BMS temps (`6120/6121/6320` `-40 °C` offset). | `WorkingMode (2005)` excluded; no ECO Min Power DC in Bluetti app (`2016` kept read-only); `6007` reads `0`. |
| **`AC60` + `B80P`** *(Plain)* | **Main (30 fields + 3 `BaseDeviceV2`) + Pack fields (`max_packs=3`):** SOC, Time Remaining, DC/AC in/out power, PV V/A, AC in Hz/V/A, AC out Hz/V, **`VER_ARM (1114)`**, **`VER_DSP (1117)`**, **`CTRL_LED_MODE (2007, AC60LedMode)`**, full AC/DC/ECO switches & timers, writable **`CTRL_ECO_MIN_POWER_DC (2016, 5–10 W)`** & **`CTRL_ECO_MIN_POWER_AC (2019, 10–30 W)`**, Charging Mode, Power Lifting, **`CTRL_DISPLAY_TIMEOUT (2067)`**, **`CTRL_GRID_STABILIZING (2225)`**, combined `BATTERY_SOH (6006)`, `VER_BMS (6175, pack 1)`, plus IoT V2 pack selector **`7000`** (`0..2`, 0-indexed) exposing per-pack `PACK_TYPE (6101)`, `PACK_SN (6107)`, `PACK_VOLTAGE (6111)`, `PACK_BATTERY_SOC (6113)`, `BATTERY_SOH (6114)`, `BATTERY_TEMPERATURE (6120, -40 °C)`, `VER_BMS (6175)` (mirrored to `AC60P`). | **Optional future probes:** `CTRL_POWER_OFF (2013)` momentary button, lifetime energy counters (`150/152/154/156`). | `BATTERY_TEMPERATURE (6007)` reads `0` on main device (use per-pack `6120`); `B80P` physical DC button state is **not** exposed in `AC60`'s readable Modbus map; writing `7000=3` returns exc `0x02` (3 slots max). |
| **`AC180P`** *(Plain)* | **30 fields (33 incl. `BaseDeviceV2`):** SOC, `TIME_REMAINING (104, 1/60)`, DC/AC in/out power, PV V/A, AC in Hz/V/A, AC out Hz/V, **`VER_ARM (1114)`**, **`VER_DSP (1117)`**, full AC/DC/ECO switches & timers, writable **`CTRL_ECO_MIN_POWER_DC (2016, NumberField 5–10 W)`** & **`CTRL_ECO_MIN_POWER_AC (2019, NumberField 15–30 W)`**, Charging Mode, Power Lifting, **`CTRL_DISPLAY_TIMEOUT (2067, DisplayMode)`**, **`CTRL_GRID_STABILIZING (2225)`**, **`CTRL_SYSTEM_SWITCH_RECOVERY (2226)`**, `BATTERY_SOH (6006)`, `BATTERY_TEMPERATURE (6007)`, `VER_BMS (6175)`. | **Deferred / optional probes:**<br>• `CTRL_POWER_OFF (2013)` momentary button (untested live — only active with zero input power).<br>• Bypass (`1430–1432`) vs inverter (`1510–1512`) output current/power characterization.<br>• Energy counters (`150/152/154/156` read `0` at probe time), pack V (`100/6003`), min/max cell mV (`6116/6117`). | Confirmed absent in app: **no SOC limits** (`2022`/`2023`), **no UPS mode** (`2005`), **Bluetooth-only** (`11000+`/`12000+` exc `0x02`). Reg `2068` is unmapped (so `2067` stays in its own 1-reg block). App PIN (`888888`) for System Switch Recovery is UI-only — Modbus `0x06` handles `1→0→1` without PIN. No dedicated expansion-pack comm bus. |
| **`EL10`** *(Encrypted)* | **36 fields (33 + 3 `BaseDeviceV2`):** SOC, Time Remaining (`104`), `POWER_GENERATION (154)`, PV/AC in/out, **`VER_ARM (1114)`**, **`VER_DSP (1117)`**, `CTRL_LED_MODE (2007)`, full AC/DC/ECO controls with writable **`NumberField` ECO min power sliders (`2016` 5–10 W, `2019` 15–30 W)**, Charging Mode, Power Lifting, `CTRL_DISPLAY_TIMEOUT (2067)`, `BATTERY_SOC_RANGE_END (2083, EL10SocMaxLevel: 80%–100%)`, **`CTRL_DC5521_VOLTAGE (2085, EL10Dc5521Voltage: 13.5V/12.5V)`**, **`CTRL_GRID_STABILIZING (2225)`**, **`CTRL_SYSTEM_SWITCH_RECOVERY (2226)`**, **`CTRL_DC_INPUT_SOURCE (2269, EL10DcInputSource: OTHER/PV)`**, `VER_BMS (6175)`. | **Documented only / deferred:**<br>• Grid Self-Adaption sub-thresholds `2258..2265` (intentionally unpolled; documented in `el10.py`).<br>• Optional telemetry: `100/6003` pack V, `103/6009/6125` charging status (`1=charging, 2=idle`), `6116–6117` cell mV, `6120–6121` temps (`raw - 40 °C`), `1156` charger temp, `11014..11015` `VER_IOT`. | No min SOC limit (`2022`/`2023` unused); `6006` reads `232` (not SOH %); `6007` reads `0`. Confirmed `1511` does **not** mirror full grid voltage (`~25.8 V` with AC off + grid `234.3 V`). Bluetooth-only (`3000+`/`12000+` exc `0x02`). |
| **`Handsfree 1`** *(Encrypted)* | **30 device fields (33 incl. `BaseDeviceV2`):** SOC, `TIME_REMAINING (104, 0.1 h)`, `POWER_GENERATION (154)`, DC/AC in/out power, PV V/A, AC in Hz/V/A, AC out Hz/V, **`VER_ARM (1114)`**, **`VER_DSP (1117)`**, full encrypted AC/DC/ECO controls with writable **`NumberField` ECO min-power sliders (`2016` 5–10 W, `2019` 10–30 W)**, Charging Mode, Power Lifting, **`CTRL_DISPLAY_TIMEOUT (2067, DisplayMode)`**, **`CTRL_GRID_STABILIZING (2225)`**, `BATTERY_SOH (6006)`, `BATTERY_TEMPERATURE (6007)`, `VER_BMS (6175)`. | **Documented only / optional future probes:** `VER_IOT (11014..11015)`, Grid Self-Adaptation sub-thresholds (intentionally unpolled), `CTRL_POWER_OFF (2013)`, lifetime energy counters (`150/152/156`). | Bluetti app hides Remaining Time on Handsfree 1 (reg `104` kept at `0.1 h` for HA compatibility). Confirmed absent: no LED torch (`2007`), no SOC limits (`2022/2023`), no System Switch Recovery (`2226`), Bluetooth-only (`12000+` exc `0x02`). |

---

## 5. Prioritized Enhancement Roadmap — `mzpwr/bluetti-bt-lib`

### Wave 5 — Polling Speed, Proxy Support & Protocol Hardening *(Done ✅)*
Completed on branch `feat/wave5-caching-crypto-recognizer` (185/185 unit tests + live hardware verified on `AC60`, `Handsfree 1`, and `EL30V2`):
1. **Static Register Session Caching** (`BluettiDevice.STATIC_FIELD_NAMES`, `DeviceReaderConfig.cache_static_fields=True`, 24-hour TTL `static_cache_ttl_seconds=86400.0`, `invalidate_static_cache()`, offline-safe).
2. **HA-Native `recognize_device()`** (`ble_device_provider`, `max_attempts`, single shared `DeviceConnection` across `DEVICE_TYPE` + `DEVICE_SN` reads, guaranteed `disconnect()` in `finally:`).
3. **Strict Modbus Response Validation & Crypto/Log Hygiene Hardening** (slave/function/byte-count/echo validation + stale-frame discard; zero AES key/IV logging; `verify_checksum() -> bool`; unknown `MessageType` & DER/variable-length ECDSA signature support).
4. **`OneWaySwitchField`** (`get_one_way_switch_fields()` for HA Phase 2 `button.py`).

### Wave 6 — Owned Device Probes & Feature Parity *(In Progress)*
**Confirmed user feature-support priority order:**
1. **`AC180P`** *(Wave 6c Done ✅)*
2. **`Elite 10`** *(2 locations: Cherkasy + Kyiv — Waves 6a & 6d Done ✅)*
3. **`AC60 + B80P`** *(Wave 6e Done ✅)*
4. **`Handsfree 1`** *(Wave 6f — `feat/wave6f-hf1-profile-upgrade`)*
5. **`Elite 30 V2`** *(Wave 6b baseline done; further app controls deferred)*
6. **`EB3A`** *(lowest priority)*

- **Wave 6a — `EL10` SOC Max Level *(Done ✅, PR #13 `5efaf03` + HA `0.2.6`/`0.2.7`)*:** `EL10SocMaxLevel` `SelectField` on `2083` (`80%`–`100%` display captions), removed unused `2022`/`2023`, deployed to Cherkasy & Kyiv HA.
- **Wave 6b — `EL30V2` Profile Upgrade *(Done ✅, PR #14 `dad19b5` + HA `0.2.8`)*:** 29 hardware-verified fields (`TIME_REMAINING` fix, `1431` AC output voltage, `2022`/`2023` SOC sliders, `2067` display timeout, PV/AC telemetry, `BATTERY_SOH`, `VER_BMS`, `WIFI_NAME`), deployed to Cherkasy & Kyiv HA.
- **Wave 6c — `AC180P` Profile Upgrade *(Done ✅, PR #15 `25102e2` + HA `0.2.9`)*:** 30 hardware-verified device fields (`VER_ARM`/`VER_DSP`, writable ECO min-power `NumberField` sliders `5–10 W` / `15–30 W`, `CTRL_DISPLAY_TIMEOUT (2067)`, `CTRL_GRID_STABILIZING (2225)`, new `CTRL_SYSTEM_SWITCH_RECOVERY (2226)`, removed unused `2022`/`2023` TODOs), deployed to Cherkasy HA.
- **Wave 6d — `EL10` Profile Upgrade *(Done ✅, PR #16 `3dfc45b` + HA `0.2.10`)*:** Added `VER_ARM`/`VER_DSP`, upgraded ECO min-power controls to `NumberField` sliders, added `CTRL_DC5521_VOLTAGE (2085)`, `CTRL_GRID_STABILIZING (2225)`, `CTRL_SYSTEM_SWITCH_RECOVERY (2226)`, and `CTRL_DC_INPUT_SOURCE (2269)`; documented `2258..2265` without polling; deployed & round-trip verified on Cherkasy HA.
- **Wave 6e — `AC60`/`AC60P` + `B80P` Expansion Packs *(Done ✅, PR #18 `94fcf0c` + HA `0.2.11`)*:** Live-verified IoT V2 pack selector (`7000`, 0-indexed, `0..2`), added `VER_ARM`/`VER_DSP`, `AC60LedMode` (`2007`), writable ECO min-power sliders (`2016` 5–10 W, `2019` 10–30 W), `CTRL_DISPLAY_TIMEOUT (2067)`, `CTRL_GRID_STABILIZING (2225)`, and per-pack telemetry (`max_packs=3`), deployed & verified on Cherkasy HA.
- **Wave 6f — `Handsfree 1` Profile Upgrade *(In Progress, `feat/wave6f-hf1-profile-upgrade`)*:** Added `VER_ARM (1114)` & `VER_DSP (1117)`, upgraded ECO min-power controls to `NumberField` sliders (`2016` 5–10 W, `2019` 10–30 W), added `CTRL_DISPLAY_TIMEOUT (2067, DisplayMode)` and `CTRL_GRID_STABILIZING (2225)` (all encrypted Modbus `0x06` write-ack verified at `44–75 ms`); scrubbed legacy serial number from profile/test fixture. Next: remaining `EL30V2` app controls → `EB3A`.

### Wave 7 — Community Sync, Bugfixes, CLI & Packaging Polish *(Medium–Low Priority)*
1. **Confirmed Bugfixes:** `AC300` register `43 → 41` collision; `bluetti-parse` off-by-1 & null/pack guards; `bluetti-readall` hexdump truncation (`range(0, 40, 2)`); `bluetti-scan` clean exit; optional `TIME_REMAINING` 2-decimal quantization.
2. **Selective Upstream PRs:** `E200V2` (PR #116), `EL100V2` `AC_INPUT_FREQUENCY` (PR #119), `AC2P` `CTRL_CHARGING_MODE` (Issue #121), `Handsfree 2` (PR #263 companion), `EP600` signed `IntField` (Issue #74), and `EP760` PR #120 diff review.
3. **Modern Packaging, Versioning & CI:** Migrate `setup.py` → PEP 621 `pyproject.toml`; bump `bluetti-bt-lib`'s PEP 440 package version on each wave alongside the GitHub commit pin in `hassio-bluetti-bt/manifest.json` so `pip` / HA always sees a distinct package version instead of relying solely on archive URL hash changes; trigger `.github/workflows/test.yml` on `pull_request` + `push` and add `ruff` lint check.

---

## 6. Prioritized Enhancement Roadmap — `mzpwr/hassio-bluetti-bt`

### Phase 1 — BLE Resilience, Adapter Protection & Lifecycle Fixes *(Done ✅)*
Completed in `mzpwr/hassio-bluetti-bt` PR #8 (`4574543`, `v0.2.4`, pinned to `bluetti-bt-lib@7f5fb35`):
1. Wired `config.max_retries` into `DeviceConnection(max_attempts=...)` (default `3` for new entries) + bounded exponential backoff (`300 s` cap) + offline-recovery static cache invalidation (`>= 5` failures).
2. Implemented `async_unload_entry()` + single-reload live options listener (`FullDeviceConfig.from_entry()`), explicit `config_entry` for HA 2026, and `async_shutdown()`.
3. Edge-triggered poll failure & recovery logging (`WARNING` once, `DEBUG` repeat, `INFO` recovery).
4. HA-native `config_flow.py` (`recognize_device` via `ble_device_provider` + `ble_semaphore` + `max_attempts=2`), `{ "manufacturer_id": 19522, "connectable": true }`, and manual setup fallback.

### Phase 2 — New Entity Platforms & Write UX Modernization *(Done ✅)*
Completed in `mzpwr/hassio-bluetti-bt` PR #9 (`9a888c3`, tag `0.2.5`, pinned to `bluetti-bt-lib@d774bd0`):
1. **Added `number.py` Platform (`Platform.NUMBER`)** with `soc_range_start < soc_range_end` validation.
2. **Added `button.py` Platform (`Platform.BUTTON`)** for `OneWaySwitchField` actions (`refresh_after=False`).
3. **Fast Shared-Connection Writes & Entity Cleanup:** Reuses `coordinator._connection` via `PollingCoordinator.async_write_field()`, reduces post-write wait to `1.5 s`, uses stdlib `asyncio.timeout`, and fixes the double `async_write_ha_state()` per poll across all 6 platforms.

### Phase 3 — Battery Pack UX, Diagnostics, Metadata & CI *(Medium Priority)*
1. **Dynamic Battery Pack Slot Management (`pack_slots.py` + `via_device`)** *(supports `AC60 + B80P`)*
   - Set `via_device=(DOMAIN, config.address)` on pack sub-devices and auto-enable occupied pack slots while disabling empty slots.
2. **Metadata, Device/State Classes & Translation Cleanup** *(includes PR #253)*
   - Fix `en.json` German typo (`"AC Output eingeschaltet"` → `"AC Output on"`), add missing `b_c` and `number`/`button` translations across `en.json`/`de.json`/`pt-BR.json`, and complete `FieldCategory.py`, `FieldDeviceClass.py`, and `FieldStateClass.py`.
3. **HA Diagnostics (`diagnostics.py`) & CI Quality Gates**
   - Add redacted `diagnostics.py` (poll timings, error counts, BLE RSSI/adapter source, coalesced block counts) and GitHub Actions `hassfest_validation.yml` + `HACS.yml` + `pull_request` test triggers.
4. **Startup Resilience Against Library Mismatch & Deployment Hygiene**
   - Resolve optional/new `FieldName` entries dynamically in `types/FieldCategory.py` via `getattr(FieldName, name, None)` (skipping `None`) so a lagged `bluetti-bt-lib` never raises an import-time `AttributeError` that takes down all Bluetti devices.
   - Log a clear startup compatibility warning if the installed `bluetti-bt-lib` is older than expected.
   - **Deployment hygiene policy:** Never keep `.bak` or rollback folders inside `/homeassistant/custom_components/` (Home Assistant scans every subdirectory containing a `manifest.json`, so a `.bak` folder can shadow the active manifest and skip library upgrades); always move replaced folders to `/tmp/` and verify `custom_components/` contains no stale backup or `._*` AppleDouble entries before running `ha core check && ha core restart`.

---

## 7. BLE Hardware Infrastructure Note (Scaling to 5+ Bluetti Devices)

BT 4.0 dongles (`CSR8510 A10`) have tight controller link/buffer limits when juggling persistent `ef_ble` + 5 Bluetti stations + Xiaomi BLE. Alongside software backoff and static register caching:
- **Best range fix (for distant `EL10` @ `-82 dBm`):** Add an inexpensive **ESP32 ESPHome Bluetooth Proxy** near `EL10` — once Phase 1 routes `recognize_device()` + `DeviceConnection` through HA Bluetooth proxies (with `manufacturer_id: 19522`), HA offloads `EL10` automatically with zero load on `hci0`.
- **Best local dongle upgrade:** Replace `CSR8510 A10` (BT 4.0) with a HA-recommended **BT 5.0/5.3** USB adapter (e.g., **ASUS USB-BT500** / RTL8761B or **TP-Link UB500**).

---

## 8. Recommended Sprint Execution Order

1. **Sprint 1 — Reliability & Performance *(Done ✅)*:**
   - `bluetti-bt-lib` Wave 5 (`7f5fb35`) + GATT `WRITE_UUID` / fast-abort / cache-invalidation fix.
   - `hassio-bluetti-bt` Phase 1 (`4574543`, `v0.2.4`).
2. **Sprint 2 — Platform Modernization & Waves 6a–6d *(Done ✅)*:** `hassio-bluetti-bt` Phase 2 (`9a888c3`, `0.2.5`), Wave 6a (`EL10` `EL10SocMaxLevel` on `2083`, `0.2.6`/`0.2.7`), Wave 6b (`EL30V2`, `0.2.8`), Wave 6c (`AC180P`, `0.2.9`), and Wave 6d (`EL10`, `0.2.10`) are complete and verified.
3. **Sprint 3 — `AC60 + B80P`, `Handsfree 1` & Remaining Device Parity *(In Progress)*:** Wave 6e (`AC60 + B80P`, `0.2.11`) is done and deployed; Wave 6f (`Handsfree 1` parity upgrade — `VER_ARM`/`VER_DSP`, ECO min-power `NumberField`, `2067` Display Timeout, `2225` Grid Self-Adaptation) is in progress, followed by remaining `EL30V2` app controls and `EB3A`.
4. **Sprint 4 — Resilience, Polish & Community Sync:** Startup library-mismatch guards (`FieldCategory.py` dynamic `getattr` + compatibility warning), `bluetti-bt-lib` per-wave package version bumps, `diagnostics.py`, `hassfest`/`HACS` CI, `pyproject.toml`, `AC300`/CLI bugfixes, and selective upstream PRs (`#116`, `#119`, `#121`, `#253`, `#263`).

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
