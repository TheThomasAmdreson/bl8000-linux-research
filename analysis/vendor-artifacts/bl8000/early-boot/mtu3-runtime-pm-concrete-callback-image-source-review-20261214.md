# MTU3 runtime-PM concrete callback target — factory Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active tree: `sources/linux-4.19.191-stock-reconstruction`

## Question

Which `runtime_resume` callback does the factory Image select for the MTU3
platform device during its synchronous runtime-PM get in `mtu3_probe()`, and
does that callback enter a driver-specific MTU3 runtime-resume routine?

## Factory evidence

Factory KALLSYMS ties the relevant symbols and tables to the same Image:

| Object/function | Factory VA | Evidence identity |
|---|---:|---|
| `rpm_resume` | `0xffffff80088949ac` | indexed saved Ghidra function export |
| `platform_bus_type` | `0xffffff8009e28e40` | `platform-bus-type-image-bytes-full-20261213.txt` |
| `platform_dev_pm_ops` | `0xffffff8009a9acc0` | exact KALLSYMS lookup |
| `pm_generic_runtime_resume` | `0xffffff8008891768` | exact KALLSYMS lookup and Ghidra export |
| `pm_generic_runtime_resume.cfi_jt` | `0xffffff8009272678` | exact KALLSYMS lookup; Ghidra incoming ref to function entry |
| `mtu3_driver` | `0xffffff8009e95898` | `mtu3-system-pm-callback-registration-image-data-crosscheck-20261211.md` |
| `mtu3_pm_ops` | `0xffffff8009b145f0` | exact KALLSYMS lookup and focused data export |

The saved `rpm_resume()` pseudocode at `0xffffff8008894d7c..0xffffff8008894da4`
selects the `runtime_resume` pointer through the ordered PM-ops lookup
(PM-domain, device type, class, bus), falls back to driver PM ops only if the
selected callback is null, then passes the selected pointer to
`__rpm_callback()` at `0xffffff8008894da4`. Its memalloc-noio branch calls the
same helper. The checked selection and dispatch match active
`drivers/base/power/runtime.c:21–52,814–832`.

The factory `platform_bus_type` bytes at `+0x90` contain
`0xffffff8009a9acc0`, confirming its `.pm` pointer is `platform_dev_pm_ops`.
The focused read-only/no-analysis Ghidra data export of that table records:

| `dev_pm_ops` field | Table offset | Factory stored value | Resolution |
|---|---:|---:|---|
| `runtime_suspend` | `+0xa0` | `0xffffff80092726b4` | `pm_generic_runtime_suspend.cfi_jt` |
| `runtime_resume` | `+0xa8` | `0xffffff8009272678` | `pm_generic_runtime_resume.cfi_jt` |

The `dev_pm_ops` member offsets follow active `include/linux/pm.h`; the CFI
target name is exact in factory KALLSYMS. The Ghidra export for the generic
callback at `0xffffff8008891768` is
`mtu3-runtime-callback-target-image-evidence-20261214.json` (30 instructions,
four incoming references, including the CFI thunk). Its pseudocode tests
`dev->driver`, `driver->pm`, and `runtime_resume`; if any is absent it returns
zero. Otherwise it performs the Image CFI check and invokes the driver's
runtime-resume pointer.

The focused Ghidra data export of `mtu3_pm_ops` confirms its six system-sleep
slots at `+0x10..+0x38` and zero values in both runtime slots at `+0xa0` and
`+0xa8`. The existing table-registration review maps `mtu3_driver.driver.pm`
to this exact object and confirms that the factory MTU3 driver object uses it.
The MTU3 OF construction/device-add reviews establish the relevant device has
NULL type and class for the reviewed stock path; the authenticated factory
FDT lacks `power-domains`, so `dev_pm_domain_attach()` returns zero for
`/usb0@11201000`. Its bus is `platform_bus_type`. Therefore the platform bus
callback is selected before the driver fallback.

The paired runtime-suspend edge is confirmed the same way: the platform table's
`+0xa0` slot points to `pm_generic_runtime_suspend`, while the MTU3 table's
`+0xa0` slot is NULL. A focused Ghidra export of factory
`pm_generic_runtime_suspend()` at `0xffffff80088916f0` records 30 instructions
and four incoming refs, including the CFI entry at `0xffffff80092726b4`. Its
body checks `driver->pm->runtime_suspend`, applies the Image CFI check if
present, and otherwise returns zero. This also matches active
`drivers/base/power/generic_ops.c:15–32`.

## Active-source comparison and disposition

Active `drivers/base/platform.c:1164–1177` installs
`pm_generic_runtime_resume` as `platform_dev_pm_ops.runtime_resume` and points
`platform_bus_type.pm` at that table. Active
`drivers/base/power/generic_ops.c:41–50` calls
`dev->driver->pm->runtime_resume` only when present, otherwise returns zero.
Its paired `pm_generic_runtime_suspend()` path at lines 15–32 has the same
conditional callback and zero-return behavior.
Active `drivers/usb/mtu3/mtu3_plat.c:664–665` defines `mtu3_pm_ops` only with
`SET_SYSTEM_SLEEP_PM_OPS(mtu3_suspend, mtu3_resume)`; active
`include/linux/pm.h:290–313` places runtime callbacks later in the structure.
These source structures and branches match the factory tables and function
body. No source discrepancy or patch was found.

**Bounded result:** the concrete callback pointer selected from the platform
bus is `pm_generic_runtime_resume`; for the factory MTU3 driver its nested
driver-specific runtime callback slot is null, so the generic callback returns
zero without entering `mtu3_resume()` (which is a system-sleep callback). The
paired runtime-suspend callback is `pm_generic_runtime_suspend`, which also
returns zero without entering a driver runtime callback because the MTU3
runtime-suspend slot is null.

## Limits

This closes the previously unknown concrete callback target for the static
MTU3 probe path. It does not prove that the runtime-resume callback executed
on a particular boot, establish runtime-PM status or supplier-link state, or
prove the overall `pm_runtime_get_sync()` result: `rpm_resume()` has separate
in-flight, parent, supplier, and state gates. It does not explain the earlier
MTU3 PHY lookup/defer. No attempt-#103 inference is used. No build, test,
configuration generation, device access, boot, or flash was performed.

## Retained evidence

- `mtu3-platform-runtime-pm-kallsyms-lookup-20261214.txt`
- `platform-dev-pm-ops-image-data-20261214.txt`
- `mtu3-pm-ops-runtime-slots-image-data-20261214.txt`
- `mtu3-runtime-callback-target-image-evidence-20261214.json`
- `mtu3-runtime-suspend-callback-image-evidence-20261214.json`
- `rpm-resume-image-evidence-20261213.json`
- `platform-bus-type-image-bytes-full-20261213.txt`
- `mtu3-system-pm-callback-registration-image-data-crosscheck-20261211.md`
- `device-add-mtu3-class-and-attribute-gates-image-source-review-20261213.md`
- `dev-pm-domain-attach-image-source-review-20261212.md`

The retained Ghidra project was queried read-only with analysis disabled. The
REA skill file was reviewed; it does not provide direct Ghidra project-export
operations, so the existing local Ghidra scripts were used for the narrowly
missing table and function evidence.
