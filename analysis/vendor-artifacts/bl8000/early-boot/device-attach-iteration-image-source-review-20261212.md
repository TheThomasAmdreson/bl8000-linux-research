# `__device_attach` driver-iteration path — Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
KALLSYMS symbol/address: `__device_attach`, VA `0xffffff800888679c` (Image offset `0x80679c`).  
Active source: `drivers/base/dd.c`, SHA-256 `8947ab9fbc3c84e9816ef4c64cd6b827ba1873f949210be30320c5ff8f671134`, lines 803–875.

## Evidence used

Reused the retained bounded listing `double-underscore-device-attach-stock-disassembly-20261201.s`, SHA-256 `c6a125b2c43527b1415ca57b6cead98081d719eeb9808feca4c8b8c381d4eb55`, and `device-initial-probe-stock-disassembly-20261201.s` for the separate wrapper. The listing ends at the `__device_attach` return; the wrapper begins at `0x806938`. The input and calls are ABI `x0=dev`, `w1=allow_async`. No separate complete xref export or pseudocode is retained.

## Main branch comparison

| Image offset | Observed behavior | Active C correspondence |
|---|---|---|
| `0x8067b8..0x806800` | Lock `dev->mutex`; if `dev->p->dead`, return zero. If a driver is already assigned and `device_is_bound(dev)` is true, return one. If assigned but not bound, call `device_bind_driver`; failure clears `dev->driver` and returns zero, success becomes one. | Existing driver/dead checks and bind repair branch, lines 805–820. |
| `0x806864..0x80689c` | With no assigned driver, initialize stack attach state using `allow_async`; get parent runtime-PM reference if present; enumerate bus drivers through `bus_for_each_drv` and the CFI callback address `0x11dd174`. | `device_attach_data` and `bus_for_each_drv(..., __device_attach_driver)`, lines 821–840. The callback body and exact CFI target identity are not audited here. |
| `0x8068a0..0x8068e8` | If no match and async is allowed and an async candidate was recorded, take a device reference and schedule the async helper; otherwise request idle. | Conditional async scheduling and `get_device`/`async_schedule`, lines 841–853. |
| `0x8068e8..0x806908` | On synchronous/no-async completion, request device idle; release parent runtime-PM reference if parent exists. | `pm_request_idle` then `pm_runtime_put`, lines 854–859. |
| `0x806830..0x806860` | Existing assigned-but-unbound driver path calls `device_bind_driver`; on success returns one; on failure reports the bind error, clears driver pointer and returns zero. | Lines 812–820. |
| `0x8067fc..0x80682c` | Unlock device, check stack canary, return saved result. | Common unlock/return, lines 860–864; canary is compiler instrumentation. |

`device_initial_probe(dev)` separately sets `allow_async=1`, calls this function and discards its result, matching the retained five-instruction wrapper and active source at line 877. `bus_probe_device()` reaches this entry only when `drivers_autoprobe` is enabled, as recorded in the existing source-gap ledger.

## Result and limits

The saved Image main CFG matches active `__device_attach()` at bounded semantic scope for device locking, dead/already-assigned cases, bus-driver iteration setup, async eligibility/scheduling, parent runtime-PM release and return. No source discrepancy or patch is indicated.

The iteration callback `__device_attach_driver()` is an important remaining edge: its body is not included in this listing, and the saved BL8000 KALLSYMS subset does not currently supply its entry address. The call site's CFI address is retained, but a Xiaomi `System.map` address is not accepted as BL8000 evidence. Obtain the BL8000 callback identity/address or a focused raw Image range before claiming match/defer semantics closed. No build, test, config generation, device operation, boot, or flash was performed.
