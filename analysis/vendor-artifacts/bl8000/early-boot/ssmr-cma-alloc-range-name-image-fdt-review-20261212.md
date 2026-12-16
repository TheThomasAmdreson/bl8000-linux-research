# SSMR CMA allocation-range property name: Image/FDT review (2026-12-12)

## Finding

The same-run post-LK FDT captured during the stock 4.19.191+ boot on
2026-11-25 gives `/reserved-memory/ssmr-reserved-cma_memory` a property named
`alloc-range` (singular), with base `0xc0000000` and size `0x10000000`.
Factory Image `__reserved_mem_alloc_size()` and the active reconstructed
`drivers/of/of_reserved_mem.c` query only `alloc-ranges` (plural). The singular
property therefore does not enter the Image's explicit range loop. Since this
node has `reusable`, lacks `no-map`, and is compatible with `shared-dma-pool`,
its later shared-DMA/CMA callback remains eligible if allocation succeeds;
this review does not determine the selected physical base or callback result.

For this exact node's properties (`compatible = "shared-dma-pool"`,
`reusable`, no `no-map`), the saved 14-entry Image table tries
`rmem_cma_setup` before `rmem_dma_setup`. The bounded callback review shows
that the CMA callback accepts these property/alignment conditions and calls
`cma_init_reserved_mem`; success installs CMA ops. If CMA initialization
returns an error, dispatch tries the next matching callback, but the DMA
callback rejects `reusable`. `fdt_init_reserved_mem()` does not propagate the
node-initializer return, so this failure does not itself abort the global FDT
reservation pass. It can leave the node without device ops/CMA registration;
whether a later consumer makes that consequential depends on its own binding
and path.

## Evidence and checked branch

- Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`,
  SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Function: `__reserved_mem_alloc_size`, Image VA
  `0xffffff8009c83f08` (Image offset `0x1c03f08`), through
  `0xffffff8009c84207`. Retained raw instructions:
  `reserved-memory-alloc-stock-disassembly-20261202.s`.
- The saved bounded disassembly at VA `0xffffff8009c84090` constructs the
  property-string pointer with `adrp x2, 0xffffff8009853000; add x2, x2,
  #0x4f6` and passes it to `of_get_flat_dt_prop`; under the saved Image map
  this is the raw Image string at file offset `0x17d34f6`, `alloc-ranges`.
  The earlier property lookup likewise resolves to `size`. The Image string
  inventory also contains `invalid alloc-ranges property...` at file offset
  `0x192cba9`. The function listing shows the range-validation/allocation
  loop and no-property branch; active source at
  `drivers/of/of_reserved_mem.c:138` queries the same literal and its `else`
  branch calls the allocator with start/end zero.
- Exact same-run final FDT:
  `diagnostics/alpine-stock-20261125/live.dtb`, SHA-256
  `335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231`.
  `fdtget -p` lists `alloc-range` and not `alloc-ranges` on
  `ssmr-reserved-cma_memory`; `fdtget -t x` reports `size=<0 c000000>`,
  `alignment=<0 1000000>`, `alloc-range=<0 c0000000 0 10000000>`.
  For comparison, `wifi-reserve-memory` has the correctly spelled
  `alloc-ranges` property and `no-map`.
- Active source file SHA-256:
  `26f92db67523f00c6e7561c922491f5da013bdb551f41c123887a36da80e2c4e`.
  The property literal and branch match the factory Image at bounded
  semantic scope.
- Callback/framework cross-checks: `reserved-memory-cma-dma-callback-review-20261202.md`
  and `arm64-memory-handoff-review-20261201.md`. The source table macros
  resolve to `rmem_cma_setup` before `rmem_dma_setup`;
  the factory Image table records the same order. Factory config enables CMA.

## Limits and disposition

This establishes the property-name mismatch and parser branch for this
captured final FDT, plus the conditional callback/error route from saved
Image/source reports. It does not show whether LK emits the same spelling on
all boots, where the allocator places this pool, whether reserved-memory node
initialization succeeds, or whether the CMA callback later succeeds. It also
does not identify the producer-side typo or prove a source defect: the
reconstructed parser agrees with the factory Image, so no kernel source
change is warranted. No Ghidra export was needed; saved raw listing plus the
Image string table and exact FDT property inventory supplied the missing
comparison data.
