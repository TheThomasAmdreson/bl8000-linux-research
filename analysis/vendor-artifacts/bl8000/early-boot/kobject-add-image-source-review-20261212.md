# `kobject_add()` wrapper — factory Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Function entry: Image offset `0x11ac60c`, VA `0xffffff800922c60c`. Ghidra retains the body under `FUN_ffffff800922c60c`; the `device_add()` call at VA `0xffffff800887fcb0` and source flow identify it as `kobject_add()`.  
Active source: `lib/kobject.c:410–431`, SHA-256 `b597d6ef723195b1c08b2fd9fadb149b3fa25593911431ebb8d8a5d583c3a31f`.

## Evidence

The saved `device_add()` listing had the direct caller, but the address index
had no body, pseudocode or entry xrefs for this callee. A single-function,
read-only/no-analysis export from the saved Ghidra 12.2 project returned 60
instructions and 19 incoming references (18 calls, 1 data). Saved artifacts:
`kobject-add-image-export-20261212.json`,
`kobject-add-stock-disassembly-20261212.s`,
`kobject-add-stock-xrefs-20261212.tsv`, and
`kobject-add-stock-pseudocode-20261212.c`. JSON SHA-256:
`6f30dca1cdef25c92e51978a7386884892d90a6b559652c328f6465ed3284c20`.

## Checked wrapper behavior

| Factory Image | Active source | Result |
|---|---|---|
| Null `kobj` returns `-EINVAL` | `kobject_add()` lines 416–417 | Match. |
| Test `state_initialized` bit 0 at `kobj+0x3c`; if clear, emit the error/dump-stack path and return `-EINVAL` | `kobject_add()` lines 419–424 | Match. The saved candidate layout places this bit at the expected kobject-relative offset; this is layout corroboration, not compiled-object parity. |
| On initialized object, pass `(kobj, parent, fmt, va_list)` to `kobject_add_varg`, end the varargs scope, and return its result | `kobject_add()` lines 425–429; `kobject_add_varg()` lines 370–383 | Match at wrapper/control-flow scope. The Image inlines `kobject_add_varg()`'s name/parent setup and direct call to `kobject_add_internal()`. |

For the specific `device_add()` call, Image passes `fmt=NULL` after setting
`dev->kobj.name`. Active `kobject_set_name_vargs()` returns success without
changing that existing name when `fmt` is NULL (`lib/kobject.c:273–280`), then
`kobject_add_varg()` installs the selected parent and calls
`kobject_add_internal()`. This agrees with the observed caller arguments and
the Image wrapper path.

## Boundary

This closes only the public wrapper and its null/initialized/name/parent
dispatch semantics. The called `kobject_add_internal()` body at
`0xffffff800922d2fc` performs the actual kset/sysfs registration and rollback;
its 279-instruction Image body remains a separate open comparison. No source
discrepancy or patch is indicated by this wrapper review. No build, test,
config generation, device action, boot or flash was performed.
