# BL8000 `unflatten_device_tree` review

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS VA: `0xffffff8009c82d1c`; bounded Image offsets `0x1c02d1c..0x1c02d64`.
- Listing: `unflatten-device-tree-stock-disassembly-20261202.s`.
- Exact direct target: `__unflatten_device_tree` at VA `0xffffff8008e766e4` (Image offset `0xdf66e4`).

## Recovered call contract

The Image loads `initial_boot_params` into x0, passes `NULL` as parent (x1), the address of global `of_root` in x2, an init-memory allocator in x3, and `false` in w4 to `__unflatten_device_tree`. This agrees with `drivers/of/fdt.c::unflatten_device_tree()` in the active reconstruction. After that call, the Image passes the same allocator as x0 to exact KALLSYMS `of_alias_scan` at VA `0xffffff8008e71ab0` (Image offset `0xdf1ab0`). The Image function returns after it. Exact lookup and adjacent symbol `of_alias_get_id` are retained in `unflatten-kallsyms-20261202.txt`.

The active source has a subsequent `unittest_unflatten_overlay_base()` call; factory config has `CONFIG_OF_UNITTEST` unset, so the header's compile-time inline implementation is empty and no runtime call is expected in this Image. This is consistent with the emitted function ending immediately after the alias-scan call.

## Scope

This closes the factory caller's unflatten/alias setup order and key arguments. It does not audit `__unflatten_device_tree`'s parser/allocation internals here, alias property contents in #103, or subsequent device population/binding. The #103 FDT remains unidentified. No build, test, device access, or flash was performed.
