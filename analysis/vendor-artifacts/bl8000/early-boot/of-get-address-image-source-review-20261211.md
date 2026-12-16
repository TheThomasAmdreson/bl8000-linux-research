# `of_get_address()` exact Image/source review

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Evidence identity

- Image KALLSYMS: `of_get_address` at `0xffffff8008e7773c` (Image offset
  `0xdf773c`).
- Exact saved Ghidra export from persistent project, read-only/noanalysis:
  `of-get-address-image-export-20261211.txt`, SHA-256
  `1f84ea27e8aaf496ef923eb21633373a4ae196c7bb322b65fa2667a999399743`.
- Active implementation:
  `sources/linux-4.19.191-stock-reconstruction/drivers/of/address.c::of_get_address()`
  and `include/linux/of.h`.
- Direct caller: `of_address_to_resource()` at `0xffffff8008e77930`.

## Observed behavior and source comparison

The Image obtains the node's parent, chooses the bus descriptor from that
parent, then indirect-calls that bus's `count_cells(dev, &na, &ns)` callback.
It accepts address-cell counts 1 through 4, obtains the descriptor-selected
address property (`reg` or bus-specific equivalent), and computes the record
stride as `na + ns` 32-bit cells. It checks that enough complete cells remain
for the requested zero-based record index. On success it returns a pointer to
that record, optionally decodes the trailing `ns` cells as a big-endian 64-bit
size, and optionally obtains flags via the bus descriptor's `get_flags`
callback. Invalid bus/count/property/index paths return NULL. The indirect
callback targets pass the Image's control-flow validation sequence before
dispatch.

This matches active `of_get_address()` at bounded control-flow level:
`of_get_parent()`, `of_match_bus(parent)`, `bus->count_cells()`,
`OF_CHECK_ADDR_COUNT(na)`, `of_get_property(dev, bus->addresses, &psize)`,
`onesize = na + ns`, iteration by complete record stride, optional
`of_read_number()` size conversion, optional `bus->get_flags()`, then return
the property-cell pointer or NULL. The reconstruction's optional
`of_node_put(parent)` is an inline no-op when `CONFIG_OF_DYNAMIC` is disabled;
the captured generated config has no `CONFIG_OF_DYNAMIC` definition. Image
also has no call at that point.

## Closure limit

The `of_get_address()` wrapper and its bounded generic prerequisites are now
source-closed: parent traversal, ISA/default bus matching/count/get-flags,
property lookup, cell-count helpers, and `of_read_number()` semantics were
reviewed in the linked reports `of-bus-logic-pio-image-source-review-20261211.md`
and `of-tree-property-helpers-image-source-review-20261211.md`. Exact #103
final-FDT content and resulting runtime resource validity remain unknown. No
source/config change, build, test, generated config, phone action or flash
occurred during these comparisons.
