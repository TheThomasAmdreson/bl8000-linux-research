# Factory `__of_add_property_sysfs()` vs active source

## Scope and identity

This is a bounded static comparison of the factory helper called by MTU3's
gadget-ready property path. Factory authority is the BL8000 Image, not sibling
device source or the #103 runtime attempt.

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
- Factory KALLSYMS names the function `__of_add_property_sysfs` at
  `0xffffff8008e75d90`, and `of_add_property` at `0xffffff8008e71754`.
- Exact function export: `of-add-property-sysfs-helper-ghidra-readonly-20261214.txt`.
  Exact-entry Ghidra references:
  `of-add-property-sysfs-helper-xrefs-ghidra-readonly-20261214.txt`.
- The helper's Ghidra body ends at `0xffffff8008e75e77` because Ghidra treats
  the warning `BRK` as terminal. The following 4-byte word at
  `0xffffff8008e75e78` was read from the same hash-verified Image and is
  `f4ffff17` (AArch64 `b 0xffffff8008e75e48`); this branch rejoins the helper's
  shared return epilogue. Raw-byte note:
  `of-add-property-sysfs-helper-post-brk-image-bytes-20261214.txt`.
- Same-Image KALLSYMS mapping of all relevant call/data targets:
  `of-add-property-sysfs-helper-targets-kallsyms-20261214.txt`.

## Factory branches and source correspondence

Factory code at `0xffffff8008e75d90–0xffffff8008e75e78` matches
`drivers/of/kobj.c:63–89` in the paths checked:

1. At `0xffffff8008e75dc0`, factory calls `strncmp` (`0xffffff800808c904`)
   for 9 bytes against the exact Image string `security-` at
   `0xffffff8009913dde`. Active source uses
   `strncmp(pp->name, "security-", 9) == 0`.
2. Factory skips attribute creation if `np == NULL`, global `of_kset` at
   `0xffffff800a864350` is NULL, or bit 1 at `np + 0xbc` is clear. Active
   source checks `!of_kset || !of_node_is_attached(np)`; the latter is
   `np && np->kobj.state_in_sysfs` in `kobj.c:14–17`. The prior factory-backed
   device-node layout places the embedded kobject at `np + 0x80`; bit 1 of
   `state_in_sysfs` at kobject offset `0x3c` therefore gives `np + 0xbc`.
   This is the attached-to-sysfs condition, not evidence that the branch was
   taken at runtime.
3. On the active branch, factory calls exact KALLSYMS `safe_name` at
   `0xffffff8008e75e7c` with `&np->kobj` and `pp->name`; stores the returned
   name in the embedded binary attribute; sets mode `0400` for the secure
   prefix and `0444` otherwise; sets size 0 for secure properties and
   `pp->length` otherwise; and stores the `of_node_property_read` CFI thunk
   (`0xffffff8009268b00`) as read callback. These match `kobj.c:77–82`.
4. Factory calls `sysfs_create_bin_file` at `0xffffff80084b2340`, matching
   `kobj.c:84`. On zero result it returns zero. On nonzero result it calls
   `__warn_printk` (`0xffffff800822cd44`), emits `BRK #0x800`, and the
   out-of-Ghidra-body branch at `0xffffff8008e75e78` rejoins the return
   epilogue with the saved result. This matches the control flow of
   `WARN(rc, ...)` followed by `return rc` in source. The warning-table record
   and runtime exception-handler behavior were not independently inspected;
   no claim is made about whether a particular registration failure occurred
   or how a device would recover from it.

## Conclusion and limits

No source discrepancy was found in the reviewed helper branches; no source
patch was made. Active source hash `drivers/of/kobj.c`:
`eaa187d86c6817c2bfb7c55fb8e51075011191303961e9cf926e521142dcb9de`.
Relevant source files and checksums were inspected locally, including
`include/linux/sysfs.h`, `include/linux/kobject.h`,
`include/asm-generic/bug.h`, and `arch/arm64/include/asm/bug.h`.

The archived autoconf has `CONFIG_SYSFS`, `CONFIG_OF_KOBJ`, and `CONFIG_BUG`
enabled; `CONFIG_DEBUG_LOCK_ALLOC` and `CONFIG_OF_DYNAMIC` are not defined.
Its provenance is not cryptographically bound to this Image, so it is only
supporting context. `safe_name()` and the `sysfs_create_bin_file()` wrapper
and ops-selection path now have separate focused comparisons in
`of-safe-name-image-source-review-20261214.md` and
`sysfs-create-bin-file-image-source-review-20261214.md`. The deeper
`__kernfs_create_file()` internals, warning-table entry, and runtime state are
outside these helper comparisons.
The factory caller export shows that `of_add_property()` reaches this helper
after appending a new property; a duplicate-name return does not take this
sysfs-add path. This does not establish that the caller or helper executed
during boot or attempt #103.

Checklist row 66 remains Partial because wider MTU3/xHCI and USB provider
closure is unfinished. Next select another open branch from the current
checklist and address index. Static audit only; no build, test, config
generation, device access, boot, or flash.
