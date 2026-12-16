# Factory `bus_add_device()` Image/source review — 2026-12-13

## Scope and identity

- Factory binary: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`
- SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Ghidra program: `vendor-4.19.Image`, saved BL8000 project opened read-only with analysis disabled (Ghidra 12.2).
- Function: auto-named `FUN_ffffff8008883bc0`, Image VA `0xffffff8008883bc0`, body `0xffffff8008883bc0..0xffffff8008883cff`.
- KALLSYMS/source identity: `bus_add_device` at Image offset `0x803bc0` (Image base `0xffffff8008080000`), matching active `drivers/base/bus.c:478`.

## Evidence saved

- `bus-add-device-ghidra-export-20261213.txt` — pseudocode and raw instructions; SHA-256 `8b5c29497627ea74f7857e04f99f94cfa47cdbeb539f9fda641d7646699def0d`.
- `bus-add-device-ghidra-xrefs-20261213.tsv` — exact-entry ReferenceManager query; SHA-256 `72b4d0172feca3326fe4715ec5370223c26d124a306017aa6732db1ec7af95d6`.
- `bus-add-device-kallsyms-targets-20261213.txt` — direct helper symbol resolution from factory KALLSYMS; SHA-256 `e8219d7b9e63583e36ed959429baa7ca9fd478515b1e80f9cc7861d48a4e5d8c`.
- Active source SHA-256: `drivers/base/bus.c` = `69027f3878a9b8e382bd00d8df95fcfd4ff5b30eee18de90254cdfe2eaad4add`.

## Checked branch

The function reads `dev->bus`. A null bus returns success without bus-specific registration. Otherwise, when bus private data exists, it takes a kobject reference. It optionally emits the debug message, adds the bus device attribute groups, creates the link under the bus devices kset, then creates the device's `subsystem` link. If the second link fails, it removes the first; failures then remove the added groups and drop the bus reference. On success it appends the device's bus node to the bus device klist and retains the reference for the corresponding removal path.

The branch order and unwind correspond to active `drivers/base/bus.c:478–512`: `bus_get()`, `device_add_groups()`, two `sysfs_create_link()` calls, `klist_add_tail()`, followed by the reverse cleanup labels. Factory helper targets include `kobject_get` (`0xffffff800922ca9c`), `device_add_groups.cfi_jt` (`0xffffff800925b0d0`), `sysfs_create_link` (`0xffffff80084b2fe8`), `klist_add_tail` (`0xffffff800922b948`), `sysfs_remove_link` (`0xffffff80084b3158`) and `kobject_put` (`0xffffff800922cae8`).

The exact-entry xref query reports a direct call from `device_add` at `0xffffff800887ff1c` and one data reference at `0xffffff80092b31d8` whose source has no containing function in the export. The callsite is the `bus_add_device(dev)` branch in active `drivers/base/core.c:2587–2589`; its error edge reaches `BusError` cleanup at `core.c:2651` and removes device attrs/class links. The data reference's semantic role is unresolved and is not needed to establish this direct call branch.

## Result and limits

No control-flow discrepancy was found for this bounded function; no source patch is justified. The data reference is unresolved, and the xref export does not exclude computed or otherwise unrecorded references. No object/layout parity, runtime sysfs state, or successful device registration is inferred. The helper call `device_add_groups` is a separate next edge for source/function-level closure. Static audit only; no build, test, config generation, device action, boot, or flash.
