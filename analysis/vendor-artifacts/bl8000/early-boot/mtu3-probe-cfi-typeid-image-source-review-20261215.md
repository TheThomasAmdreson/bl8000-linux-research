# MTU3 probe CFI type-id and checker leaf — bounded closure

Date: 2026-12-15  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active source tree: `sources/linux-4.19.191-stock-reconstruction`

## Checked callback chain

This review follows the built-in MTU3 probe callback through its factory
indirect-call CFI check:

1. Factory `platform_drv_probe` (`0xffffff80088897b0`) loads its outer
   `platform_driver.probe` slot at `0xffffff800888982c..0xffffff8008889830`
   and checks/calls it indirectly. At the CFI callsite
   `0xffffff8008889874..0xffffff8008889890`, it passes type ID
   `0xcaa8ce70472f848f` in x0 and the callback pointer in x1 to
   `__cfi_slowpath` (`0xffffff8008372bc8`). Export:
   `platform-drv-probe-ghidra-readonly-export-20261212.txt`, SHA-256
   `52993008f0fa3f24750ad17c7dc4b3725801945ae8e8ed4cbce96b1317cd4f2d`.
2. Factory `mtu3_driver` (`0xffffff8009e95898`) stores
   `0xffffff800926f470` in its outer `.probe` slot. Exact KALLSYMS names this
   `mtu3_probe$3b0e3d99929c94bf1a9222bcb8a5e054.cfi_jt`; the stub branches to
   `mtu3_probe` at `0xffffff8008ca2b8c`. Bytes and structure mapping are
   retained in `usb-driver-sync-probe-object-bytes-20261212.hex` and
   `mtu3-system-pm-callback-registration-image-data-crosscheck-20261211.md`.
3. Factory `__platform_driver_register` (`0xffffff8008889768`) installs
   generic `platform_drv_probe` into the embedded `device_driver.probe` slot
   at outer `platform_driver +0x60`. It does not write the outer `.probe`
   slot at `+0`; its raw/pseudocode evidence is
   `platform-driver-register-ghidra-evidence-20261215.txt`. Active
   `drivers/base/platform.c:635–649` has the same field assignments (SHA-256
   `a93d022205066fb569b9cb2fad095179238a0722f7f3ba1aa902edcac165cc9a`).

## Exact factory `__cfi_check` branch

Exact factory KALLSYMS identifies `0xffffff8008194000` as `__cfi_check`. In
its saved read-only body, the matching type ID is compared at
`0xffffff80081c5d14..0xffffff80081c5d28`; equality reaches the target check at
`0xffffff80081f7f74`.

The target-check leaf decodes as:

```text
adrp x8, page(0xffffff800926f000)
add  x8, x8, #0xac
sub  x8, x1, x8
ror  x8, x8, #2
cmp  x8, #0x1c8
b.cc success
```

The ADRP immediate uses `immhi` in instruction bits 23:5 and `immlo` in bits
30:29. Decoding the exact Image word `0x900083c8` therefore gives page
`0xffffff800926f000`; adding `0xac` yields target-group base
`0xffffff800926f0ac`. The prior draft of this review reversed the ADRP
immediate fields and incorrectly reported base `0xffffff80086150ac`; that
calculation was wrong and is superseded here.

The MTU3 thunk pointer `0xffffff800926f470` is `0x3c4` bytes (`241` four-byte
entries) after the base. The leaf rotates the aligned difference to `0xf1`,
which is below its `0x1c8` entry limit. Thus the exact factory type-ID branch
accepts the statically stored MTU3 CFI thunk and returns through the success
tail. A different target or type ID reaches the failure edge through
`0xffffff80081f9894` → `__cfi_check_fail` (`0xffffff8008372d08`).

The complete checker body, raw instructions and Ghidra refs are retained in
`cfi-checker-ghidra-readonly-20261215.log`, SHA-256
`91caf98e0bc5a4c9ce17e89e7f49243aeb8fbd16b0ece3ebcb3d0afd2896f6eb`.
Whole-function pseudocode remains unavailable because Ghidra reports
`Flow exceeded maximum allowable instructions`; only the bounded leaf was
reconstructed from raw instructions.

## CFI module-shadow selection context

To identify which checker path applies to built-in MTU3, a single additional
read-only Ghidra pass exported `cfi_module_add` (`0xffffff80083728dc`),
`update_shadow.llvm.17117754164982330233` (`0xffffff80083728f8`), and
`cfi_module_remove` (`0xffffff8008372b4c`), plus the `load_module` and
`free_module` callsite windows. Evidence:

- `cfi-module-shadow-ghidra-readonly-20261215.log`, SHA-256
  `01cf19728aaf68a6bb71ad64ccf3cd458519560562fd9f54e3e6440a5579fa70`;
- `cfi-module-add-callsite-windows-ghidra-readonly-20261215.log`, SHA-256
  `9c1427aa06c292a0abe54a441c54f0c7f3671203c22992c6fd800666942ffe4f`;
- exact Image identity lookups in
  `cfi-module-shadow-kallsyms-lookup-20261215.txt` and
  `cfi-module-add-callers-kallsyms-lookup-20261215.txt`.

The Image's `cfi_module_add`/remove wrappers call `update_shadow` with module
address bounds and add/remove callbacks. `update_shadow` stores the supplied
min/max bounds in a new shadow object, initializes entries to `0xffff`,
populates module pages, and publishes the new pointer under the retained
shadow lock. Factory `load_module` supplies the add callback at
`0xffffff80082f2a74`; factory `free_module` supplies the remove callback at
`0xffffff80082eff50`. This is the module shadow, not a rewrite of the built-in
MTU3 callback pointer.

In `__cfi_slowpath`, an address outside the current module-shadow bounds
continues to `__module_address()`; when no module owns the address, the Image
falls back to the kernel `__cfi_check` address. The MTU3 thunk is a static
factory Image address in `mtu3_driver`, not a module allocation; this is the
built-in callback route checked above. This closes the earlier concern that
the checker selected for a module page might differ from the kernel checker.
Exact factory KALLSYMS maps the fallback lookup target
`0xffffff80082eea98` to `__module_address`; the lookup is retained in
`cfi-slowpath-module-address-kallsyms-lookup-20261215.txt`. The fallback ADRP
at `0xffffff8008372cc4` independently decodes to the exact kernel checker
`0xffffff8008194000`.

## Source correspondence and limits

The active C wrapper `drv->probe(dev)` and registration field layout match
the checked factory dispatch. The exact type-ID leaf accepts the factory
MTU3 CFI thunk. No source discrepancy or patch is indicated for this edge.
This is static code/data correspondence; it does not prove a particular
runtime MTU3 probe ran or that it completed successfully. Factory Android
Clang 11 ThinLTO/CFI source and build integration remain a separate unresolved
source-closure item in
`factory-clang-lto-cfi-source-closure-gap-20261215.md`.

No build, test, generated config, device operation, boot, flash, or pstore
attribution was performed. Next CFI work is recovering authenticated Android
4.19 compiler/runtime source and build support; do not infer a runtime CFI
failure from the earlier incorrect ADRP decode.
