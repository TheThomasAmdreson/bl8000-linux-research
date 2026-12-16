# Factory CMDQ mailbox driver init review — 2026-12-03

## Evidence

- Factory Image: `vendor-4.19.Image`, SHA-256
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Initcall descriptor: `initcall-descriptor-callbacks-20261201.md` records
  level 3, name/line `cmdq_drv_init` / 2521, callback CFI entry
  `0xffffff8009271de4`.
- That CFI entry is an unconditional branch to the function body at
  `0xffffff8009c844d4` (Image file offset `0x1c044d4`). Bounded listing:
  `cmdq-drv-init-stock-disassembly-20261203.s`, SHA-256
  `b57b6f8e40e4e00fef02cc23f9afae07fdf8638492be61ff0f29d77df56bfada`.
- Comparison source has `static __init int cmdq_drv_init(void)` and
  `arch_initcall(cmdq_drv_init)` at line 2521 in
  `sources/bl8000-linux-4.19/drivers/mailbox/mtk-cmdq-mailbox.c`.
  The project README and SHA-256 comparison establish that this file is
  byte-identical to Xiaomi `ruby-s-oss`
  (`f871717bcfa0d9a59dd534813d7147928a521366c4d49e16e2374109f92c2587`),
  not independent BL8000 source evidence.
  The active upstream source had `subsys_initcall` (level 4) at line 571,
  which contradicts the factory descriptor.

## Image-derived body and ABI

At entry, x0 is unused. The function saves x19 and returns a signed int in
w0. It calls the logging wrapper at `0xffffff80082a7870` with the format
string `[cmdq] %s enter\n` (Image offset `0x1847b59`) and the function name
`cmdq_drv_init` (offset `0x17ae726`). It then calls
`platform_driver_register` at `0xffffff8008889768` with x0 pointing to the
static `cmdq_drv` object (`Image VA 0xffffff8009f1cbb8`) and x1 = NULL.

On success it returns 0. On failure it preserves the registration errno,
logs `[cmdq][err] platform driver register failed:%d @%s,%u\n` (format
offset `0x185a6b2`) with the error and callsite metadata, then returns the
same errno. The observed control flow matches this bounded portion of the
Xiaomi comparison function. That Image match supports this function only; it
does not transfer to the rest of the file or device-specific fields.

## Applied correction and remaining limits

Copied the Xiaomi comparison `drivers/mailbox/mtk-cmdq-mailbox.c` into the
active reconstruction. This corrects the initcall level and aligns the
source-line marker with the factory table; it does not establish whole-file
equivalence. Other functions, the platform descriptor contents, the CMDQ v2
core initcall (`cmdq_init`, level 4), and the v3 `cmdq_core_late_init`
selection remain open. The captured `.config` leaves `MTK_CMDQ_V3` and
`MTK_FB` unset, so the latter initcall still conflicts with candidate Kbuild
selection. No build, test, boot, or flash was performed.
