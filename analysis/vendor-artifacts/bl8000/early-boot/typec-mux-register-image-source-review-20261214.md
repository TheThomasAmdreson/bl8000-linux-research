# Factory `typec_mux_register()` Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory body: `typec_mux_register`, VA `0xffffff8008cfe324` through
`0xffffff8008cfe40c` (end-exclusive).  
Saved raw listing SHA-256:
`c2e4255debdf0437be7876b7ff8d82ea734081c4e8b1dbe2576122797e6a83cd`.  
Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/typec/mux.c`
SHA-256 `5eb6174fde74efcf6ccd6b1676bca87a1f9682b38ef62f272e627e4c83d035b2`;
header `include/linux/usb/typec_mux.h` SHA-256
`edcdea916aefa1d8107e8d83fc40852a64e128726f4fa96e19a376f12338c571`.

## Evidence used and missing facets

The saved complete raw instruction listing is
`typec-mux-register-stock-disassembly-20261203.s`. Before this review the
address-keyed index had no entry for this VA, although the listing was already
present. The listing contains the complete 59-instruction body. It is enough
for this control-flow and field-store comparison when combined with existing
KALLSYMS target mappings and active declarations. A direct Ghidra export was
not needed. Exact incoming-reference inventory and a decompiler pseudocode
export were not requested: neither is needed to resolve this function's
branches or compare its visible arguments/stores. No table lookup is involved.

Resolved call sites in the saved body:

| Factory VA | Resolved operation | Basis |
|---|---|---|
| `0xffffff80083ecddc` | `kmem_cache_alloc_trace` | Existing allocator/KALLSYMS review |
| `0xffffff800887f944` | `device_initialize` | Existing exact-entry Image export/review |
| `0xffffff800887fa58` | `dev_set_name` | `device-add-private-name-kallsyms-lookup-20261213.txt` |
| `0xffffff800887fad0` | `device_add` | Same saved KALLSYMS lookup |
| `0xffffff8008882708` | `_dev_err` | Existing exact target lookup |
| `0xffffff800887efd8` | `put_device` | `device-add-class-klist-callback-image-source-review-20261213.md` |

The caller-side `(parent, descriptor)` ABI and generic registration target are
also visible in the saved MTK Type-C probe listings and documented in
`typec-mux-probe-error-unwind-correction-20261205.md`.

## Checked factory behavior and source comparison

The Image rejects a null descriptor or a null callback at descriptor offset
`+8`, returning `ERR_PTR(-EINVAL)`. It calls
`kmem_cache_alloc_trace(cache, 0x6080c0, 0x3c0)`; in this source tree the flags
are `GFP_KERNEL | __GFP_ZERO`. A null allocation returns `ERR_PTR(-ENOMEM)`.
It copies descriptor fields at `+0` (fwnode), `+8` (set callback), and `+16`
(driver data) into the registered object/device. The callback store is at
object `+0x3b8`; device fields written by the Image are parent `+0`, type
`+0x78`, driver data `+0xb8`, fwnode `+0x300`, and class `+0x348`. The class
pointer is the shared `typec_mux_class`; the type pointer is the `mode_switch`
device type. Exact pointer bytes and referenced names are retained in
`typec-register-class-and-device-type-image-data-20261214.txt`. This field assignment is distinguished by the active `struct
device` declaration and the Image-backed `device_add()` field map, not inferred
from the destination values alone.

The Image then calls `device_initialize()`, assigns the parent and descriptor
fields, derives the parent name with the `init_name`-then-kobject-name rule,
and calls `dev_set_name(mux, "%s-mux", parent_name)` followed by
`device_add(mux)`. The active inline `dev_name()` has the same `init_name`
fallback. If `device_add()` fails, the Image logs against the parent, calls
`put_device(mux)`, and returns `ERR_PTR(original_errno)`; otherwise it returns
the mux handle. No extra validation of fwnode or driver data is present.

This matches active `mux.c:308-340` and the descriptor/object declarations in
`include/linux/usb/typec_mux.h:42-65`: null/set validation, zeroed allocation,
callback and device-field assignments, initialization, naming, add, error
release and return all follow the same order. No confirmed source discrepancy
was found and no source patch was made.

## Limits

This establishes bounded source-semantic parity for this registration body,
not compiled candidate ABI/layout parity, successful allocation or device
registration at runtime, or complete Type-C/role-source closure. The literal
field offsets are observations from this factory Image; the active source
comparison is by declared fields and control flow, not by a newly compiled
object. Checklist row 68 remains Partial. Static audit only; no build, test,
configuration generation, device access, boot, or flash was performed.
