# LK → ARM64 Image entry — bounded static closure

Date: 2026-12-12

## Scope and artifacts

This closes the ordinary factory LK → Linux entry contract at the static
control/data-flow level. It does not claim that every LK route is equivalent,
that attempt #103 took this route, or that its numeric FDT address and bytes
are known.

- Factory Linux Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- LK core SHA-256:
  `be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`.
- LK Thumb evidence and same-capture cross-checks are recorded in
  `lk-fdt-output-slot-writer-audit-20261201.md`,
  `lk-boot-item-cache-and-avb-loop-20261201.md`,
  `lk-mblock-fdt-writer-image-review-20261212.md`, and
  `lk-mt-boot-state-gate-review-20261201.md`.
- Linux entry evidence is in `arm64-entry-fdt-pointer-review-20261203.md`
  and `setup-arch-fdt-source-review-20261202.md`.

## Verified route

The saved LK Thumb listings connect the normal boot candidate through the
state-0 coordinator and AVB parent to vendor_boot parsing and FDT merge. The
parser installs the merge destination in the LK output slot; the merged FDT
pointer is then carried through the mblock-derived reserved-memory update and
passed as SMC x2. The corresponding BL31 handoff exposes that value as Linux
entry x0. Same-capture 2026-11-30 logs support the ordinary route and report
successful AVB/image loading; the pointer lineage itself comes from static
Thumb data flow, not a live register capture.

The factory Image begins at `stext` VA `0xffffff8009c20000`. It preserves
entry x0 in x21, saves the boot arguments, stores x21 in `__fdt_pointer` at
`0xffffff8009d29398`, and `setup_arch()` passes that value to
`setup_machine_fdt()`. The active `head.S`/`setup.c` contract matches this
handoff. This closes the ordinary static entry argument chain:

`LK merged FDT → LK mblock FDT fixup → SMC x2 → Linux x0 → x21 → __fdt_pointer → setup_machine_fdt()`.

No source mismatch was found in the reviewed Linux entry path, so no kernel
source edit was warranted. This is a bounded handoff closure; it does not
close the separate FDT content, memory-map, initrd-reservation, or vendor
reserved-memory audit.

## Limits

Attempt #103's final LK FDT, numeric x0, and exact reserved-memory state are
not closure requirements and remain unknown. The same-capture stock logs do
not amount to a CPU register capture or a byte-for-byte final-FDT dump. No
build, test, generated config, device operation, boot, reboot, or flash was
performed.
