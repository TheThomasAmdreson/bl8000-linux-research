# `driver_probe_device` runtime-PM wrapper — Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
KALLSYMS symbol/address: `driver_probe_device`, VA `0xffffff8008885e44` (Image offset `0x805e44`).  
Active source: `drivers/base/dd.c`, SHA-256 `8947ab9fbc3c84e9816ef4c64cd6b827ba1873f949210be30320c5ff8f671134`, lines 659–686.

## Evidence used

Used the retained full bounded listing `driver-probe-device-stock-disassembly-20261201.s`, SHA-256 `9bb2190ecad272d928cff0356060e57c5d2237d2c71f4bbb4b38c545fb4d2aae`, and KALLSYMS call identities already recorded in `android-sync-state-driver-core-source-gap-20261201.md`. The function ends at `0x805f80`, the `really_probe` entry. No standalone entry xref export or pseudocode is retained; the caller/callee edge is explicit in the listing.

## Checked branch and source mapping

ABI: `x0=drv`, `x1=dev`, return in `w0`.

| Image offset | Observed behavior | Active C correspondence |
|---|---|---|
| `0x805e54..0x805e60` | Test `dev->kobj.state_in_sysfs` bit 1; return `-ENODEV` if clear. | `device_is_registered(dev)` early return, line 667. |
| `0x805e64..0x805e78`, `0x805f48..0x805f7c` | Dynamic-debug descriptor branch formats matched device/driver and bus names then resumes the common path. | `pr_debug("...matched device...with driver...")`, lines 669–671. |
| `0x805e78..0x805e90` | Hold supplier runtime-PM references; if parent exists, call `__pm_runtime_resume(parent, 4)`. | `pm_runtime_get_suppliers(dev)` then `pm_runtime_get_sync(dev->parent)`, lines 673–675. The wrapper's RPM_GET_PUT value is `4`, matching the Image argument. |
| `0x805e90..0x805e98` | `pm_runtime_barrier(dev)` before entering probe. | Line 677. |
| `0x805e98..0x805f44` | Read `initcall_debug`. False calls `really_probe` directly. True takes timestamps around `really_probe`, computes elapsed microseconds, and prints return/result. | `really_probe_debug(dev, drv)` at line 678 selects the source helper at lines 602–614; that helper has the same timestamp/call/print sequence. |
| `0x805eb4..0x805ed8` | Common tail requests device idle with argument 1; if parent exists, put parent with argument 5; release supplier runtime-PM references; return saved probe result. | `pm_request_idle(dev)`, `pm_runtime_put(parent)`, `pm_runtime_put_suppliers(dev)`, lines 680–686; the public wrappers resolve to the observed PM operations/flags. |

## Result and limits

The saved Image's registration guard, optional debug message, supplier/parent runtime-PM ordering, barrier, `initcall_debug` split, timing wrapper, common idle/put tail and return value match active `driver_probe_device()` and `really_probe_debug()` at bounded semantic scope. No source discrepancy or patch is indicated.

This verifies the wrapper's control flow, not whether `initcall_debug` was set during any past boot, runtime-PM helper internals not covered by their own reports, or whether a particular driver probe succeeded. It does not close the whole driver iteration or USB supplier chain. No build, test, config generation, device operation, boot, or flash was performed.
