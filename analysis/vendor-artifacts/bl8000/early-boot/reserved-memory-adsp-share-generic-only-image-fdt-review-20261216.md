# Factory ADSP share reservation: generic allocation without vendor callback

Date: 2026-12-16. Static audit only.

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
Authenticated merged base+overlay FDT SHA-256:
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.
Decoded DTS SHA-256:
`46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`.

## Factory FDT input

`/reserved-memory/reserve-memory-adsp_share` has compatible
`mediatek,reserve-memory-adsp_share`, `no-map`, dynamic size `0x1000000`,
alignment `0x10000`, and `alloc-ranges = <0x40000000 0x40000000>`; it has no
`reg` property. It also has no phandle in this decoded tree. The complete
`memory-region` property census contains only references to `0x6b`, `0x99`,
`0x9e`, and `0x9f`, so no memory-region property points to this ADSP node.

The separate `/adsp_common@10800000` node contains `adsp-rsv-*` size
properties, while `/adsp_core0@10820000` has a `system` address/size tuple.
Those properties do not identify this dynamic reserved-memory node by phandle;
this review does not equate them or infer an ADSP consumer relationship.

## Factory Image path

The exact factory `__reserved_mem_of_table` has 14 records. Its retained
inventory and callback-body reports contain no
`mediatek,reserve-memory-adsp_share` entry. Factory
`__fdt_scan_reserved_mem()` saves size-only/no-`reg` nodes with zero base and
size, and `fdt_init_reserved_mem()` invokes the generic size allocator before
the compatible callback dispatcher. With no matching callback, the generic
dispatcher finds no vendor entry and its result is ignored by the coordinator.
If allocation succeeds, the architecture helper follows `no-map` and removes
the chosen interval from ordinary memblock memory. Allocation success and the
physical address remain unknown.

The relevant exact-Image symbols are `fdt_init_reserved_mem` at
`0xffffff8009c83cac` and `__reserved_mem_init_node` at
`0xffffff8009c84208`; callback table bounds/count and the generic branch are
documented in `arm64-memory-handoff-review-20261201.md`,
`fdt-init-reserved-mem-image-source-review-20261214.md`, and
`reserved-memory-consys-gps-generic-allocation-image-fdt-review-20261216.md`.
The retained FDT string scan and table evidence are source-linked there; no new
Ghidra export was needed for this node-specific check.

## Active-source comparison and limits

The active tree has no `RESERVEDMEM_OF_DECLARE` for this exact compatible.
Its generic FDT scan, bounded `size` allocator, callback lookup, ignored
no-match result, and arm64 `no-map` removal path match the factory branches
already reviewed for the ConSys/GPS nodes. No discrepancy or source patch was
found.

This establishes only the static generic-allocation/no-vendor-callback path
for this authenticated base+overlay FDT. It does not show the chosen address,
allocation success, a link from ADSP driver state to this node, use by firmware,
or equality with every final LK-mutated FDT. No build, test, generated config,
device access, boot, or flash was performed.
