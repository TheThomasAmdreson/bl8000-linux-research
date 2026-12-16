# Factory dynamic reserved-memory allocation — Image/source review — 2026-12-12

## Artifact and selected path

- Factory `vendor-4.19.Image` SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `early_init_dt_alloc_reserved_memory_arch()` at
  `0xffffff8009c83bf0` (body through `0xffffff8009c83c5b`): JSON export,
  raw listing, pseudocode and entry xrefs are
  `early-init-dt-alloc-reserved-arch-ghidra-export-20261212.{json,s,c}` and
  `...-xrefs.tsv`.
- Its allocation call at `0xffffff8009c83c24` targets KALLSYMS
  `memblock_find_in_range()` at `0xffffff80083e326c`; exact function export is
  `memblock-find-in-range-ghidra-export-20261212.{json,s,c}` plus xrefs TSV.
- Nearby KALLSYMS `__memblock_alloc_base()` at `0xffffff8009c46010` was
  exported to test the earlier presumed call target. The audited architecture
  helper has no call reference to it; its only recorded incoming ref is data
  from `0xffffff8009380eb0`. Do not describe it as this helper's callee.
- Active source before correction:
  `drivers/of/of_reserved_mem.c`; SHA-256 after correction and comment
  cleanup:
  `5806645187142b3f716395dc46b55d8a0892e03ae4ffdfd028b275ee662c7a68`.
  The memblock implementation is `mm/memblock.c`, SHA-256
  `ab27dc64e3c8ca3a56fd8ad7b71c5b2e02e499c878dd19487b4137a83242ca61`.

## Checked branch

The Image's architecture helper receives `(size, align, start, end, nomap,
res_base)` in `x0..x5`. It changes a zero `end` to `MEMBLOCK_ALLOC_ANYWHERE`,
then calls `memblock_find_in_range(start, end, size, align)`. A zero result
returns `-ENOMEM`. A successful address is stored through `res_base`; the
`nomap` branch calls `memblock_remove(base, size)`, while the other branch
calls `memblock_reserve(base, size)` and returns that result.

Factory `memblock_find_in_range()` at `0xffffff80083e326c` passes
`(size, align, start, end, NUMA_NO_NODE, flags)` to
`memblock_find_in_range_node()`. The `flags` argument is `MEMBLOCK_MIRROR`
when `system_has_some_mirror` is nonzero and zero otherwise. If the mirrored
search fails, it emits the mirrored-memory warning and retries with zero
flags. This matches active `mm/memblock.c::memblock_find_in_range()` and
`choose_memblock_flags()`.

The active reserved-memory helper instead called `__memblock_alloc_base()`,
which follows the allocating/reserving `memblock_alloc_base_nid()` route and
does not pass the explicit lower `start` bound into the search. Its later
`base < start` rejection could discard a low result instead of searching the
requested window, and it omitted the Image's mirror-aware selection. This is
a confirmed source discrepancy. The helper now uses `memblock_find_in_range`
with the supplied `[start,end)` bounds, then performs the Image's separate
`memblock_remove` or `memblock_reserve` branch. This also preserves allocation
failure as `-ENOMEM` rather than using the panic-on-failure public allocator.

## Scope and limits

This closes the dynamic allocator call/argument/return branch for the factory
Image and corrects the active source. For the captured SSMR CMA FDT node,
`alloc-range` is singular while the parser looks for plural `alloc-ranges`, so
the node selects zero start/end before the architecture helper; see
`ssmr-cma-alloc-range-name-image-fdt-review-20261212.md`. This review does not
establish whether `system_has_some_mirror` is set in any particular boot, the
chosen physical allocation address, or the outcome of CMA initialization.
No build, test, generated config, device operation, boot or flash was run.
