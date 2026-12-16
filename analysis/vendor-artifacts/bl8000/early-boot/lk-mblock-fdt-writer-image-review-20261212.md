# LK dynamic mblock → FDT writer — 2026-12-12

## Artifact / Ghidra evidence

- LK core: `analysis/lk-a-core.bin`, SHA-256
  `be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`.
- Ghidra 12.1.4 read-only raw import: ARM little-endian, file offset 0 mapped
  at `0x46000000` (the established LK coordinate convention).
- Function: `FUN_4603e920`, exact body `0x4603e920..0x4603ec39` (794 bytes).
- Pseudocode evidence ID: `ev_aebaada5338154bc4d891b319913b252c4ec64ca63a87978b5e58fc577d5ca80`.
- Instruction evidence ID: `ev_bcc163e30c21068f5d4da9ade1e04e88eb96643d74e5a8c6e8efbfa63dd5bec0`.
- Read-only evidence bundle (four records: string match, xrefs, pseudocode,
  instructions): `lk-mblock-fdt-writer-evidence-20261212.rea-bundle.json`.
- String `mblock-%d-%s` at `0x460a26ac`; Ghidra reports references from
  `0x4603e948` and `0x4603e98a`. The pseudocode is a decompiler view, not
  original LK source.

## Checked branch and behavior

The function receives an FDT pointer in `r0`, looks up `/reserved-memory`, and
loops over a global table whose count is read at structure offset `+0xc58`.
For each record it formats a `mblock-%d-%s` child name, creates/looks up that
child, constructs a compatible string, and writes it into the tree. It
conditionally emits empty `no-map` or `reusable` properties from the per-record
mode at `+0xc70`. It byte-swaps four 32-bit halves from record offsets
`+0xc60..+0xc6c` into a 16-byte `reg` property. A later loop checks child names,
allocates a phandle, writes it, and logs the association. Error branches return
failure or take LK fatal paths for selected missing-node/setter failures.

This is the static writer mechanism consistent with the previously observed
LK `mblock_reserve-R[0..31]` records and final FDT `mblock-*` children. The
same-run 2026-11-25 comparison already records 32/32 exact `(base,size)` joins
in `lk-final-mblock-reserved-memory-dtb-crosscheck-20261206.md`. It explains
part of the dynamic reserved-memory update, not which runtime records were
passed in another boot.

## Stock caller route and remaining boundary

The saved Thumb caller chain already closes the normal-stock route at bounded
static-plus-capture scope; do not treat it as an open caller edge. The exact
2026-11-30 stock LK capture's paired normal-boot selector messages map to
coordinator state 0, whose dispatch calls AVB parent `0x460611b0`.
`lk-mt-boot-state-gate-review-20261201.md` correlates that same capture with
`avb_ret=0`, successful boot-image loading and the K64 jump. The saved
image-preparer listing reaches `FUN_4603e920(r8)` at `0x460299f8` on its
success edge after cache cleanup and validation, then forwards the same `r8`
as SMC x2/Linux x0. See `lk-boot-item-cache-and-avb-loop-20261201.md` and
`lk-fdt-output-slot-writer-audit-20261201.md`. This establishes the intended
ordinary-stock static handoff route with same-capture corroboration, but not
every nested parser branch or final FDT byte.

Ghidra's defined-string search for `linux,usable-memory-range` returned no
string objects, while a byte-string census finds LK literals for
`/reserved-memory`, `mblock-%d-%s`, `linux,initrd-start`, and `kaslr-seed`.
That string result alone cannot prove the LK cannot add an arbitrary property
through a generic setter or computed string. The exact final-input evidence is
now available for the 2026-11-25 ordinary stock capture:
`diagnostics/alpine-stock-20261125/live.dtb` is the same-run post-LK tree and
does not contain `/chosen/linux,usable-memory-range` (`fdtget` returns
`FDT_ERR_NOTFOUND`). The companion
`usable-memory-range-official-factory-fdt-crosscheck-20261212.md` records its
hash and capture identity. This closes the no-cap branch for that captured
factory boot, without asserting all LK variants or #103.

Next: continue boot-critical memory closure through remaining
reserved-memory initialization/allocation behavior. Exact #103 runtime
attribution is not required.

Static inspection only; no LK binary or Ghidra database was modified, and no
build, test, device, boot, reboot or flash operation was run.
