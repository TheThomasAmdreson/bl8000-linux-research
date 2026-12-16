# Factory TOP probe and xHCI mux per-entry error path

Date: 2026-12-15  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory `clk_mt6877_top_probe`: Image offset `0x641d58`, VA
`0xffffff80086c1d58`, body through offset `0x641e77`.  
Factory `mtk_clk_register_muxes`: Image offset `0x640d00`, VA
`0xffffff80086c0d00`.  
Authenticated merged base+overlay FDT SHA-256:
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.

## Saved binary evidence

- Raw AArch64 listings: `clock-evidence/clock-code.s`, SHA-256
  `84ae117e856c9022d2bd7425b9ad723ebda5d9ad85ae8c43dd405955fc694f8f`,
  caller offsets `0x641d58..0x641e77` and helper offsets
  `0x640d00..0x640ea8`.
- Saved Ghidra pseudocode for `clk_mt6877_top_probe`:
  `clock-evidence/mt6877-usb-provider-probes-pseudocode-20261211.c`, SHA-256
  `42694a7b10eeaaf520c10d41cf590f71d276cbe4aec32f595023e2906a8d1c1c`.
  The mux helper has retained raw instructions but no separate pseudocode or
  complete xref export. Its checked loop/error branches are explicit in raw
  AArch64; no new Ghidra export was necessary for this bounded claim.
- Exact clock tables: `clock-evidence/tables.json`, SHA-256
  `087d8b0cc39c8bca329f4d4eaa421114b8342675a232792bbb705ed50fabe8a7`, and
  `clock-evidence/selected-tables.txt`, SHA-256
  `56c280d1a1e270bf0afaf5fd74ac643e0f6560b7ad83101fe9be1c14a89b07b6`.
- KALLSYMS map for `mtk_clk_register_muxes` is retained in
  `ifrao-usb-gate-registration-kallsyms-lookup-20261213.txt`;
  `clk_mt6877_top_probe` is listed in `clock-evidence/symbols.txt`.

## Active mux-table branch: correction to the prior false alarm

Active `clk-mt6877.c` defines `MT_CCF_MUX_DISABLE` as `0` at line 30. The
`top_muxes[]` declaration has an `#if MT_CCF_MUX_DISABLE` branch and an `#else`
branch. Value `0` selects the `#else` branch. That branch contains the gated
`MUX_GATE_CLR_SET_UPD` descriptors, including `ssusb_xhci_sel` (ID 155) at
current lines 1622–1626. This is the descriptor form represented in the
factory table: selector shift 8, width 2, gate bit 15, update bit 6 and the
four expected parents.

The saved `analysis/scripts/audit_mt6877_clock_table_parity.py` explicitly
selects the `#else` branch because the source defines the macro as zero. Its
factory-image comparison reports 63/63 TOP mux records and 21/21 composite
records with no descriptor mismatches. My earlier review overlooked the
`#else` and incorrectly described macro value 0 as excluding the descriptors.
That conclusion was false. The define is restored to `0`; the active source
again has the factory-matching configuration. No source discrepancy or source
patch remains from this check. Do not treat the earlier claim of a macro
mismatch as valid.

Factory `clk_mt6877_top_probe` checks resource-0 mapping before clock setup;
on the success branch it allocates 206 onecell slots, registers 118 factors,
passes 63 mux descriptors, registers 21 composites, and attempts provider
publication. The authenticated factory FDT TOP provider node is
`/syscon@10000000`, compatible with `mediatek,mt6877-topckgen` and `syscon`,
phandle `0x47`, with resource `0x10000000/0x1000` and one clock argument.
The probe only returns the resource-map error or the later provider-add
status; it does not propagate the mux registrar's result.

## Per-entry mux registration failure

Factory `mtk_clk_register_muxes` obtains the TOP regmap first. With a valid
regmap it walks the descriptors. For each free/error slot, the inline
constructor allocates and initializes a mux, calls `clk_register(NULL, hw)`,
and checks the result. The exact raw branch frees the temporary mux object
when registration returns an error, logs `Failed to register clk`, and
continues the loop. It writes the resulting pointer into `clk_data->clks[id]`
only on the success branch. The active source implements the same behavior
in `clk-mux.c:247–323`.

`mtk_alloc_clk_data(206)` initializes all slots to `ERR_PTR(-ENOENT)`;
ID 155 is in range. A failed constructor for `ssusb_xhci_sel` therefore leaves
that sentinel in ID 155. The per-entry failure is swallowed by the loop, which
returns zero after processing the descriptors; TOP probe then continues to
composites and provider publication. If that publication succeeds, the
onecell getter returns the requested slot verbatim, so a direct TOP ID 155
lookup yields `-ENOENT`, rather than the missing-provider `-EPROBE_DEFER`.
This is conditional source behavior, not an observed probe result.

The xHCI node's direct `sys_ck` request is `<0x45 0x33>`: IFRAO provider
phandle `0x45`, ID 51 `ifrao_ssusb_xhci`. It does not directly request TOP
ID 155. If TOP factor ID 100 successfully registers with parent name
`ssusb_xhci_sel` while that mux entry failed, the factor's parent remains
unresolved/orphaned under the reviewed CCF registration path. This does not
by itself make IFRAO ID 51's onecell slot an error or prove that xHCI's direct
clock lookup defers. It also does not prove that the resulting clock chain
can drive the hardware correctly. Runtime provider, registration, slot,
orphan, and clock-enable states remain unknown.

## Allocation failure and scope

The TOP probe also ignores `mtk_alloc_clk_data(206)` failure. The following
factor registrar tolerates a NULL onecell pointer; the mux helper first
resolves regmap and then dereferences the onecell pointer in its loop without
a NULL guard. Thus allocation failure plus successful regmap conditionally
faults before TOP provider publication. If regmap lookup fails first, the
helper returns that error before dereferencing the pointer, and TOP probe
ignores the helper return. Active `clk-mtk.c:27–101` and `clk-mux.c:289–323`
match the factory branches. No allocation failure, regmap result, fault,
provider publication, xHCI binding or USB operation is inferred.

Active source hashes at review: `clk-mt6877.c`
`33baf331dbf65439e1900308aa87fa8742fd0db200846e8ac800555270235f98`,
`clk-mtk.c`
`b456c4d7ed69dc13510ce0d058dc4264cdfa468015882ca4fa7207c009fc2c5c`,
`clk-mux.c`
`43418d95fcfb466080f8aad85e732dd6024824c3261b8f00bcb48f1dc414367c`, and
`clk.c`
`7a3699dda6d9a6dba34844ff8179055a7612cae51ba76b4281aee2171d87ec12`.
No build, test, config generation, device access, boot or flash was performed.
