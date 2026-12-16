# `of_scan_flat_dt`: factory Image and source review

## Evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `of_scan_flat_dt` Image VA `0xffffff8009c81d64..0xffffff8009c81e70`.
- Direct callees resolved from exact KALLSYMS:
  `fdt_next_node` `0xffffff8009226684`,
  `fdt_get_name` `0xffffff8009227314`, `kbasename` `0xffffff800808cbcc`.
- Raw bounded listing: `of-scan-flat-dt-stock-disassembly-20261202.s`.
- Candidate: `sources/linux-4.19.191-kernel6/drivers/of/fdt.c::of_scan_flat_dt`.

## Recovered callback contract

The function ABI is `of_scan_flat_dt(iterator, data)` (`x0=callback`,
`x1=context`). A null `initial_boot_params` returns 0. Otherwise it initializes
depth to -1, starts `fdt_next_node(blob, -1, &depth)`, and walks nodes while
the offset and depth are nonnegative. For each node it obtains the full path
with `fdt_get_name`; if the first character is `/`, it reduces that path with
`kbasename`. It dispatches callback arguments as
`(sign_extended_offset, path_basename, depth, data)` in `x0..x3`.

A zero callback result continues preorder traversal. A nonzero result is
returned to the caller and prevents any later node callback. The emitted
Image prefetches the next `fdt_next_node` result before testing the saved
callback result, but does not invoke the callback for that prefetched node.
Traversal exhaustion or a negative initial node offset returns 0. This
matches the candidate source's externally visible callback/termination
contract and explains the `return 1` used by the root/chosen and
usable-memory callbacks: it ends that particular scan, not system boot.

The helper therefore makes the earlier bounded callback findings
composable: `early_init_dt_scan_nodes` issues separate passes for chosen,
root, and memory; root stops at depth 0, chosen stops when its matching node
is processed, and memory continues across the tree. `fdt_enforce_memory_region`
separately stops its pass at the depth-1 chosen node. A `return 1` in one pass
does not suppress later scans initiated by the caller.

## Scope limit

This closes the Image-level iterator and callback ABI/order. The bodies and
error handling of `fdt_next_node`, `fdt_get_name`, and `kbasename` are not
re-audited here; their direct effects above are only the interface required
to interpret this iterator. Exact #103 FDT contents and which callbacks
matched actual properties remain unknown. No build, test, boot, flash, or
device operation was performed.
