# `fdt_next_node`: factory Image/source review

## Evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Function `fdt_next_node`: Image VA
  `0xffffff8009226684..0xffffff80092267a4`.
- Direct targets: `fdt_next_tag` `0xffffff800922646c` and
  `fdt_check_node_offset_` `0xffffff800922658c`.
- Raw bounded listing: `fdt-next-node-stock-disassembly-20261202.s`.
- Candidate: `scripts/dtc/libfdt/fdt.c::fdt_next_node`.

## Recovered walk semantics

The ABI is `(fdt, offset, depth*)` in `x0`, `w1`, `x2`. When `offset >= 0`,
the function first validates four-byte alignment and requires the offset to
start on `FDT_BEGIN_NODE`; failure returns `-FDT_ERR_BADOFFSET` (`-4`). For
the initial offset `-1`, it starts at structure offset zero and expects the
caller-provided depth to be `-1`.

It consumes structure tags with `fdt_next_tag` until it reaches the next
`FDT_BEGIN_NODE`, returning that node's structure-block offset. `FDT_PROP`
and `FDT_NOP` do not change depth. `FDT_BEGIN_NODE` increments a non-NULL
depth pointer; `FDT_END_NODE` decrements it. Closing the root changes depth to
`-1` and returns the offset after the root close, allowing `of_scan_flat_dt`
to terminate on its `depth >= 0` guard. The caller can pass a NULL depth
pointer; node offsets still advance, but depth-sensitive tree-stop reporting
is then unavailable.

For `FDT_END`, a nonnegative next offset maps to
`-FDT_ERR_NOTFOUND` (`-1`). A truncated end maps to `-FDT_ERR_NOTFOUND` only
when no depth pointer was supplied; with depth tracking it propagates the
truncation error. Other `fdt_next_tag` errors propagate. These tag constants,
validation, depth updates and return paths match the candidate source.

Combined with `of_scan_flat_dt`, this confirms preorder callback traversal:
the root is first at depth 0; a completed root is reported as depth -1 and
does not get delivered as a later callback. The callbacks' return-1 early
termination is separate from this structural traversal sentinel.

## Scope limit

This verifies `fdt_next_node` against its source at the bounded function
boundary. It does not re-audit `fdt_next_tag`'s parsing of token bounds or
strings, nor establish the validity/content of #103's final FDT. No build,
test, boot, flash, or device operation was performed.
