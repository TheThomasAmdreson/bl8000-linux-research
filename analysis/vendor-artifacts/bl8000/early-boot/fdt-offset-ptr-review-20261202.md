# `fdt_offset_ptr`: factory Image/libfdt source review

## Evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `fdt_offset_ptr`: Image VA `0xffffff80092263bc..0xffffff800922646c`.
- Bounded raw listing: `fdt-offset-ptr-stock-disassembly-20261202.s`.
- Candidate source: `scripts/dtc/libfdt/fdt.c::fdt_offset_ptr`.

## Pointer and bounds contract

ABI: `(fdt, offset, len)` in `x0`, `w1`, `w2`. The Image reads
`off_dt_struct` from FDT header offset `+8`, then computes unsigned
`absoffset = off_dt_struct + offset`. It returns NULL if this addition
overflows, if `absoffset + len` overflows, or if that end exceeds header
`totalsize` at `+4`. Equality with `totalsize` is accepted, matching the
source's `>` check.

When header `version` at `+20` is at least `0x11` (17), it additionally
checks `offset + len` for unsigned overflow and requires the end to be no
greater than `size_dt_struct` at header `+0x24`. Older FDT versions skip this
structure-block-size check, as the source specifies. On success the emitted
Image folds inline `fdt_offset_ptr_`: it returns `fdt + off_dt_struct +
sign_extend(offset)`; no separate helper call is present in this function.

The exact Image branch conditions, field offsets, byte swaps, inclusive-end
comparisons, NULL returns, and success pointer construction match the
candidate libfdt source.

## Audit boundary

This closes the direct pointer/range gate used by the reviewed
`fdt_next_tag` parser. It does not prove that a particular #103 blob's header
or structure block was valid, nor re-audit FDT header semantics or memory
mapping/lifetime. No build, test, boot, flash, or device operation was
performed.
