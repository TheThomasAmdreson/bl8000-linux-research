# Factory ConSys/GPS reserved-memory nodes: generic allocation without vendor callbacks

Date: 2026-12-16  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.  
Authenticated merged base+overlay FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`; decoded `factory-stock-merged-fdt-dtc-20261213.dts` SHA-256: `46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`.  
Factory functions: `fdt_init_reserved_mem` at `0xffffff8009c83cac`; `__reserved_mem_init_node` at `0xffffff8009c84208`. Factory callback table: `0xffffff8009d35798–0xffffff8009d36288`, 14 records of `0xc8` bytes.

## Factory FDT input

Both enabled `/reserved-memory` children have no `reg`, but have a dynamic `size`, `alignment`, plural `alloc-ranges`, and `no-map`:

| Node / compatible | Size and alignment | Allocation window | FDT node handle |
|---|---:|---|---:|
| `consys-reserve-memory` / `mediatek,consys-reserve-memory` | `0x780000`, `0x100000` | `[0x50000000, 0x90000000)` | `0x99` |
| `gps-reserve-memory` / `mediatek,gps-reserve-memory` | `0x100000`, `0x100000` | `[0x40000000, 0xc0000000)` | `0x9f` |

The `ranges` parent and two-cell address/size encoding are present in the
same FDT. Since the nodes have no `reg`, the factory FDT scan saves them with
zero base/size for the second pass; the `size` property is read by the generic
size allocator.

## Factory Image path

The exact Image's `__fdt_scan_reserved_mem()` and `fdt_init_reserved_mem()`
path is documented in `arm64-memory-handoff-review-20261201.md` and
`fdt-init-reserved-mem-image-source-review-20261214.md`. For a child without
`reg` but with `size`, the scan calls `fdt_reserved_mem_save_node(node,
name, 0, 0)`. In the second pass, `fdt_init_reserved_mem()` sees zero saved
size and calls `__reserved_mem_alloc_size()` before trying the compatible
callback dispatcher.

The factory's exact 14-record `__reserved_mem_of_table` is enumerated in the
memory-handoff report. It contains CMA/DMA/removed-DMA, MCUPM, PICACHU, SCP,
CCCI, GZ log, SSPM, minirdump, and ION compatible rows. Neither
`mediatek,consys-reserve-memory` nor `mediatek,gps-reserve-memory` is in the
Image table. Consequently these two nodes do not invoke a vendor-specific
reserved-memory callback in the factory path. The dispatcher result is
ignored by `fdt_init_reserved_mem()` after a successful dynamic allocation.

The missing vendor callback does **not** mean the range is skipped: the
Image's generic size allocator still attempts the `size`/`alignment` search
inside each node's `alloc-ranges`. On successful allocation the architecture
helper follows `no-map` and removes the range from the normal memblock memory
map; on allocation failure the record's callback dispatch is skipped. Actual
physical addresses and success are runtime state and are not inferred.

## Active-source comparison

Active `drivers/of/fdt.c:620–678` saves size-only nodes with `(base,size)=(0,0)`
and enters `fdt_init_reserved_mem()`. Active `drivers/of/of_reserved_mem.c:87–164`
parses `size`, `no-map`, `alignment`, and each four-cell `alloc-ranges` tuple;
`257–283` calls this allocator when the saved size is zero and invokes the
compatible dispatcher only on allocation success. `__reserved_mem_init_node()`
iterates the active table and returns `-ENOENT` after no match (`183–202`),
while the caller ignores the return. Active `arch/arm64/mm/init.c` implements
the matching bounded-range, mirror-aware search and `no-map` remove branch;
the dynamic allocation comparison is recorded in
`reserved-memory-dynamic-alloc-image-source-review-20261212.md`.

No matching `RESERVEDMEM_OF_DECLARE` compatible for either node exists in the
active reconstruction's vendor source tree, consistent with the factory
14-row table. The compared Image/source/FDT path agrees at bounded scope; no
source discrepancy or patch was found.

Active source hashes checked:

- `drivers/of/fdt.c`: `5dbecb0a36166d109b28aef8cfb0e0b735f7e5d8900f4239ce8fc7800ebea635`
- `drivers/of/of_reserved_mem.c`: `5806645187142b3f716395dc46b55d8a0892e03ae4ffdfd028b275ee662c7a68`
- `arch/arm64/mm/init.c`: `2b967b498f096e7136a880c2aeb8959647f58dce7a429673e4471a2b66f32071`

## Limits

This closes only the two FDT-node generic-allocation/no-callback branches.
It does not prove that either dynamic allocation succeeds, which physical
range is chosen, that firmware or a peripheral consumes the phandles, or that
the base+overlay tree is identical to every final LK handoff. It does not
close other vendor reserved-memory consumers/dependencies or the full boot
memory path. No new Ghidra export, build, test, generated config, device access,
boot, or flash was needed.
