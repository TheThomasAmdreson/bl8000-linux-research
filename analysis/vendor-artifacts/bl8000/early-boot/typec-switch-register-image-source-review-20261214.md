# Factory `typec_switch_register()` Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory body: `typec_switch_register`, VA `0xffffff8008cfe008` through
`0xffffff8008cfe0f0` (end-exclusive `0xffffff8008cfe0f4`).  
Saved raw listing SHA-256:
`0b7043247db41178ba32c5003d46fd05bc2b67dd8d9ee1d1e8e8c2796390a3d4`.  
Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/typec/mux.c`
SHA-256 `5eb6174fde74efcf6ccd6b1676bca87a1f9682b38ef62f272e627e4c83d035b2`;
header `include/linux/usb/typec_mux.h` SHA-256
`edcdea916aefa1d8107e8d83fc40852a64e128726f4fa96e19a376f12338c571`.

## Evidence facets

The saved complete raw listing is
`typec-switch-register-stock-disassembly-20261203.s` (59 instructions).
Exact call targets are mapped by the adjacent mux registration review and
existing allocator, device-initialization, device-name, device-add, logging,
and `put_device()` reviews. No direct Ghidra export was needed for the body
comparison. This address was not previously in the address index. A complete
incoming-reference list, decompiler output, and a table export are not needed
to decide this body's validation, stores, registration, and error branches;
no table is consulted.

The static pointer values distinguish the shared class from each child device
type. The Image's class registered from `typec_init` at
`0xffffff8009c7b634` is named `typec_mux` and is the `dev.class` field at
`+0x348`. The factory `typec_switch_register()` stores the `orientation_switch`
device type in `dev.type` at `+0x78`; `typec_mux_register()` stores the
`mode_switch` device type there. The two device-type name pointers and their
separate data objects were checked directly in the hashed Image and saved in
`typec-register-class-and-device-type-image-data-20261214.txt`. This resolves
the apparent difference between the two field values without treating a
device-type pointer as a class pointer.

## Factory behavior compared with source

The Image rejects a null descriptor or null set callback at descriptor `+8`
with `ERR_PTR(-EINVAL)`. It allocates `0x3c0` zeroed bytes through
`kmem_cache_alloc_trace` with flags `0x6080c0` (`GFP_KERNEL | __GFP_ZERO` in
this tree); allocation failure returns `ERR_PTR(-ENOMEM)`. It stores the set
callback at object `+0x3b8`, calls `device_initialize()`, then assigns parent
`+0`, fwnode `+0x300`, driver data `+0xb8`, shared class `+0x348`, and the
`orientation_switch` device type `+0x78` from the descriptor/static data.

It chooses the parent's `init_name` with the kobject-name fallback, calls
`dev_set_name(sw, "%s-switch", parent_name)`, then calls `device_add(sw)`. A
nonzero add result is logged against the parent; `put_device(sw)` runs and the
original error is returned as an error pointer. Success returns the switch
handle. Active `mux.c:118-151` follows the same checks, zeroed allocation,
field order, shared class/device type assignment, name, add, cleanup and return.
The active descriptor declaration at `include/linux/usb/typec_mux.h:26-30`
has the Image-observed `{fwnode, set, drvdata}` order.

No source discrepancy or patch was found. The separate MTK wrapper's
normalization of a generic registration error to `-EINVAL` is already covered
by `mtk-typec-switch-register-error-normalization-image-source-review-20261213.md`;
it is not part of this generic function's return contract.

## Limits

This is bounded static control-flow and source-semantic parity, not compiled
candidate layout/CFI proof, class registration success, or runtime device
registration. The exact class/device-type values and field offsets are factory
Image observations; no build or runtime operation was performed. USB role
row 68 remains Partial.
