# Factory FunctionFS VLA ownership and unbind/error unwind — 2026-12-05

## Evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
`ffs_func_unbind` is bounded by exact KALLSYMS at
`0xffffff8008cf0e30..0xffffff8008cf0fe0`; its CFI thunk is at
`0xffffff800925fce0`. Raw instructions are in
`functionfs-stock-disassembly-20261205.s`. Active source references are
`drivers/usb/gadget/u_f.h` VLA macros and `drivers/usb/gadget/function/f_fs.c`
at `_ffs_func_bind()` (2990 onward), `ffs_func_bind()` (3142 onward), and
`ffs_func_unbind()` (3455 onward).

## VLA allocation and ownership reconstructed from source

`vla_group(d)` starts its running size at zero. Each following
`vla_item_with_sz` aligns the current offset to that item's `__alignof__`,
computes `array_size(count, sizeof(type))`, and checked-adds the byte count.
The declared item order is:

1. `eps[ffs->eps_count]`
2. optional full-speed descriptor pointer array of `fs_descs_count + 1`
3. optional high-speed descriptor pointer array of `hs_descs_count + 1`
4. optional super-speed descriptor pointer array of `ss_descs_count + 1`
5. `short inums[interfaces_count]`
6. optional OS-descriptor table, compatible-ID blocks (`16` bytes/interface),
   and OS descriptor objects when `cdev->use_os_string`
7. property objects, property-name bytes, and property-data bytes using the
   stored extended-property counts/lengths
8. copied raw descriptor bytes (`raw_descs_length`)

The allocation is zeroed with one `kzalloc(vla_group_size(d), GFP_KERNEL)`.
Because `eps` is the first aligned item, its VLA offset is zero; assigning
`func->eps = vla_ptr(..., eps)` therefore makes `func->eps` the allocation
base. The source explicitly uses this fact: descriptors, endpoint state,
interface numbers and OS-descriptor storage share one allocation, later freed
with one `kfree(func->eps)`. Exact runtime offsets vary with descriptor counts
and OS-string state; this report does not assign fixed offsets.

## Factory Image `unbind` flow

The Image body at `0xffffff8008cf0e30` agrees with the active cleanup order:

- If this FFS function is the currently active `ffs->func`, call the endpoint
  disable routine and clear that active-function pointer.
- Decrement the options reference count. On the final reference, run the
  FunctionFS data unbind/teardown sequence before per-function allocations are
  released.
- Iterate the configured endpoint count. For each endpoint with both endpoint
  and request pointers, call the request-free path; clear the request pointer
  and advance by `0x30` bytes. That stride agrees with the AArch64 source
  layout of `struct ffs_ep` (48 bytes).
- Free the allocation through the `func->eps` base pointer, then clear the
  endpoint pointer, all speed descriptor pointers, and interface-number
  pointer before posting the UNBIND event.

This establishes one-allocation ownership and successful-unbind cleanup. It
does not prove a runtime execution of the path on the captured boot.

## Bind failure path and framework unwind

In active `f_fs.c`, `_ffs_func_bind()` returns from its `error:` label without
freeing `func->eps` or walking already allocated endpoint requests. The
`ffs_func_bind()` wrapper only reduces `ffs_opts->refcnt`, and may unbind the
shared `ffs_data` on the last reference. It does not call
`ffs_func_unbind()`.

The exact factory `usb_add_function()` Image span
`0xffffff8008cd05fc..0xffffff8008cd08c4` confirms the generic source behavior:
on a negative bind return it removes the function node and clears
`function->config`. Its exact disassembly/source comparison is
`usb-add-function-source-review-20261202.md`.

The exact factory `configfs_composite_bind()` Image span
`0xffffff8008cd72bc..0xffffff8008cd7638` then restores that failed function to
`cfg->func_list` and calls `purge_configs_funcs()`. That purge walks only
`c->functions`, where the failed function is no longer linked; it unbinds
earlier successfully bound functions but not the failed FunctionFS instance.
The source comparison and Image listing are
`configfs-composite-bind-source-review-20261202.md` and
`configfs-composite-bind-stock-disassembly-20261202.s`. Therefore, a failure
after VLA/request allocation can leave per-function storage and requests
without the normal `ffs_func_unbind()` cleanup. This is a statically
reconstructed failure-path hazard, not a claim that the factory ADB bind
encountered it. No reconstruction behavior has been changed.

## Remaining limits

The allocation layout is source-defined and count-dependent; recovering exact
numeric runtime offsets would require the corresponding captured FFS counts
and OS-string state. Image-level size/order/alignment arithmetic is now
cross-checked below; the generic composite bind-failure caller/unwind has been
reconciled as described above.
No build, test, phone operation, flash, boot, or reboot was performed.

### Image VLA arithmetic cross-check (2026-12-05)

Revisited the size calculation in `ffs_func_bind` at
`0xffffff8008cefd6c..0xffffff8008cefe78` and the offset setup which follows
the allocation. The raw Image listing shows this allocation as `__kmalloc`
with `0x006080c0 | 0x8000` (`GFP_KERNEL | __GFP_ZERO`); the active `kzalloc`
wrapper supplies the same zeroing behavior.

The register arithmetic maps to the source items in declaration order:

- `eps_count * 0x30` bytes for `struct ffs_ep[]`; Image reads `eps_count` at
  `ffs_data+0x138` in this build and scales it by the 48-byte stride. The active
  `struct ffs_ep` is 48 bytes on AArch64: three pointer fields, endpoint and
  request pointers, a byte number, and an aligned integer status.
- For each nonempty speed descriptor set, `(descriptor_count + 1) * 8` bytes
  for its pointer array. The Image uses conditional increment and 8-byte
  scaling for the full-, high-, and super-speed counts.
- `interfaces_count * 2` bytes for the `short` interface-number map; Image
  reads `interfaces_count` at `ffs_data+0x136` in this build.
- If `cdev->use_os_string` is set, three per-interface regions: 16-byte
  `usb_os_desc_table`, 16-byte compatible-ID block, and 0xb8-byte
  `usb_os_desc`. The Image's multiply by `0xb8`, two multiplies by 16, and
  OS-string conditional select agree with the active declarations.
- `ext_prop_count * 0x80` bytes for `usb_os_desc_ext_prop`, then the stored
  property-name and property-data byte lengths. The Image's `lsl #7` and
  subsequent additions match the active structure and lengths.
- The raw descriptor byte count is added last. The Image aligns the interface
  map's end to the next 8-byte boundary before pointer-aligned OS regions,
  matching `vla_item_with_sz()`'s per-item alignment. Later pointer setup
  uses these same computed boundaries for `eps`, speed arrays, `inums`, OS
  tables, properties, and raw descriptors.

The Image's checked size arithmetic has overflow/sentinel branches before
allocation; the source macros use `array_size()` and
`check_add_overflow()` for those same products and cumulative offsets. The
Image returns `-ENOMEM` if the one-chunk zeroed allocation fails. This closes
the semantic VLA size/order/alignment comparison against the active source.
It does not recover the exact #103 runtime offsets (the descriptor counts and
OS-string state for that capture are not established), nor does it claim
selected-compiler byte parity.
