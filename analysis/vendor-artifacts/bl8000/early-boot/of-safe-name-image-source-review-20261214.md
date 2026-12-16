# Factory `safe_name()` vs active source

## Identity and evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
- Factory KALLSYMS identifies `safe_name` at
  `0xffffff8008e75e7c`; body ends `0xffffff8008e75f4b`.
- Saved-project Ghidra 12.2 read-only/no-analysis export with pseudocode and
  raw instructions: `of-safe-name-ghidra-readonly-20261214.txt`.
- Ghidra entry references: `of-safe-name-xrefs-ghidra-readonly-20261214.txt`.
- Same-Image KALLSYMS call-target map:
  `of-safe-name-targets-kallsyms-20261214.txt`.
- Active implementation: `drivers/of/kobj.c:40–60`; wrappers:
  `include/linux/sysfs.h:549–553` and `include/linux/kernfs.h:491–495`.

## Checked control flow

Factory `safe_name(kobj, orig_name)` and active source match in the reviewed
paths:

1. Begin with `name = orig_name` and suffix counter 1 in the Image (0 in C).
   Repeatedly search `kobj->sd` for the candidate. Factory calls
   `kernfs_find_and_get_ns(parent, name, NULL)` at
   `0xffffff8008e75ee0`; active source uses `sysfs_get_dirent()` which wraps
   `kernfs_find_and_get()` and then `kernfs_find_and_get_ns(..., NULL)`.
   Same-Image KALLSYMS confirms the exact factory target.
2. On collision, drop the kernfs reference (`kernfs_put`), free the previous
   allocated candidate if it differs from `orig_name` (`kfree`), and create
   the next candidate with `kasprintf(GFP_KERNEL, "%s#%i", orig_name, i)`.
   The factory's immediate is `0x6000c0`; the active source spells this as
   `GFP_KERNEL`. The exact format string is at `0xffffff80098c77d6`.
3. Both implementations perform at most 16 lookups: the original name and
   suffixes through `#15`. If all those names collide, both still create and
   return `#16` without a subsequent lookup of that candidate. This is the
   literal loop-bound behavior (`i < 16` in source versus counter reaching
   `0x11` in the Image), not a runtime observation.
4. With no collision, both duplicate the original name with `kstrdup`. After
   any collision, both print the duplicate-name warning and return the
   allocated suffix. Factory KALLSYMS resolves the target to `printk`; the
   exact Image string at `0xffffff8009999441` is
   byte `0x01` followed by ASCII `4` and then `Duplicate name in %s, renamed
   to "%s"\\n`, consistent with the source `pr_warn()` level prefix and
   format.

No source discrepancy was found; no source patch was made. This closes only
the name-selection helper. It does not prove that the name collided, that the
allocation succeeded, or that the caller ran during boot or attempt #103.
Deeper kernfs lookup/refcount and allocator internals are not re-proven here;
the helper is compared at its direct API boundary. Source hashes:
`drivers/of/kobj.c` `eaa187d86c6817c2bfb7c55fb8e51075011191303961e9cf926e521142dcb9de`,
`include/linux/sysfs.h` `d49b7d8751075515152ed062763246b1ef6ddd7b3166a2b2aaa597acad1ec73d`,
`include/linux/kernfs.h` `5db0ef372452de93c6fb288615ba4e69888245482ce1b139afe3fd190bf521ee`.

Checklist row 66 remains Partial for wider MTU3/xHCI/USB closure. Next select
another open factory-backed branch from the current checklist and address
index. Static only; no build, test, config generation, device access, boot,
or flash.
