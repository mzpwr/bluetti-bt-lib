# Pull Requests Audit & Reconciliation Status

> **Last Updated:** 2026-12-29  
> **Fork Repository:** [`mzpwr/bluetti-bt-lib`](https://github.com/mzpwr/bluetti-bt-lib) (`main` @ `fb960f8`)  
> **Upstream Repository:** [`Patrick762/bluetti-bt-lib`](https://github.com/Patrick762/bluetti-bt-lib)

---

## 1. `mzpwr/bluetti-bt-lib` Pull Requests (All Merged)

| PR | Title | Status | Summary |
|----|-------|--------|---------|
| [#1](https://github.com/mzpwr/bluetti-bt-lib/pull/1) | Sync from `Patrick762/main` | ✅ Merged | Synced fork `main` with upstream `0e11a80`. |
| [#2](https://github.com/mzpwr/bluetti-bt-lib/pull/2) | `feat(ac60/ac60p)`: charging mode select, telemetry sensors & unit tests | ✅ Merged | Fixed `AC_INPUT_VOLTAGE` decimal scaling, added `CTRL_CHARGING_MODE` (`2020`), PV/AC telemetry, `BATTERY_SOH`, and `ac60_test.py` / `ac60p_test.py`. |
| [#3](https://github.com/mzpwr/bluetti-bt-lib/pull/3) | `feat(handsfree1)`: validated telemetry/controls, `H1` alias & `DeviceWriter` hardening | ✅ Merged | Added live-validated `Handsfree 1` fields & encrypted controls, `"H1"` alias, and hardened encrypted `DeviceWriter`. |
| [#4](https://github.com/mzpwr/bluetti-bt-lib/pull/4) | `feat(ac180p/ac60/ac60p)`: time remaining, AC input freq/current, ECO controls & BMS version | ✅ Merged | Added `TIME_REMAINING` (`104`, min→h), `AC_INPUT_FREQUENCY/CURRENT`, full ECO controls, `VER_BMS`, and tests. |
| [#5](https://github.com/mzpwr/bluetti-bt-lib/pull/5) | `feat(bluetooth)`: `ble_device_provider`, `max_attempts` & synchronous disconnect | ✅ Merged | Enabled Home Assistant `bluetooth.async_ble_device_from_address()` injection into `DeviceConnection`, configurable `max_attempts`, and sync disconnect when `keep_alive_seconds <= 0`. |
| [#6](https://github.com/mzpwr/bluetti-bt-lib/pull/6) | `docs`: actualize README, architecture, PR audit, and enhancement roadmap | ✅ Merged | Updated `README.md` validated matrices and tracked/actualized `docs/` to match fork `main`. |
| [#7](https://github.com/mzpwr/bluetti-bt-lib/pull/7) | `feat(bluetooth)`: register block coalescing, GATT cache recovery & Modbus CRC reassembly | ✅ Merged | Implemented Block A: `BluettiDevice` coalescing (`MAX_REGISTER_GAP=8`, `MAX_REGISTER_QUANTITY=40`) + per-field fallback, Issue #111 `use_services_cache=False` retry, and multi-packet Modbus RTU CRC-16 validation (158 tests; live-verified on `AC180P`, `AC60`, `Handsfree 1`). |
| [#8](https://github.com/mzpwr/bluetti-bt-lib/pull/8) | `docs`: mark Block A completed and sync roadmap with PR #7 | ✅ Merged | Updated `docs/` after Block A PR #7 and `hassio-bluetti-bt` PR #5. |
| [#9](https://github.com/mzpwr/bluetti-bt-lib/pull/9) | `feat(bluetooth)`: await Modbus `0x06` write-ack confirmation in `DeviceWriter` (Issue #105) | ✅ Merged | Awaits 8-byte Modbus `0x06` echo / rejects `0x86` exceptions across shared & standalone plain/encrypted writes (`ack_timeout=2.0`), adds `BleakClientMock` write support (163/163 tests), and updates docs. Live-verified on `AC60` (~106 ms) and `Handsfree 1` (~45 ms). |

---

## 2. Upstream `Patrick762/bluetti-bt-lib` PR Status in This Fork

### Strategic Context: Upstream PR #94 (`0.2.0` Register Importer)
Upstream `@Patrick762` continues developing **[#94 — Register Importer](https://github.com/Patrick762/bluetti-bt-lib/pull/94)** (`0.2.0b*`), which replaces hand-maintained Python device files with code generated from [`Patrick762/bluetti-registers`](https://github.com/Patrick762/bluetti-registers) and introduces breaking `FieldName`/module renames. `mzpwr/bluetti-bt-lib` stays on the clean, backward-compatible `0.1.x` architecture while selectively integrating community transport, protocol, and device improvements.

### Upstream PR Integration Matrix

| Upstream PR | Title | Status in `mzpwr/bluetti-bt-lib` | Notes |
|-------------|-------|----------------------------------|-------|
| [#98](https://github.com/Patrick762/bluetti-bt-lib/pull/98) | Clear unsecure AES IV & key on reset | ✅ Integrated (Wave 1) | Included in `BluettiEncryption.reset()`. |
| [#99](https://github.com/Patrick762/bluetti-bt-lib/pull/99) | Handle in-band encrypted `CHALLENGE` | ✅ Integrated (Wave 1) | Included in `DeviceConnection`, `DeviceReader`, and `DeviceWriter` + `key_exchange_test.py`. |
| [#78](https://github.com/Patrick762/bluetti-bt-lib/pull/78) | Guard `notify_future.done()` against `InvalidStateError` | ✅ Integrated (Wave 1) | Applied in `DeviceReader._on_data()`. |
| [#81](https://github.com/Patrick762/bluetti-bt-lib/pull/81) | Catch `BleakError` during handshake writes | ✅ Integrated (Wave 1) | Applied in `DeviceConnection`, `DeviceReader`, and `DeviceWriter`. |
| [#60](https://github.com/Patrick762/bluetti-bt-lib/pull/60) | Persistent `DeviceConnection` & encrypted `DeviceWriter` (supersedes #59) | ✅ Integrated (Wave 3 + PR #3/#5) | Enhanced with `ble_device_provider`, `max_attempts`, and sync disconnect when `keep_alive_seconds <= 0`. |
| [#66](https://github.com/Patrick762/bluetti-bt-lib/pull/66) | Configurable Modbus `slave_address` | ✅ Integrated (Wave 2) | Supported across `DeviceRegister`, `BluettiDevice`, and `AP300` (`slave_address=0`). |
| [#61](https://github.com/Patrick762/bluetti-bt-lib/pull/61) | `AP300` model + `NumberField` + `WorkingMode` (supersedes #103) | ✅ Integrated (Wave 2) | `NumberField` ready; HA `number.py` platform tracked in Block B. |
| [#88](https://github.com/Patrick762/bluetti-bt-lib/pull/88) | `EP760` register map + signed `IntField` | ✅ Integrated (Wave 2) | `IntField` added and applied to `EP760`. |
| [#104](https://github.com/Patrick762/bluetti-bt-lib/pull/104) | `CHARGER2` + `SignedDecimalField` | ✅ Integrated (Wave 2) | `SignedDecimalField` + `CHARGER2` model and tests. |
| [#108](https://github.com/Patrick762/bluetti-bt-lib/pull/108) | `AC180P` PV/SOH/temp + `DecimalField(offset=...)` | ✅ Integrated (Wave 2 + PR #4) | Live-validated on `AC180P`, `AC60`, `Handsfree 1`. |
| [#75](https://github.com/Patrick762/bluetti-bt-lib/pull/75) | Fix 10× `AC500` internal AC voltage/frequency | ✅ Integrated (Wave 4) | Merged cleanly. |
| [#96](https://github.com/Patrick762/bluetti-bt-lib/pull/96) | Add `EL300` support | ✅ Integrated (Wave 4) | Includes `el300_test.py`. |
| [#101](https://github.com/Patrick762/bluetti-bt-lib/pull/101) | Add `DC_INPUT_POWER` to `AC50B` | ✅ Integrated (Wave 4) | Merged cleanly. |
| [#106](https://github.com/Patrick762/bluetti-bt-lib/pull/106) | Add FridgePower (`FP`) + `UpsModeV2` | ✅ Integrated (Wave 4) | Includes `fp_test.py`. |
| [#110](https://github.com/Patrick762/bluetti-bt-lib/pull/110) | Add `AC50P` support | ✅ Integrated (Wave 4) | Merged cleanly. |
| [#53](https://github.com/Patrick762/bluetti-bt-lib/pull/53) | Scan & CLI improvements + EL10 LED (`@mzpwr`) | 🟡 Branch preserved | `mzpwr_scan_and_cli_improvements` kept intact while upstream PR #53 remains open; CLI fixes & `EL10LedMode` already incorporated into fork `main`. |
| [#69](https://github.com/Patrick762/bluetti-bt-lib/pull/69) | macOS CoreBluetooth / `bleak` 3.x quirks | ⬜ Not integrated | Only needed if macOS `bleak` 3.x issues arise; Linux/HA BlueZ works via `bleak-retry-connector`. |
| [#67](https://github.com/Patrick762/bluetti-bt-lib/pull/67) | Structured BLE error hierarchy | ⬜ Deferred | Breaking API change (`return None` → exceptions); coordinate with `hassio-bluetti-bt` if adopted. |
| [#49](https://github.com/Patrick762/bluetti-bt-lib/pull/49) | Elite 200 V2 (`E200V2`) | ⬜ Not integrated | Upstream PR needs splitting (`+1021/-69`); dual-prefix aliasing pattern already proven with `"H1"`/`Handsfree 1`. |
| [#15](https://github.com/Patrick762/bluetti-bt-lib/pull/15) | Fault-injection `BluettiTestDevice` harness | ⬜ Reference only | Useful pattern for future protocol/reassembly tests. |
| [#116](https://github.com/Patrick762/bluetti-bt-lib/pull/116) | Add Elite 200 V2 (`E200V2`) device (split from #49) | ⬜ Candidate (Wave 7) | Clean standalone `E200V2` device PR; tracked for Wave 7 community sync. |
| [#118](https://github.com/Patrick762/bluetti-bt-lib/pull/118) | Add optional persistent connection to `DeviceReader` | ✅ Superseded | Already covered by unified `DeviceConnection` + `keep_alive_seconds` (Wave 3 / PR #5). |
| [#119](https://github.com/Patrick762/bluetti-bt-lib/pull/119) | Read grid frequency (`1300`) on `EL100V2` | ⬜ Candidate (Wave 7) | 1-line device addition; tracked for Wave 7. |
| [#120](https://github.com/Patrick762/bluetti-bt-lib/pull/120) | `EP760` alignment - 2026-12 (supersedes #88) | ⬜ Review (Wave 7) | Compare against our Wave 2 `EP760` register map and sync with `hassio-bluetti-bt` PR #253. |
| [#94](https://github.com/Patrick762/bluetti-bt-lib/pull/94) | `0.2.0` Register Importer | ⬜ Upstream-tracked | Breaking `0.2.0` rewrite; kept separate from this fork's `0.1.x` production line. |
