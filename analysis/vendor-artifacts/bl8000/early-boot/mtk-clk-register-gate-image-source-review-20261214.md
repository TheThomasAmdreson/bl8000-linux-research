# Factory MTK clock-gate constructor — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Active source `drivers/clk/mediatek/clk-gate.c` SHA-256:
`c4f7cb871fe9808724ea07422fd45f59e380d3f4b1aade5feb11adc784e9e303`.

## Evidence available for this address

Factory KALLSYMS resolves `mtk_clk_register_gate()` to VA
`0xffffff80086c000c` (Image offset `0x64000c`). Its complete raw body is in
`analysis/vendor-artifacts/bl8000/clock-evidence/clock-code.s` (file
SHA-256 `84ae117e856c9022d2bd7425b9ad723ebda5d9ad85ae8c43dd405955fc694f8f`),
with symbol identity/range in
`ifrao-usb-gate-registration-kallsyms-lookup-20261213.txt` (SHA-256
`37a9c64e82e501c72e38231c051e5de7f000ce2754a0092eee08d39605f611f6`). The
listing includes its direct call from `mtk_clk_register_gates()` at Image
offset `0x63e910`. No standalone pseudocode or complete reference-manager
xref export is retained; neither is needed for this straight-line constructor
and its two return branches. No new Ghidra operation was made (there is no
active Ghidra document in this session).

## ABI and observed behavior

The eleven C arguments follow AArch64 AAPCS: `x0..x7` carry
`name, parent_name, regmap, set_ofs, clr_ofs, sta_ofs, bit, ops`; the final
`flags, pwr_stat, pwr_regmap` arrive on the caller stack. The Image allocates
`0x40` bytes with `kzalloc`; NULL returns `ERR_PTR(-ENOMEM)`. It constructs a
zeroed `clk_init_data`, sets the optional single-parent fields and ops, and
ORs the supplied flags with `0x1004` (`CLK_SET_RATE_PARENT |
CLK_OPS_PARENT_ENABLE`).

The allocated gate object stores `hw.init` at `+0x10`, `regmap` at `+0x18`,
the set/clear offsets at `+0x20/+0x24`, status offset at `+0x28`, bit at
`+0x2c`, and `pwr_stat`/`pwr_regmap` at `+0x30/+0x38`. It calls
`clk_register(NULL, &cg->hw)`. An `ERR_PTR` result frees `cg`; either way the
function returns the `clk_register()` result. The stack-canary failure path
branches to the compiler's failure helper.

This matches active `drivers/clk/mediatek/clk-gate.c:298–339`, including
allocation size via `sizeof(*cg)`, initialization values, private-field
layout, `clk_register()` arguments, error cleanup and returned pointer. No
source discrepancy or patch was found.

## IFRAO/xHCI connection and limits

The factory IFRAO provider table maps xHCI `sys_ck` to ID 51
`ifrao_ssusb_xhci` (phandle `0x45`, clock argument `0x33`). Its descriptor
uses the set/clear gate ops and is passed through `mtk_clk_register_gates()`;
the loop calls this constructor for each descriptor, stores successful
clocks, logs and continues on an individual error, then returns zero. This
does not leave ID 51 NULL in the factory path: IFRAO first allocates 63 slots
through `mtk_alloc_clk_data()`, which initializes every slot to
`ERR_PTR(-ENOENT)`. A failed ID 51 constructor leaves that sentinel intact,
and the onecell getter returns it. The exact xHCI consequence is corrected
and recorded in `xhci-sys-ck-onecell-slot-image-source-correction-20261215.md`.
This remains a possible static error branch, not evidence that ID 51 failed
or the provider was published on a boot.

The constructor's source semantics are now checked at bounded scope. Whether
the factory IFRAO probe ran, `clk_register()` succeeded for ID 51, the slot
was populated, and xHCI's `devm_clk_get()` observed that slot remain unknown
without provider/runtime state. No build, test, config generation, device
access, boot, flash, or #103 attribution was used.
