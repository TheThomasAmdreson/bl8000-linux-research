# LK DRAM dummy-read node strings — bounded xref review, 2026-12-06

## Exact artifact and locations

Target `analysis/lk-a-core.bin` SHA-256:
`be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`.
It is the raw LK core mapped at `0x46000000` in this review.

| Literal | File offset | Mapped address | Bytes observed |
|---|---:|---:|---|
| `reserve-memory-dram_r0_dummy_read` | `0x0bcdbc` | `0x460bcdbc` | NUL-terminated ASCII |
| `reserve-memory-dram_r1_dummy_read` | `0x0bcde4` | `0x460bcde4` | NUL-terminated ASCII |

The preceding `strings -a -t x` display begins the first item at `0x0bcdb9`
because three printable prefix bytes precede `reserve`; `read_bytes` and the
raw byte listing place the actual first node name at `0x0bcdbc`.

## Reference query and limits

REA opened the LK core with Ghidra 12.1.4, ARM:LE:32:v7, entry/load address
`0x46000000`. Exact-address xref queries for both string starts returned no
normalized references. `inspect_native_instruction` classified each address
as data. The `procedure_references` review for LK `FUN_4603e920`
(`0x4603e920..0x4603ec39`) exposed its body references and no edge to either
string address. The direct xref query's relationship-coverage metadata was
unavailable, so this is not proof that no indirect or table-mediated
consumer exists.

`FUN_4603e920` is already documented as the candidate mblock-to-FDT updater:
its observed row path writes fixed `reg` tuples and related compatible / map
properties. These two literals alone do not prove that the routine creates
the size-only dummy-read nodes. A separate LK node writer, table-mediated
consumer, or unused string remains possible. Do not attribute the two nodes
to that function without a positive reference/dataflow.

## Saved analysis state

REA closed the ephemeral session after exporting a provider-neutral snapshot
with 12 evidence records (228,134 bytes):
`analysis/vendor-artifacts/bl8000/lk-a-core-analysis-20261206.rea-snapshot.json`
SHA-256:
`6611c187da078f38ba67284b21dc0fbc102d63a9c2b26b4ecbd62d0ada9e1692`.
The snapshot targets the LK core SHA above. `binary_session` readback confirmed
`open=false`, `cleanup_pending=false`. Reopen that exact raw binary and import
this snapshot for bounded follow-up; do not reimport the 32-MiB Linux Image for
this node-writer question.

No build, test, reboot, device operation, or flash was performed.
