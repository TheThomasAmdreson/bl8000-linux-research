# ARM64 `/chosen` initrd handoff: stock Image/source review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Function `early_init_dt_check_for_initrd`: Image VA
  `0xffffff8009c82aec..0xffffff8009c82c54`.
- Raw bounded listing: `early-init-dt-initrd-check-stock-disassembly-20261202.s`.
- Reconstruction source: `sources/linux-4.19.191-stock-reconstruction/drivers/of/fdt.c`
  (SHA-256 `5dbecb0a36166d109b28aef8cfb0e0b735f7e5d8900f4239ce8fc7800ebea635`),
  with the arm64 override in
  `sources/linux-4.19.191-stock-reconstruction/arch/arm64/include/asm/memory.h`
  (SHA-256 `6fb225578cce5e31d744ea6b4589a405c9bb7f865535dd7cdc6d5b1b1fbeb2d0`).
- Saved factory config has `CONFIG_BLK_DEV_INITRD=y`.

## Exact Image behavior

The helper receives the `/chosen` node offset in `x0`. It looks up
`linux,initrd-start`; if missing, it returns without changing the globals. It
decodes the property as a big-endian cell sequence (`len / 4` cells), then
looks up `linux,initrd-end`; if that property is absent, it returns without
storing either value. When both properties exist, it decodes the end, writes
the two decoded values directly to the `initrd_start` and `initrd_end` globals
(`0xffffff800a0e1218` and `0xffffff800a0e1220`), and returns. Dynamic-debug
logging reports the decoded physical values; both the search and result log
are debug-key guarded. The body does not validate `end > start`, equal
property widths, or the address-cell count.

This is the arm64 override of `__early_init_dt_declare_initrd`: unlike the
generic declaration helper, it stores physical addresses directly and does
not set `initrd_below_start_ok`. The follow-on `arm64_memblock_init` keeps
these values physical while it checks linear-map accessibility and reserves
the memory range; after reservation it converts both globals to kernel
virtual addresses for the generic initrd consumers. This matches the
corresponding active 4.19.191 source flow documented in
`arm64-memory-handoff-review-20261201.md`.

## Audit boundary

This closes the exact source-level decode/store contract for the stock
arm64 initrd properties. It does not establish whether #103's final FDT had
either property, what physical values it carried, or whether the later
memblock accessibility branch retained the initrd. Those depend on the
unrecovered #103 final FDT and runtime memory map. No build, test, boot, flash,
or device operation was performed.

## Ordinary stock ramdisk address cross-check — 2026-12-05

In the same retained 2026-11-30 factory capture, LK logs ramdisk base
`0x51100000` and payload length 15,369,620 bytes (`0x00ea8594`), so the
exclusive payload end derived from those LK fields is `0x51fa8594`. The same
capture's `/proc/iomem` reserves `0x51100000-0x51fa8fff`, the page-rounded
range expected for that payload. This independently supports the address and
size carried through the boot path, but it does not directly show the same-run
FDT's `linux,initrd-end` property. A separate 2026-11-23 live DTB has start
`0x51100000` and end `0x51fa8594`, matching the arithmetic but not serving as
the exact 2026-11-30 FDT. Do not transfer these values to #103. Same-capture
LK and `/proc/iomem` evidence and provenance limits are detailed in
`stock-lk-linux-memory-crosscheck-20261201.md`.
