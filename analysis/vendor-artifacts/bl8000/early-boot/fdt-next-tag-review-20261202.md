# `fdt_next_tag`: factory Image/libfdt source review

## Evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `fdt_next_tag`: Image VA `0xffffff800922646c..0xffffff800922658c`.
- Direct `fdt_offset_ptr` target: Image VA `0xffffff80092263bc`.
- Raw bounded listing: `fdt-next-tag-stock-disassembly-20261202.s`.
- Candidate: `sources/linux-4.19.191-kernel6/scripts/dtc/libfdt/fdt.c`.

## Recovered token and bound handling

ABI: `(fdt, startoffset, nextoffset*)` in `x0`, `w1`, `x2`. The function
initializes `*nextoffset` to `-FDT_ERR_TRUNCATED` (`-8`) and requests the
four-byte tag at `startoffset` through `fdt_offset_ptr`. If those bytes are
unavailable it returns `FDT_END` while preserving `-8`. Once the tag is read
and byte-swapped it changes the provisional error to
`-FDT_ERR_BADSTRUCTURE` (`-11`). Unknown tags return `FDT_END` with that
structure error.

- `FDT_BEGIN_NODE`: scans the NUL-terminated node name one byte at a time;
  absent bytes return `FDT_END`. It aligns the next offset to four bytes,
  validates the complete consumed interval with `fdt_offset_ptr`, stores the
  aligned next offset, and returns the tag.
- `FDT_PROP`: requires the 32-bit length field, computes the next offset past
  the property header/value, and applies the legacy FDT v<16 extra four-byte
  alignment when the old 8-byte alignment condition requires it. The final
  consumed interval is bounds-checked before the aligned next offset is
  stored. Missing property-header/value bytes return `FDT_END` with the
  provisional structure error.
- `FDT_END_NODE`, `FDT_NOP`, and `FDT_END`: require only the tag word, then
  pass through the common full-span bounds check/alignment and return their
  tag with next offset.

This agrees with `fdt_next_tag` source in the reconstruction: tag constants,
byte swap, provisional `-8` then `-11` error state, name scan, property length
and legacy padding calculation, whole-span validation, alignment, and return
behavior all match the reviewed Image instructions.

## Consequence for the boot audit

Together with the reviewed `fdt_next_node` and `of_scan_flat_dt`, the static
tree-walk contract now covers tag parsing, node-depth transitions, callback
arguments, and early callback termination. Malformed/truncated FDTs can
produce a sentinel `FDT_END` plus a negative `nextoffset`; callers must
propagate or interpret that paired result as libfdt does. This is parser
source parity only; it does not prove the validity of the missing #103 final
FDT or inspect all helpers beneath `fdt_offset_ptr`.

No build, test, boot, flash, or device operation was performed.
