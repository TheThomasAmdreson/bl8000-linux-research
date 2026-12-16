# Factory FunctionFS callback pointer closure — 2026-12-05

## Artifact identity and method

The source bytes are the gzip-compressed stock kernel at
`build/usb-probe/stock/kernel`. Decompression produced 32,860,160 bytes with
SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`,
matching the factory Image identity used by the prior audits. The local
`analysis/scripts/extract_bl8000_kallsyms.py` verified all 168,096 symbols and
the kallsyms marker offsets against this exact image. The temporary uncompressed
copy and ELF wrapper live under `/tmp`; the retained records are
`functionfs-stock-kallsyms-20261205.txt`, `ffs-alloc-stock-disassembly-20261205.s`,
and `functionfs-stock-disassembly-20261205.s`.

## Factory callback installation

Factory `ffs_alloc` begins at VA `0xffffff8008cebe10` (Image offset
`0xc6be10`), immediately after a successful 288-byte allocation. At
`0xffffff8008cebe38..0x8cebe4c`, it forms the embedded `usb_function` pointer
by storing the name pointer and post-incrementing the object pointer by `0x38`.
The following instructions initialize the callback fields:

| `usb_function` field offset | Factory CFI thunk stored | Direct branch target | Active source assignment |
|---:|---:|---:|---|
| `+0x50` bind | `0xffffff800925b108` (`0x17ea52b8`) | `0xffffff8008cefbe8` `ffs_func_bind` | `f_fs.c:3511` |
| `+0x58` unbind | `0xffffff800925fce0` (`0x17ea4454`) | `0xffffff8008cf0e30` `ffs_func_unbind` | `f_fs.c:3512` |
| `+0x60` free_func | `0xffffff800925ffe8` (`0x17ea45e3`) | `0xffffff8008cf1774` `ffs_free` | `f_fs.c:3519` |
| `+0x70` set_alt | `0xffffff800925c714` (`0x17ea5233`) | `0xffffff8008cf0fe0` `ffs_func_set_alt` | `f_fs.c:3513` |
| `+0x80` disable | `0xffffff800925ffe0` (`0x17ea44e6`) | `0xffffff8008cf1378` `ffs_func_disable` | `f_fs.c:3514` |
| `+0x88` setup | `0xffffff800926730c` (`0x17ea2822`) | `0xffffff8008cf1394` `ffs_func_setup` | `f_fs.c:3515` |
| `+0x90` req_match | `0xffffff80092538f8` (`0x17ea7711`) | `0xffffff8008cf153c` `ffs_func_req_match` | `f_fs.c:3516` |
| `+0x98` suspend | `0xffffff8009260018` (`0x17ea4574`) | `0xffffff8008cf15e8` `ffs_func_suspend` | `f_fs.c:3517` |
| `+0xa0` resume | `0xffffff8009260004` (`0x17ea45aa`) | `0xffffff8008cf16ac` `ffs_func_resume` | `f_fs.c:3518` |

The offsets are relative to the embedded `struct usb_function`, whose address
is the allocated object plus `0x38`; they match the active layout in
`include/linux/usb/composite.h`. Each thunk's first AArch64 instruction is a
direct `B` and was decoded from the exact stock Image. In particular, the bind
thunk at `0xffffff800925b108` is entry 8 in `usb_add_function()`'s accepted CFI
target table already recorded in
`usb-add-function-cfi-bind-targets-20261205.txt`.

## Conclusion and limits

The exact factory `ffs_alloc` callback table is source-represented by active
`f_fs.c::ffs_alloc()`: all nine stored callbacks and their function-field
positions agree. This closes callback pointer installation and CFI admission
for FunctionFS at the static object boundary. It does not show that the
retained factory Android `adb` composition linked a FunctionFS gadget object
at the recorded USB configuration event: no ConfigFS function-link tree was
captured. The separate set-alt/endpoint state-flow review is documented in
`functionfs-set-alt-source-reconciliation-20261205.md`, and the first-bind
prologue through ep0 request setup is reconciled in
`functionfs-bind-prologue-source-review-20261205.md`, and the three descriptor
callbacks in `functionfs-descriptor-callback-source-reconciliation-20261205.md`.
The caller's VLA/traversal/error-unwind logic and mount/data path remain open.
The Ghidra direct function request timed out without evidence, so no pseudocode
or compiler-level parity claim is made. No build, test, flash, boot, reboot, or
device operation was performed.
