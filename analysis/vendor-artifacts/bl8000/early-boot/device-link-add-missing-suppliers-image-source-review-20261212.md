# `device_link_add_missing_supplier_links()` — factory Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Image symbol: `device_link_add_missing_supplier_links`, offset `0x7ff158`; the function is called by the inlined `device_add()` fw_devlink block when the pause count is zero.  
Saved raw listing: `device-link-add-missing-supplier-links-stock-disassembly-20261201.s`, SHA-256 `a7548fd7aec9a5a7b85557d25f5816c252150a1b91245917ef2edd9466b57ef2`.  
Active source: `drivers/base/core.c`, SHA-256 `eb1ee88663ebe01a35ca9b14ba7ce3220a912e948e86aed64c683658eb822f71`; selected body lines 531–545. `include/linux/fwnode.h` SHA-256 `110ddea46ab5af714e10cffab543e0e6dd10a01de284a25d2233fe30dfc4389b`.

## Evidence availability

The saved listing contains the complete 0x7ff158–0x7ff248 body, including raw
instructions for the callback and list-removal branches. It is enough to map
the selected body; no new Ghidra export was needed. No table is read by this
function. The function entry and callers are recorded in the existing
driver-core Image report/listings. The firmware-node callback ABI and CFI
thunk identity are also recorded there.

## Instruction-to-source map

| Image offsets | Observed behavior | Active source correspondence | Match |
|---|---|---|---|
| `0x7ff16c..0x7ff184` | Lock `wfs_lock` at image global offset `0x1da8598`; load `wait_for_suppliers` head at `0x1da8690`; empty list unlocks/returns | `core.c:535–537`, `544` | Yes |
| `0x7ff1a8..0x7ff1c0` | For current `needs_suppliers` node (`node=dev+0xe0`), read `dev->fwnode` (`node+0x220`, hence `dev+0x300`), cache the next list node, then fetch `fwnode->ops->add_links` (`ops+0x78`) | `core.c:536–538`; callback declaration `fwnode.h:109–110` | Yes |
| `0x7ff198` / `0x7ff1dc..0x7ff1e0` | Missing fwnode, ops or callback yields the non-`-ENODEV` failure path and clears `need_for_probe` at `dev+0x100`; a callback's nonzero result other than `-ENODEV` reaches the same flag clear | `fwnode_call_int_op()` returns `-EINVAL` for null fwnode or `-ENXIO` for missing op (`fwnode.h:115–118`); `core.c:538–543` | Yes |
| `0x7ff1c4..0x7ff1d0`, `0x7ff204..0x7ff228` | The OF callback CFI thunk at `0x11dab44` takes a direct indirect-call path; other callback pointers go through `__cfi_slowpath` with a type hash before callback dispatch | The callback is `fwnode_call_int_op(dev->fwnode, add_links, dev)` at `core.c:538`; the OF thunk/body identity is mapped in `android-sync-state-driver-core-source-gap-20261201.md` | Yes |
| `0x7ff1d4..0x7ff1dc` | `-ENODEV` keeps the entry on the wait list and leaves `need_for_probe` unchanged; any other nonzero error clears `need_for_probe` | `core.c:541–543` | Yes |
| `0x7ff1e0..0x7ff200` | Zero removes `needs_suppliers` using the validated list-delete helper, reinitializes the node to point to itself, then continues with the cached next entry | `core.c:539–540`; loop at `core.c:536–543` | Yes |
| `0x7ff22c..0x7ff248` | Unlock `wfs_lock` and return after list traversal | `core.c:544–545` | Yes |

## Conclusion and limits

The active implementation matches the factory Image for wait-list traversal,
fwnode callback dispatch, CFI-specialized OF thunk handling, return-code
classification, `need_for_probe` state, successful list removal and lock
release. No source change is warranted.

This verifies the generic retry helper when a potential supplier appears. It
does not prove any particular callback's runtime return value, supplier graph,
or consumer probe outcome. Those are not needed to establish this function's
factory source semantics. Broader `device_link_add()` and OF supplier parser
branches remain separately scoped. No conclusion depends on attempt #103. No
build, test, config generation, device action, boot or flash was performed.
