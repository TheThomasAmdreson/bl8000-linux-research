# Factory reserved-memory callback dispatcher — Image/source review (2026-12-15)

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS `__reserved_mem_init_node` at `0xffffff8009c84208`; Ghidra body
  `0xffffff8009c84208..0xffffff8009c8428f`.
- Saved project `bl8000-vendor-4.19-corrected`, program `vendor-4.19.Image`,
  queried by Ghidra 12.2 with `-readOnly -noanalysis`; no import, reanalysis or
  project write.
- Focused raw, pseudocode, incoming refs and full console are saved as
  `reserved-mem-init-node-image.s`, `.c`,
  `reserved-mem-init-node-image-xrefs.tsv`, and
  `reserved-mem-init-node-ghidra-console-20261215.log`. Existing broader
  caller listing is `reserved-memory-init-stock-disassembly-20261202.s`.
- Recorded entry refs: direct call from `fdt_init_reserved_mem` at
  `0xffffff8009c83dec`; one data ref from `0xffffff80093832f0`. Ghidra
  ReferenceManager refs are direct records only; unrecorded/indirect refs are
  not excluded.

## Verified Image behavior

The dispatcher walks a table beginning at `0xffffff8009d35798`, stepping by
`0xc8`, until the end at `0xffffff8009d36288` (14 records). For each row it
passes `rmem->fdt_node` (`rmem+0x08`) and the row's compatible string
(`row+0x40`) to factory `of_flat_dt_is_compatible` at
`0xffffff8009c820e4`. A nonmatch advances to the next row. A match loads and
calls the row callback at `row+0xc0`; callback return zero ends the search
and emits the initialized-node log. A nonzero callback result advances to
later rows. Exhausting the table returns to the caller without a success log.

At the caller, factory `fdt_init_reserved_mem` checks the dynamic allocator's
return when `rmem->size == 0`, and skips the dispatcher on allocation error.
When allocation succeeds or the node already has a size, it calls
`__reserved_mem_init_node()` at `0xffffff8009c83dec`, then proceeds directly
to increment/compare the reserved-memory loop index. The Image does not test
the dispatcher's return at this call site. Thus a callback error can cause
the dispatcher to try another matching row; if no row succeeds, that local
failure does not abort this outer reserved-memory iteration. This does not
prove that any particular callback ran or that a later device probe succeeds.

## Active-source comparison

Active `drivers/of/of_reserved_mem.c` (SHA-256
`5806645187142b3f716395dc46b55d8a0892e03ae4ffdfd028b275ee662c7a68`)
matches this logic at lines 183–202: compare each table compatible, continue
on mismatch, call `initfn(rmem)` on match, stop and log on return zero, and
return `-ENOENT` after exhaustion. At lines 257–281,
`fdt_init_reserved_mem()` calls the helper only if dynamic allocation did not
fail and discards the helper's return value. The source-level return value is
not consumed at this call site; the Image body correspondingly has no
observable return-status test after the call. No source discrepancy or patch
was found.

## Limits and next step

This closes one bounded dispatcher/caller control-flow slice. It does not
identify which compatible entry is selected for each final LK FDT node,
prove callback execution, or prove allocation success. The base+overlay FDT
and captured post-LK FDT remain distinct evidence; do not infer missing final
LK values from this dispatcher. Continue through one source-checkable callback
consumer or another open boot-critical source edge. Static only; no build,
test, generated config, device access, boot or flash.
