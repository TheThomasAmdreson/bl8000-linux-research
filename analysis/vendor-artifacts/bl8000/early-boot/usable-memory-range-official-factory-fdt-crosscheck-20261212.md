# `linux,usable-memory-range` against authenticated factory FDT — 2026-12-12

## Question and evidence

Does the bounded Image branch in `fdt_enforce_memory_region()` receive a
memory cap in the official base-plus-DTBO input available to this audit?

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Image function: `fdt_enforce_memory_region`, VA
  `0xffffff8009c2ff40..0xffffff8009c2ffa4` (Image offsets
  `0x1baff40..0x1baffa4`).
- Existing raw instructions and bounded Image/source comparison:
  `fdt-usable-memory-range-stock-disassembly-20261202.s` and
  `fdt-usable-memory-range-review-20261202.md`.
- Authenticated offline FDT: `lk-main-dtb-overlay0-20261130.fdt`, SHA-256
  `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.
  `boot-dtb-dtbo-provenance-review-20261203.md` establishes that it is the
  byte-exact result of applying the official factory DTBO entry to the
  official boot-image base FDT.

## Result

Read-only `fdtget -p ... /chosen` lists the properties of the authenticated
base-plus-overlay input; `linux,usable-memory-range` is absent. In the reviewed
Image callback, an absent property returns from the depth-1 `chosen` callback
without setting the initially zeroed `reg.size`; the caller invokes
`memblock_cap_memory_range()` only when that size is nonzero. Therefore this
specific authenticated offline FDT input selects the no-cap branch of the
reviewed early-memory path. The active `arch/arm64/mm/init.c` has the same
callback guard, property lookup, decode and conditional call; no source change
is warranted.

## Same-run final post-LK FDT

The exact final-input branch is also available for the retained 2026-11-25
ordinary factory-kernel capture. Its README identifies one boot of
`build/usb-probe-powerkey/bl8000-usb-probe.img` (SHA-256
`3d97c3a2df2c73372937d7450826c026dc87fc8d852148991f785abc594cf8fd`) with the
stock arm64 Linux 4.19.191+ kernel and factory DTB; the external Alpine
initramfs does not alter Linux's early FDT parser. The same-run
`diagnostics/alpine-stock-20261125/live.dtb` (SHA-256
`335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231`) is
documented as the DTB after LK fixups. Direct `fdtget` returns
`FDT_ERR_NOTFOUND` for `/chosen/linux,usable-memory-range`. For this captured
ordinary stock handoff, the factory Image's zero-initialized `reg.size`
remains zero and the reviewed path does not call
`memblock_cap_memory_range()`.

This closes the no-cap branch for that captured stock boot. It does not prove
that every possible LK selector/DT variant has the same final tree and makes
no claim about attempt #103. The 2026-11-30 live tree and authenticated
base+overlay are corroborating artifacts; #103 exact runtime attribution is
not required.

Static artifact inspection only; no source, build, device or boot artifact was
modified, and no build/test/device/boot/flash operation was run.
