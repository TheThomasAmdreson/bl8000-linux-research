# `__device_attach_driver` match/defer/async path — Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
KALLSYMS function: `__device_attach_driver$38a700ab0af8aef3d1f918ee097e1682`, VA `0xffffff8008887198`, Image offset `0x807198`.  
Next KALLSYMS function: `__device_attach_async_helper$38a700ab0af8aef3d1f918ee097e1682`, VA `0xffffff800888738c`; bounded callback body size is `0x1f4` bytes.  
CFI jump-table symbol: `__device_attach_driver$38a700ab0af8aef3d1f918ee097e1682.cfi_jt`, VA `0xffffff800925d174`, Image offset `0x11dd174`.  
Active source: `drivers/base/dd.c`, SHA-256 `8947ab9fbc3c84e9816ef4c64cd6b827ba1873f949210be30320c5ff8f671134`, lines 737–761; async policy at lines 687–701; inline bus matcher in `drivers/base/base.h` lines 120–124.

## Evidence identity

The exact factory KALLSYMS table was decoded from the SHA-verified Image with `analysis/scripts/extract_bl8000_kallsyms.py`: 168,096 symbols, recomputed compressed-name markers matched. Focused symbol and neighbor lookup is retained in `device-attach-driver-stock-kallsyms-lookup-20261212.txt` (SHA-256 `ed75b0ecd30bb6661baeb7c154a0d0203f06d7c0d9b6be6ba454d81dacdd6d47`). Exact helper targets are in `device-attach-driver-call-targets-kallsyms-20261212.txt` (SHA-256 `118bf9b614978c6256f4288769e62a5ac6cc9c8d6cd261cd9efe25d889fce1f2`).

The Ghidra project archive used for the focused export is `bl8000-vendor-4.19-corrected_2026_12_12.gar`, SHA-256 `034185c5f592c2c725ea13e6ab8e2929ed0e91c38d6211cbdf6c169ada3e495a`. Its program is `vendor-4.19.Image`; its stored Image MD5 `2117cdc93d53d8b388de72d795b60be4` matches the current factory Image. The saved program maps Image offset zero to `0xffffff8008080000`, consistent with the KALLSYMS-derived offsets. The project was queried with `analyzeHeadless -readOnly -noanalysis`; no Image import or analysis mutation was performed.

The exact function's complete decoded body, flow destinations, incoming entry references, and the CFI-slot observation are retained in `device-attach-driver-ghidra-readonly-export-20261212.txt`, SHA-256 `b103ea58adbd348bd2df09b994ca2396a8f084f77679a066503dda4699197a83`. At the function entry, the saved Ghidra reference manager reports a CFI-jump-table call and one data reference. The caller's computed `ADRP`/`ADD` argument to `bus_for_each_drv()` remains established by its saved raw listing; it need not appear as a direct reference-manager edge.

## Checked branch correspondence

ABI: `x0=drv`, `x1=attach_data`; `attach_data->dev` is loaded from `[x1]` into `x19`; return is `w0`.

| Image offset | Verified Image behavior | Active C correspondence |
|---|---|---|
| `0x8071b0..0x8071c4` | Load device and `drv->bus->match`; when absent, proceed as a positive match. | Inline `driver_match_device(drv, dev)` returns `drv->bus->match(dev, drv)` when present, otherwise `1` (`base.h:120–124`). |
| `0x8071c8..0x8071e8` | For a present bus matcher, validate its CFI range, call it with `(dev, drv)`, and retain its result. The bad-CFI branch reaches exact `__cfi_slowpath` at VA `0xffffff8008372bc8`; factory config has `CONFIG_CFI_CLANG=y`. | The indirect `drv->bus->match` call from `driver_match_device`; compiler CFI instrumentation is enabled by the factory config. |
| `0x8071ec..0x8071f0`, `0x807278..0x807300` | Match result zero returns zero. A non-defer negative result emits dynamic debug and returns that negative result. | `ret == 0` no-match return and `ret < 0` error return, source lines 744–754. |
| `0x8071f4..0x807270` | `-EPROBE_DEFER` is recognized as `-517`; optional dynamic-debug message runs, then the Image locks the deferred-probe mutex, checks the device's pending-list node, inserts it once with `__list_add_valid`, unlocks, and continues. The exact calls resolve to `mutex_lock`, `__list_add_valid`, `mutex_unlock`. | Deferred-match branch calls `driver_deferred_probe_add(dev)` and falls through to async policy, source lines 747–750. Its list/mutex operation matches the separately documented exact deferred-probe helper in the existing source-gap ledger. |
| `0x807278..0x8072a8` | Compute async eligibility: `probe_type==1` is true; `probe_type==2` is false; default checks the owner module's async-request flag. When true, set `data->have_async`. | `driver_allows_async_probing(drv)` and `data->have_async = true`, source lines 756–759 and 687–701; `module_requested_async_probing(owner)` is the inline owner/flag check in `module.h`. Factory `CONFIG_MODULES=y`. |
| `0x8072ac..0x8072d0` | If `check_async` is false, or `want_async` equals the computed policy, call `driver_probe_device(drv, dev)` at VA `0xffffff8008885e44` and return its result. | Final async-pass filter and `driver_probe_device(drv, dev)`, source lines 760–761. |
| `0x8072d4..0x8072e8` | Async pass mismatch returns zero without probing. | `if (data->check_async && async_allowed != data->want_async) return 0`, source line 760. |
| `0x807304..0x807388` | CFI slow-path diagnostic/recovery branch for the matcher pointer returns to the guarded call sequence if execution resumes. | Compiler-inserted `CONFIG_CFI_CLANG` handling, not a separate source-level branch in `dd.c`. |

The factory config also has `CONFIG_MODULES=y`; `CONFIG_CFI_CLANG=y`. Relevant active source hashes are `base.h` `54910194dc30d63c1e9207006f48e68dd33c466630a4cdd235d02e40afa1f100`, `device.h` `a582740d693b4992bd86ca6072573f9b91602e0c3d10e909b21644fbc96da4cb`, and `module.h` `fcfebe0a582257f40a44e2a70e59ab7a22fe3f156f1f4023d8ce38d12d120837`.

## Result and limits

The factory function's match, no-match, deferred-match enqueue, other-error return, async policy, two-pass filter and `driver_probe_device()` call match the active source at bounded main-CFG/source-semantic scope. The previous missing-address item is closed from exact BL8000 Image/KALLSYMS and Ghidra-project evidence. No source discrepancy or patch is indicated.

This does not close `bus->match` implementations (including the MTU3 platform matcher), all deferred-probe/initcall helpers, callback runtime success, generated-object parity, or the overall LK-to-kernel/USB boot path. Exact #103 runtime attribution is not a gate. No build, test, config generation, device operation, boot, or flash was performed.
