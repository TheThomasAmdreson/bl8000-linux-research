# Factory `device_add()` platform callback and initial uevent file — Image/source review

## Artifact identity and evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory `device_add` KALLSYMS VA: `0xffffff800887fad0`; saved exact-function evidence: `device-add-image-evidence-20261213.json` (651 instructions, pseudocode, exact-entry refs; SHA-256 `32e5f5f74686c830da2f2c0ec81be204866242a9b0eace90a1465d23b787ba25`).
- The bounded call chain examined here is factory `device_add()` → global `platform_notify` read/call gate → `sysfs_create_file_ns()` for `dev_attr_uevent` → `attrError` unwind.
- The factory global is exact KALLSYMS `platform_notify` at `0xffffff800a192b48`. Data-reference export `platform-notify-global-image-evidence-20261213.txt` records the `device_add()` read at `0xffffff800887fccc` and no other direct references found by that query.

## BSS initialization and what it proves

Factory KALLSYMS resolves `__bss_start` to `0xffffff8009fd6800` and `__bss_stop` to `0xffffff800a872b00`; `platform_notify` lies inside this interval. This is consistent with the Image base used by the entry review (`0xffffff8008080000`): offsets are respectively `0x1f56800`, `0x27f2b00`, and `0x2112b48`.

The saved raw Image listing `arm64-primary-entry.s` at offsets `0x1ba02c8–0x1ba02e0` computes the BSS start and end, sets the fill value to zero, and calls `__pi_memset` at `0x1ba02e0`. Active `arch/arm64/kernel/head.S:426–432` has the matching BSS clear. Thus the factory Image establishes a zero initial value for `platform_notify` after this clear.

The subsequent `device_add()` pseudocode at `0xffffff800887fccc–0xffffff800887fcf0` loads the pointer, tests it for NULL, and invokes it indirectly only when non-NULL (with the factory CFI check). This matches active `drivers/base/core.c:2573–2575`.

A second reference search reduces the remaining writer uncertainty. A read-only Ghidra scan of all defined instructions found 289 `ADRP` instructions targeting the page `0xffffff800a192000`; only one instruction sequence references offset `+0xb48`, the `device_add()` load above. Evidence: `platform-notify-defined-adrp-instructions-20261213.txt`, SHA-256 `6e2daa53792a95207edd1b1d529e082150a91635c70f3368eda74623c1a14b22`. An independent byte-level scan of the entire file-backed Image (from offset zero to `__bss_start`) also found 289 page hits and exactly one page-relative memory reference at `+0xb48`, a load at `0xffffff800887fccc`; it found no store. Evidence: `platform-notify-page-reference-scan-20261213.txt`. Other instructions use the neighboring `+0xb40` address, which KALLSYMS identifies as `defer_fw_devlink_count`; these do not overlap the 8-byte pointer at `+0xb48`.

The focused factory KALLSYMS query `platform-notify-acpi-writer-kallsyms-lookup-20261213.txt` (Image SHA above; 168,096 symbols) has no exact name containing `init_acpi`, `acpi_glue`, or `acpi_platform_notify`. Those are the active source's named ACPI installer/callback symbols (`drivers/acpi/glue.c:364–373`; the installer is called from `drivers/acpi/bus.c:1252`). Combined with the instruction/page scan, no direct factory Image writer was found. The query script also includes unrelated default PWM matches, which are not evidence about ACPI.

The bounded conclusion is that the factory Image zeroes this global and contains no direct page-relative store to its address among the scanned file-backed instructions or defined Ghidra instructions. That closes the ordinary direct-reference writer path at static scope. As usual for disassembly, an indirect alias constructed from a separately computed address is outside this search; no runtime state claim is made beyond the factory's visible static code.

## Initial uevent sysfs file edge

After the optional callback, factory `device_add()` calls exact KALLSYMS `sysfs_create_file_ns` at `0xffffff80084b1e8c` from call site `0xffffff800887fd3c`. The arguments represented in the saved pseudocode are the device kobject, the `uevent` attribute, and a NULL namespace. A nonzero return takes the `attrError` cleanup path; the success path continues to class symlink registration. This corresponds to active `drivers/base/core.c:2577–2579`, where `device_add()` calls `device_create_file(dev, &dev_attr_uevent)` and branches to `attrError` on error. In the factory Image the wrapper is compiled through to the sysfs primitive.

Active `fs/sysfs/file.c:323–333` checks the kobject, kernfs directory and attribute, obtains ownership, and forwards to `sysfs_add_file_mode_ns()`. The bounded wrapper body and argument mapping are now checked directly against the factory export; see `sysfs-create-file-ns-image-source-review-20261213.md`. The downstream `sysfs_add_file_mode_ns()` and ownership helpers have separate bounded reviews.

## Result and next evidence needed

The initial BSS value, absence of a direct Image writer, conditional callback gate, uevent-file call arguments, and caller error branch match the active source at bounded scope. No source discrepancy or patch is indicated. The indirect-alias limit is retained as a qualification, but the normal direct Image writer path is closed. Static only; no build, test, generated config, device action, boot, or flash.
