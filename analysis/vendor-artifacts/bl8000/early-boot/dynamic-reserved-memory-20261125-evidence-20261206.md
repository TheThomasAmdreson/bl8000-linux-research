# Dynamic reserved-memory addresses: same-run evidence boundary — 2026-12-06

## Capture and result

The only same-run dynamic address recovered from the 2026-11-25 factory-kernel
test boot is SCP shared memory. Its paired `diagnostics/alpine-stock-20261125/dmesg.txt`
records at 1.010448 s:

```
[SCP] scp_reserve_memory_ioremap is called, 0x8f000000, 0x320000
```

That is base `0x8f000000`, size `0x320000`, and exactly matches the
`reserve-memory-scp_share` dynamic allocation in the separately computed
2026-11-29 static-gate map. The 2026-11-25 live DT requests the same size,
alignment `0x1000000`, and allocation window `0x50000000..0x90000000`.
Therefore this one physical range is both runtime-observed in the 11/25 boot
and consistent with the allocator result; the 11/29 checker output is only
cross-corroboration, not the source of the runtime claim.

## Why the remaining addresses are not closed by this capture

The 11/25 capture's dmesg starts at 0.692012 s, after early reserved-memory
scanning and pool creation. It contains no `Reserved memory: created ...`
lines for the earlier DMA/CMA pool initializers and no early `OF: reserved
mem:` allocation transcript. The captured final DT still has `size`-only
properties rather than the chosen base addresses. Its LK log contains final
fixed mblock records, not Linux's later dynamic allocation results.

The 2026-11-29 `diagnostics/audit-static-gate-20261129.log` reports ten active
size allocations, but it belongs to a later static candidate check, not the
11/25 runtime. It is not safe to assert those ten addresses for the 11/25
boot or #103. The live inventory has eleven size-based children; the checker
does not list `ion-carveout-heap`. The reason for that omission has not been
established, so it must not be papered over by copying the map into DTS.

## Exact stock allocator/source map

The bounded factory Image review in
`early-boot/arm64-memory-handoff-review-20261201.md` identifies:

| Function | Factory Image VA | ABI / role |
|---|---:|---|
| `early_init_fdt_scan_reserved_mem` | `0xffffff8009c81c94` | `void(void)`; reserves `/memreserve/`, flat-scans `/reserved-memory`, then calls the second pass |
| `fdt_reserved_mem_save_node` | `0xffffff8009c83c5c` | `(node, uname, base, size)` in `x0..x3`; 56-byte saved record, stock capacity 64 |
| `fdt_init_reserved_mem` | `0xffffff8009c83cac` | `void(void)`; sorts/checks saved records and initializes or allocates each |
| `__reserved_mem_alloc_size` | `0xffffff8009c83f08` | `(node, uname, &base, &size)`; parses `size`, `alignment`, `no-map`, `alloc-ranges` |
| architecture allocator | `0xffffff8009c83bf0` | `(size, align, start, end, nomap, &res_base)` in `x0..x5`; exact call is `memblock_find_in_range(start,end,size,align)`, followed by `memblock_reserve` or `memblock_remove` |
| SCP callback `scp_reserve_mem_of_init` | `0xffffff8008928bc8` | one `struct reserved_mem *`; stores base/size globals; CFI thunk `0xffffff80092625a8` |

Source candidates are `drivers/of/fdt.c`, `drivers/of/of_reserved_mem.c`, and
the restored SCP owner `drivers/misc/mediatek/scp/rv/scp_helper.c` in the
reconstruction tree. The general allocator's bounded Image/source control
flow is reviewed, but this note does not claim compiler/object parity.

## Consequence for the boot audit

Closed: same-run SCP address and size, plus its compatible callback
observability. Still open: exact 11/25 bases for the other dynamic nodes,
whether all eleven were active/successfully allocated, complete runtime
memblock/page-allocator map, and any mapping of these values to experiment
#103. Recovering those requires an early console/pstore capture that begins
before reserved-memory initialization or a same-boot kernel-visible physical
map; other attempts remain corroboration only. No build, test, reboot, device
operation, or flash was performed.
