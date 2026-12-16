# MT6877 clock-driver initcall and USB clock suppliers

Date: 2026-12-01  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Exact factory Image observations

The Image initcall descriptor at offset `0x01cb8368` is named
`__initcall_64_2538_clk_mt6877_init3s`; the decoded level is `3s` (sync level
3), not a device-level callback. Its function pointer is the CFI entry
`0xffffff80092724b8` (`clk_mt6877_init$…cfi_jt`). The jump-table instruction
at Image offset `0x011f24b8` branches to the implementation at Image offset
`0x01bdb1d4`; the symbol map places the implementation at VA
`0xffffff8009c5b1d4`. The `0x1d859e0` value is the global platform-driver
object passed by that implementation (VA `0xffffff8009e059e0`).

The bounded raw disassembly is preserved in
`clk-mt6877-init-stock-disassembly-20261201.txt`. Exact instructions at
`0x01bdb1d4..0x01bdb1f0` establish:

| Address | Observation |
|---|---|
| `0x01bdb1d4` | function prologue; entry ABI has no arguments |
| `0x01bdb1dc..0x01bdb1e0` | form `x0 = &clk_mt6877_drv` at Image offset `0x01d859e0`, VA `0xffffff8009e059e0` |
| `0x01bdb1e4` | set `x1 = NULL` (owner argument) |
| `0x01bdb1e8` | direct call `platform_driver_register` at `0x809768` |
| `0x01bdb1ec..0x01bdb1f0` | return registration result in `w0` |

This agrees with the available reference implementation in
`sources/linux-4.19.191-kernel110-platform-base/drivers/clk/mediatek/clk-mt6877.c`:
`clk_mt6877_init()` registers `clk_mt6877_drv` and is annotated
`arch_initcall_sync`. The source is a structural comparison, not proof of
full Image/source equivalence. Exact CFI target and bounded raw listing are
in `clock-evidence/symbols.txt` and the commands/bytes are recoverable from
`vendor-4.19.Image`.

Other exact Image anchors in the same clock source family include
`clk_mt6877_probe` (`0x000641b34`), `clk_mt6877_apmixed_probe`
(`0x000641bd4`), `clk_mt6877_ifrao_probe` (`0x000641cb8`), and
`clk_mt6877_top_probe` (`0x000641d58`). The last-three names have CFI jump
entries in `clock-evidence/symbols.txt`. Factory initcall descriptors also
contain the per-block MT6877 clock registrations at level 3 and sync level
3 (`initcall-descriptor-callbacks-20261201.md`). Presence means linked code,
not successful registration or successful device probing at runtime.

## Donor-source delta established by Image instructions

`clock-evidence/clock-code.s` contains bounded exact Image instructions for
the four probe functions. The disassembly supports these source-level facts:

| Function | Exact Image behavior established | Source comparison |
|---|---|---|
| `clk_mt6877_probe` | `of_device_get_match_data`; NULL callback returns `-EINVAL`; otherwise indirect callback call, and nonzero result is logged at device error level before returning it. | Kernel110 source has the same control flow. |
| `clk_mt6877_apmixed_probe` | Find `mediatek,mt6877-dramc`; missing node logs and returns zero; property-read failure logs and returns `-EINVAL`; `dram_type == 8` selects one 13-entry PLL table, all other values the other 13-entry table; registration helper gets block ID 0. | Both donors have the same broad branch, but the table contents and diagnostic details still need parity review. |
| `clk_mt6877_ifrao_probe` | Allocate 63 one-cell slots, register the IFRAO gate table, add provider, log registration failure, return status. Image contains the `init begin/end` format string and corresponding callsites. | BL8000/Xiaomi structural file enables `MT_CCF_BRINGUP=1`; kernel110-platform-base sets it to `0`, which removes those callsites. Kernel110 file therefore is not byte/behavior-equivalent as currently configured. |
| `clk_mt6877_top_probe` | Get MEM resource 0; map it; return pointer error on mapping failure; allocate 206 one-cell slots; register 118 factors, 63 muxes and 21 composites in that order; add provider; return provider status. Image contains bring-up log callsites. | All top factor/mux/composite tables now match exact Image descriptor data; probe control-flow and complete error/log instruction parity remain open. |

The symbol/string evidence for `%s init begin` is Image string offset
`0x17506fd` (format begins one byte earlier at `0x17506fc`), and the
`ifrao_probe` callers pass their function name. This is positive evidence for
the bring-up logging branch in the factory binary. `MT_CCF_BRINGUP=1` in the
BL8000/Xiaomi structural source aligns with this evidence; the kernel110 file's
`MT_CCF_BRINGUP=0` does not. Neither donor is promoted as an authoritative
complete driver: the exact Image remains authoritative, and the complete
tables, per-compatible match data, and remaining probe paths still require
review/reconstruction.

## USB clock-provider dependency in the captured stock DT

The captured Android stock tree at `diagnostics/hardware/device-tree-live.dts`
has `/usb0@11201000` with:

```dts
clocks = <0x45 0x24 0x7a 0x0c 0x45 0x2d 0x45 0x33>;
clock-names = "sys_ck", "ref_ck", "dma_ck", "host_ck";
```

Phandle `0x45` is `mediatek,mt6877-infracfg_ao`; `0x7a` is
`mediatek,mt6877-apmixedsys`. Exact factory clock-table extracts in
`clock-evidence/selected-tables.txt` identify infracfg clock ID 36 as
`ifrao_ssusb` (parent `fusb_ck`) and ID 51 as `ifrao_ssusb_xhci` (parent
`fssusb_xhci_ck`); topckgen clock IDs 154/155 are `usb_sel` and
`ssusb_xhci_sel`, with derived clocks 99/100. Thus this DT dependency reaches
the full MT6877 topckgen/infracfg/apmixed providers, not just the MTU3
consumer.

## Reconstruction state and remaining gaps

The captured stock config enables `CONFIG_COMMON_CLK_MT6877=y` and multiple
MT6877 clock blocks. The active reconstruction now has a candidate
`clk-mt6877.c`, its `clk-mt6877.h` and mux helper pair, `COMMON_CLK_MT6877`
Kconfig/Kbuild wiring, and the stock-style defconfig selection. Its PLL
metadata now carries per-table `pcwibits`; the active PLL recalc/set-rate code
uses that value with the generic integer-bit fallback, matching the recovered
candidate implementation shape. The full
the incomplete USB-only experiment is no longer selectable in the active
Kconfig/Kbuild. Its source is retained as an audit artifact at
`clock-evidence/candidate/clk-mt6877-usb-incomplete-experimental.c`; the active
reconstruction has one full MT6877 provider path. The imported code is kernel110-platform-base scaffolding
(original donor file SHA-256
`179cee27f2d1040fc48b46da741c36e4ca49df444528611e7a3296700ec3558e`), with
`MT_CCF_BRINGUP` restored to 1 from exact Image logging evidence and LPDDR5
selector set to the binary-confirmed value 8. The whole file remains a
candidate, not a claim of source parity.

The exact-Image IFRAO, top fixed-factor, top mux, top composite and APMIXED PLL tables were then checked
with `analysis/scripts/audit_mt6877_clock_table_parity.py`. The hash-guarded
run reports 63/63 IFRAO gate descriptors, 118/118 fixed factors, 63/63 mux
descriptors, 21/21 composite descriptors and 26/26 PLL descriptors with zero mismatches. Gate comparison covers ID, name, parent,
bank-specific status/clear/set offsets and bit. Factor comparison covers ID,
name, parent, multiplier and divisor. Mux comparison covers ID, name, parent
array, flags, mux/set/clear/update registers, shift, width, gate bit and update
bit, including the `INV_OFS` sentinel encoded as unsigned 32-bit `0xffffffff`
in the extracted Image table. Reproducible output for the latest run is
`clock-evidence/core-clock-table-parity-20261202.json`; the 2026-12-01 output
is retained as historical evidence. This closes source-table parity for every
IFRAO gate (including USB gate IDs 36/51), every top fixed factor, all top
muxes and both 13-entry PLL variants. PLL comparison covers IDs/names,
register offsets and masks, flags, reset mask, tuner metadata, post-divider
position, PCW position/width, integer bits and fmin/fmax. Provider probe/helper
semantics, peripheral clock blocks and complete donor/Image parity remain open.

The 2026-12-02 PLL review has partially checked Image `prepare`, `unprepare`,
`is_prepared`, and the rate-operation semantics against the BL8000 helper. The
`clk_ops` object and its active CFI callback targets are decoded; registration
and error-path parity remains open. A whole-Image immediate-`BL` scan found no direct call to
`pll_force_off` (`0x641af4`), and the only exact VA byte hit is the KALLSYMS
address array, not a callback table. This is negative-reference evidence only;
computed/indirect call forms and the routine's trigger remain unresolved.

The composite check exposed and fixed a reconstruction ABI omission. Image
`mtk_clk_register_composite` reads descriptor byte `0x39` and copies it to
`struct clk_mux.flags`; byte `0x3a` is signed `num_parents`, and the registration
loop advances descriptors by `0x40`. The active reconstruction had omitted
`u8 mux_flags` and the corresponding `mux->flags = mc->mux_flags` assignment.
Both are restored. The parity script now checks all 15 structure field offsets
and 64-byte size, then all 21 active descriptors including pointer/string
fields, register offsets, flags, shifts, widths and parent counts. All match the
exact Image SHA above. The Xiaomi/BL8000 donor independently confirms the
`mux_flags` field and assignment; it was used as a cross-check, while the Image
remains authoritative.

The bounded helper review now also covers the registration path. Image
`mtk_clk_register_composite` at `0x63e9a8` allocates mux/gate/divider helpers
only when their signed shifts are nonnegative, fills MMIO address, mask/shift,
lock and mux flags, selects either the parent array/count or one direct parent,
and passes the assembled hw/ops tuple to `clk_register_composite`. Allocation
or registration failures free the allocated helpers and return an error
pointer. Image `mtk_clk_register_composites` at `0x63ebd8` iterates with
`0x40` stride, skips an already valid onecell slot, logs individual failures
and continues, and stores each successful clock. The restored active source
has the same branch and ownership behavior, including the restored mux flags.
`clk_mt6877_top_probe` (`0x641d58`) calls factors, muxes, composites in that
order and only propagates the provider-registration result; the active C source
has the same order. This is bounded semantic parity, not compiler-level parity
for every instruction or every shared helper callsite.

## I2C wrapper clock provider and shared gate ABI

The exact Image's `clk_mt6877_i2c_probe` (`0xffffff80080be90c`) reads match
data from `pdev->dev`, returns `-EINVAL` if absent, indirect-calls the selected
block probe with `pdev`, and logs/returns a nonzero status. Ghidra's bounded
analysis used a 1,144-byte slice extracted from the exact Image range
`[0x3e90c, 0x3ed84)`; the slice SHA is
`d5df9634649fbcef2e2c6f2f41bb281df6a13c2131f0e2c64d31c4708e7a4774`, with
entry VA `0xffffff80080be90c`. The byte range includes the dispatch function
and six block probes, stopping at the next KALLSYMS function boundary.

| Image function VA | DT compatible suffix | Descriptor count | Descriptor array VA |
|---|---|---:|---|
| `0xffffff80080be9ac` | `imp_iic_wrap_c` | 2 | `0xffffff80099deca0` |
| `0xffffff80080bea50` | `imp_iic_wrap_e` | 1 | `0xffffff80099dec50` |
| `0xffffff80080beaf4` | `imp_iic_wrap_n` | 1 | `0xffffff80099dec00` |
| `0xffffff80080beb98` | `imp_iic_wrap_s` | 4 | `0xffffff80099deaf0` |
| `0xffffff80080bec3c` | `imp_iic_wrap_w` | 1 | `0xffffff80099deaa0` |
| `0xffffff80080bece0` | `imp_iic_wrap_ws` | 3 | `0xffffff80099de9d0` |

Each probe reads `pdev->dev.of_node` at `pdev+0x308`, allocates exactly the
listed number of onecell slots, registers the corresponding static gate array,
adds `of_clk_src_onecell_get`, logs provider failure and returns that status.
All 12 descriptors were decoded directly from Image and match active source on
ID, name, parent `fi2c_pseudo_ck`, shift, register tuple (`sta=0xe00`,
`clr=0xe04`, `set=0xe08`), zero flags and null power-status pointer. The
factory DT's `i2c5` node consumes phandle `0xc8`, the `imp_iic_wrap_s` provider,
clock ID 0 (`imps_ap_clock_i2c5`); this is on the Type-C/PMIC initialization
path, not evidence that the USB data controller itself completed probe.

The shared Image `mtk_clk_register_gates` at `0x63e86c` advances descriptors
by `0x40`, reads `flags` at `+0x30` and `pwr_stat` at `+0x38`, resolves the
optional `pwr-regmap` phandle and passes both fields to
`mtk_clk_register_gate`. This exposed another reconstruction ABI omission:
active `struct mtk_gate` had only 48 bytes, while Image requires 64 bytes with
`flags@0x30` and `pwr_stat@0x38`. Restored those fields, the gate registrar's
optional power-regmap lookup, and the gate creation API/storage. The exact
Image gate allocation is 64 bytes; it stores `pwr_stat`/`pwr_regmap` at offsets
`0x30/0x38` and combines descriptor flags with `CLK_SET_RATE_PARENT` and
`CLK_OPS_PARENT_ENABLE` (`0x1004`).

The same Image body at `mtk_clk_register_gates` (`0xffffff80086be86c`,
`clock-evidence/clock-code.s:190..268`) establishes its error contract. ABI is
`(node, gate_table, count, clk_data)`. NULL `clk_data` returns `-ENOMEM`; a
failed `syscon_node_to_regmap(node)` logs and returns its pointer errno; an
invalid optional `pwr-regmap` is converted to NULL. During the `0x40`-stride
loop, an already-populated onecell slot is skipped, each gate-constructor
error is logged and skipped, and successful gates are stored. After the loop
the helper returns zero even if individual gates failed. The block probes
ignore this helper's result and return only `of_clk_add_provider()` status.
Therefore a successful provider-add status alone does not establish that all
clock IDs were registered. The active helper has the same checks, per-gate
continue behavior and return contract. This closes this helper's bounded
semantic path; it does not establish runtime regmap or per-gate success.

The I2C table's shared operations object at `0xffffff8009a56380` has CFI targets
at `clk_ops` offsets `0x20/0x28/0x30/0x38`: `mtk_cg_enable` (`0x926ab58`),
`mtk_cg_disable` (`0x9263558`), `mtk_cg_is_enabled` (`0x926ab1c`), and
`mtk_cg_disable_unused` (`0x926359c`). Restored the power-aware `is_enabled`
wrappers, `disable_unused` callbacks, dummy disable ops, and private power
metadata fields from the observed Image behavior. The Image-backed parity
script now verifies the `mtk_gate` field offsets/size, all 12 I2C gate records,
and these four CFI slots alongside the previously checked clock tables; the
2026-12-02 JSON report shows zero mismatches. The REA dossiers came from the
bounded raw slice named above; Ghidra calls the stripped entries `entry`/`FUN_*`,
so the names below are joined back by exact KALLSYMS addresses, not inferred
from slice labels:

| Full Image function | Role / result | REA Evidence ID |
|---|---|---|
| `0xffffff80080be90c` | Match-data dispatch; missing callback returns `-EINVAL`; callback error is logged and propagated. | `ev_70b87be9b9634a2b7106de325e95960dbce268fe9d9a15bc3475d3ea151103a0` |
| `0xffffff80080be9ac` | `imp_iic_wrap_c`, 2 clocks. | `ev_275c83a6a63474d6aebfc665001acd55c20ba9af1e0672f81d02b119af123d25` |
| `0xffffff80080bea50` | `imp_iic_wrap_e`, 1 clock. | `ev_b68c157576850f570dc07416f95b60a3c0686f36887600095f15be593c967ead` |
| `0xffffff80080beaf4` | `imp_iic_wrap_n`, 1 clock. | `ev_69a8b3146a66f34b51843ae719258d2b9868b48958227f59a580fa346449aa11` |
| `0xffffff80080beb98` | `imp_iic_wrap_s`, 4 clocks; supplies stock I2C5 clock ID 0. | `ev_54e627f0f02cb58f8696b196d84277b2958ce671876c82076497e85d27ecf088` |
| `0xffffff80080bec3c` | `imp_iic_wrap_w`, 1 clock. | `ev_d98e6b24ac73c97128dc2a97f64672e523a329a92d212b27f74cfc003f1461b3` |
| `0xffffff80080bece0` | `imp_iic_wrap_ws`, 3 clocks. | `ev_69be805efbc5e556d102e3262b239a0300505b79b08c36db565e61482857e27a` |

Every block probe uses `pdev` as its argument, the node at `pdev+0x308`, its
array pointer/count, and a shared provider-registration sequence. The separate
raw listing `clock-evidence/clock-code.s` and exact full-Image SHA above remain
the source anchors for the gate registrar and descriptor tables.

The 2026-12-02 allocator review corrected the top-provider slot count: exact
Image `clk_mt6877_top_probe` passes `w0=0xce` (206) to
`mtk_alloc_clk_data` at `0x63e590`, matching `CLK_TOP_NR_CLK=206`. The
allocator's bounded body allocates the one-cell structure and `206 * 8` bytes
for pointers, stores `clk_num`, and initializes each slot to `ERR_PTR(-ENOENT)`;
allocation failure frees the structure and returns NULL. This agrees with the
active source. Earlier `512 slots` wording is erroneous and superseded; the
top provider then registers 118 factors, 63 muxes and 21 composites.

The exact initcall ABI/registration and the candidate source/Kconfig path are
now restored at source level. A fresh stock-config/Kconfig comparison found
12 enabled MT6877 peripheral clock symbols were absent from the active
reconstruction. All 12 now have restored provider sources and Image-backed
table parity (details below); no provider from this stock-config set remains
missing. The BL8000 donor Makefile maps the full set to
`clk-mt6877-apu.c`, `clk-mt6877-audsys.c`, `clk-mt6877-cam.c`,
`clk-mt6877-img.c`, `clk-mt6877-ipe.c`, `clk-mt6877-mdp.c`,
`clk-mt6877-mfgcfg.c`, `clk-mt6877-mm.c`, `clk-mt6877-msdc.c`,
`clk-mt6877-scp_par.c`, `clk-mt6877-vde.c`, and `clk-mt6877-ven.c` respectively.
The 12 provider tables now have Image-backed reviews; donor presence alone was
not used as parity evidence. Provider-helper/control-flow parity and runtime
probe state remain open. The reconstruction
defconfig also had a duplicate `CONFIG_COMMON_CLK_MT6877=y`, now removed; the
single remaining entry is at line 30 and the I2C wrapper selector remains
enabled. Still open: full peripheral probe/helper parity, full PLL helper
source behavior, and
clock-consumer defer/order handling against the complete stock DT; and
attribute provider registration/runtime state to #103. This does not prove
that the initcall ran, that any provider probe succeeded, or that the captured
live DT is byte-identical to #103's final FDT. No build, test, flash, or device
operation was performed.

### Stock clock initcall ordering — exact Image, 2026-12-02

The descriptor inventory places the 13 peripheral clock-driver initcalls at
level `3` in this exact link order: APU, AUDSYS, CAM, IMG, I2C, IPESYS, MDPSYS,
MFGCFG, DISPSYS, MSDC, SCP_ADSP, VDE, VEN. Their descriptor range is
`0x01cb82a0..0x01cb8300` (8-byte stride); the callbacks register platform
drivers, they do not themselves register clock providers. The root
`clk_mt6877_init` descriptor is at `0x01cb8368`, level `3s`, and the
`of_platform_default_populate_init` descriptor follows at `0x01cb8388`, also
level `3s`. Thus the Image registers all 13 child clock platform drivers,
registers the root MT6877 clock driver, then starts default DT platform-device
population. This is static descriptor/link order, not evidence that a probe
ran or succeeded. The active reconstruction Makefile was reordered to match
the Image; its source annotations match the observed levels. The extended
peripheral parity script now verifies all 13 object/initcall entries, the
root and OF-population sync initcalls, and all 163 table records in one
hash-guarded run (`matched: true`, zero mismatches). Evidence: `initcall-descriptor-callbacks-20261201.md`, `android-sync-state-driver-core-source-gap-20261201.md`, and `clock-evidence/peripheral-clock-table-parity-20261202.json`.

As a concrete probe-body cross-check, Ghidra's exact-Image dossier for
`clk_mt6877_mm_probe` at `0xffffff80080bef70` (`ev_69ddf38d3c50b8188bfadebb51354f0c2f33f29885c9a77167a998d8983f0b8c`) shows the node load at `pdev+0x308`, allocation of 26 slots, gate-table registration, provider-add call, error-only log branch, final init log, and return of the provider-add result. The active `clk_mt6877_mm_probe` has that same sequence. This is one probe's bounded semantic comparison; it does not close full source-to-instruction parity for every peripheral probe or shared helper.

## AUDSYS provider: Image table and active reconstruction

The stock Image identifies `clk_mt6877_audsys_probe` at VA
`0xffffff80080be3f4` (Image offset `0x3e3f4`). Its bounded Ghidra dossier is
`ev_d202298c65054196b6f7db7c1ad72a6e92631edb3d300b93455153e4eb534b4b`;
the retained pseudocode view is `ev_98a069a8737dc908801bf63ab31cf24cb051f0e82d7548e43e7f1f8ae8df6e9f`.
The probe takes `pdev`, obtains the OF node from `pdev+0x308`, allocates
`0x17` (23) onecell slots, registers 23 gate descriptors beginning at VA
`0xffffff80099dd0f8`, adds `of_clk_src_onecell_get`, logs and returns the
provider-registration status. Its match-table symbol is
`of_match_clk_mt6877_audsys` at `0xffffff80099dcf68`; its init function is
`clk_mt6877_audsys_init` at `0xffffff8009c24078`, with level-3 initcall
descriptor symbol at `0xffffff8009d382a8`. These are linked-image facts; they
do not establish runtime execution or successful probe.

Decoded directly from the exact factory Image (SHA-256 stated above), the
23-entry array uses 64-byte records and matches the BL8000 donor descriptor
table and the newly restored active source by ID, gate name, parent, register
bank, shift, operations pointer, flags and power-status pointer. Image bank 0
uses `(sta, clr, set)=(0,0,0)`; bank 1 uses `(4,4,4)`. Both point at the same
`mtk_clk_gate_ops_no_setclr` object (`0xffffff8009a566c0`), have zero flags and
share power metadata at `0xffffff8009d8de88`, decoded as
`(pwr_ofs=0xef0, pwr2_ofs=0xef4, other_ofs=-1, mask=BIT(21), val=BIT(21))`.
The stock live DT has matching `mediatek,mt6877-audiosys` node at
`/syscon@11210000`, `pwr-regmap=<0x39>`, and the AFE consumer uses provider
phandle `0xd3` for IDs 0 through 22. This ties the table to a real stock-DT
consumer, without proving that the consumer or provider probed at runtime.

| ID | Gate | Parent | Bank / shift |
|---:|---|---|---|
| 0 | `aud_afe` | `audio_ck` | 0 / 2 |
| 1 | `aud_22m` | `aud_engen1_ck` | 0 / 8 |
| 2 | `aud_24m` | `aud_engen2_ck` | 0 / 9 |
| 3 | `aud_apll2_tuner` | `aud_engen2_ck` | 0 / 18 |
| 4 | `aud_apll_tuner` | `aud_engen1_ck` | 0 / 19 |
| 5 | `aud_tdm_ck` | `aud_1_ck` | 0 / 20 |
| 6 | `aud_adc` | `audio_ck` | 0 / 24 |
| 7 | `aud_dac` | `audio_ck` | 0 / 25 |
| 8 | `aud_dac_predis` | `audio_ck` | 0 / 26 |
| 9 | `aud_tml` | `audio_ck` | 0 / 27 |
| 10 | `aud_nle` | `audio_ck` | 0 / 28 |
| 11 | `aud_connsys_i2s_asrc` | `audio_ck` | 1 / 12 |
| 12 | `aud_general1_asrc` | `audio_ck` | 1 / 13 |
| 13 | `aud_general2_asrc` | `audio_ck` | 1 / 14 |
| 14 | `aud_dac_hires` | `audio_h_ck` | 1 / 15 |
| 15 | `aud_adc_hires` | `audio_h_ck` | 1 / 16 |
| 16 | `aud_adc_hires_tml` | `audio_h_ck` | 1 / 17 |
| 17 | `aud_adda6_adc` | `audio_ck` | 1 / 20 |
| 18 | `aud_adda6_adc_hires` | `audio_h_ck` | 1 / 21 |
| 19 | `aud_3rd_dac` | `audio_ck` | 1 / 28 |
| 20 | `aud_3rd_dac_predis` | `audio_ck` | 1 / 29 |
| 21 | `aud_3rd_dac_tml` | `audio_ck` | 1 / 30 |
| 22 | `aud_3rd_dac_hires` | `audio_h_ck` | 1 / 31 |

The active reconstruction now includes `clk-mt6877-audsys.c`, its
`COMMON_CLK_MT6877_AUDIOSYS` Kconfig/Makefile entry, the stock defconfig
selection, and the `GATE_PWR_STAT` initializer required by this and other
vendor-derived providers. The restored provider file is byte-identical to the
BL8000 donor (`40fef996f926c626d906296237a3c994750e274085b479f28790b86c7cd7b77b`);
the donor remains only a source-shape cross-check, while the table and probe
facts above come from the Image. Build/compile validation remains intentionally
deferred during this static audit.

## CAM provider: Image dispatch and gate tables

The exact Image has the match-data dispatcher `clk_mt6877_cam_probe` at
`0xffffff80080be498`; bounded decompilation shows it gets match data, returns
`-EINVAL` when absent, calls the selected callback with `pdev`, and logs and
propagates callback errors. Its three callback entries are CFI branch stubs:
Image instructions at offsets `0x11ef0f8`, `0x11ef0fc`, and `0x11ef100` branch
to `clk_mt6877_cam_m_probe` (`0xffffff80080be538`),
`clk_mt6877_cam_ra_probe` (`0xffffff80080be5dc`), and
`clk_mt6877_cam_rb_probe` (`0xffffff80080be680`) respectively. The dispatch
table at `of_match_clk_mt6877_cam` (`0xffffff80099dd6d0`) binds these entries,
in order, to `mediatek,mt6877-camsys_main`, `mediatek,mt6877-camsys_rawa`, and
`mediatek,mt6877-camsys_rawb`. The driver init function is
`clk_mt6877_cam_init` (`0xffffff8009c24098`), with level-3 initcall descriptor
at `0xffffff8009d382b0`.

Each selected block probe takes `pdev`, reads the node at `pdev+0x308`, allocates
onecell data for the exact table length, registers the gates, adds
`of_clk_src_onecell_get`, logs provider errors and returns the provider status.
The exact Image arrays are: 16 main-camera entries at
`0xffffff80099ddb90`, 3 RAW-A entries at `0xffffff80099ddac0`, and 3 RAW-B
entries at `0xffffff80099dd9f0`. All 22 decoded records match the BL8000 donor
and restored active source on ID/name/parent/shift, ops pointer, flags, register
tuple and power-status object. All parents are `cam_ck`; the register tuple is
`(sta,clr,set)=(0,8,4)`, operations are the shared
`mtk_clk_gate_ops_setclr` object (`0xffffff8009a56380`), and descriptor flags
are zero. The three power tuples are `(0xef0,0xef4,-1,BIT(23),BIT(23))` for
main, `BIT(24)` for RAW-A and `BIT(25)` for RAW-B.

| Block | IDs / gate shifts | Power bit |
|---|---|---:|
| CAM main | `0 cam_m_larb13/0`, `1 cam_m_larb14/2`, `2 cam_m_cam/6`, `3 cam_m_camtg/7`, `4 cam_m_seninf/8`, `5 cam_m_camsv0/9`, `6 cam_m_camsv1/10`, `7 cam_m_camsv2/11`, `8 cam_m_camsv3/12`, `9 cam_m_ccu0/13`, `10 cam_m_ccu1/14`, `11 cam_m_mraw0/15`, `12 cam_m_ccu_gals/18`, `13 cam_m_cam2mm_gals/19`, `14 cam_m_camsv4/20`, `15 cam_m_pda/21` | 23 |
| RAW-A | `0 cam_ra_larbx/0`, `1 cam_ra_cam/1`, `2 cam_ra_camtg/2` | 24 |
| RAW-B | `0 cam_rb_larbx/0`, `1 cam_rb_cam/1`, `2 cam_rb_camtg/2` | 25 |

The stock live DT contains the matching three syscon nodes at `0x1a000000`,
`0x1a04f000`, and `0x1a06f000`, with phandles `0x83`–`0x85`; each points its
`pwr-regmap` at `0x39`. The active reconstruction now includes
`clk-mt6877-cam.c`, `COMMON_CLK_MT6877_CAM` Kconfig/Makefile wiring, and the
stock defconfig selector. The restored source is byte-identical to the BL8000
donor (`1ad86b88b41751b6277e9cf07e05040c833851f734b807f44859db03374d6c6b`).
Static Image/DT facts and source parity do not prove runtime binding or
successful registration; build/compile validation remains deferred.

## IMG provider: Image dispatch and gate tables

The exact Image dispatcher `clk_mt6877_img_probe` at
`0xffffff80080be724` has the same match-data contract as the CAM dispatcher:
missing callback returns `-EINVAL`; otherwise it calls the selected callback
with `pdev`, logs a nonzero result and propagates it. The match table at
`of_match_clk_mt6877_img` (`0xffffff80099ddfa0`) binds
`mediatek,mt6877-imgsys1` and `mediatek,mt6877-imgsys2` to CFI branch entries
at Image offsets `0x11ef108` and `0x11ef10c`; those instructions branch to
`clk_mt6877_imgsys1_probe` (`0xffffff80080be7c4`) and
`clk_mt6877_imgsys2_probe` (`0xffffff80080be868`). The init function is
`clk_mt6877_img_init` (`0xffffff8009c240b8`), with level-3 initcall descriptor
at `0xffffff8009d382b8`.

The two probes take `pdev`, read `pdev+0x308`, allocate 3 and 6 onecell slots,
register static arrays at `0xffffff80099de388` and `0xffffff80099de1f8`, add
`of_clk_src_onecell_get`, and return its status after logging errors. All 9
Image records match the BL8000 donor and restored active source on ID/name,
parent `img1_ck`, shift, ops, flags, register tuple and power-status pointer.
Both use `(sta,clr,set)=(0,8,4)`, the shared
`mtk_clk_gate_ops_setclr` (`0xffffff8009a56380`) and zero descriptor flags.
Image power-status objects decode to `(0xef0,0xef4,-1,BIT(9),BIT(9))` for
IMGSYS1 and `(0xef0,0xef4,-1,BIT(10),BIT(10))` for IMGSYS2.

| Block | ID / gate / shift |
|---|---|
| IMGSYS1 | `0 imgsys1_larb9/0`, `1 imgsys1_dip/2`, `2 imgsys1_gals/12` |
| IMGSYS2 | `0 imgsys2_larb9/0`, `1 imgsys2_larb10/1`, `2 imgsys2_mfb/6`, `3 imgsys2_wpe/7`, `4 imgsys2_mss/8`, `5 imgsys2_gals/12` |

The captured stock DT has matching syscon nodes at `0x15020000` and
`0x15820000`, phandles `0x95` and `0x96`, and `pwr-regmap=<0x39>`. The active reconstruction now includes
`clk-mt6877-img.c`, `COMMON_CLK_MT6877_IMG` Kconfig/Makefile wiring, and the
stock defconfig selector. The restored file is byte-identical to the BL8000
donor (`3e8ffc2fa89b1224b60de34e2651b8d7989a084a29506cc2577f73d89f1c502d`); static provider evidence does not prove runtime registration or
consumer readiness.

## MFGCFG provider: GPU clock gate

The exact Image function `clk_mt6877_mfgcfg_probe` at
`0xffffff80080beecc` takes `pdev`, reads `pdev+0x308`, allocates one onecell
slot, registers one descriptor at `0xffffff80099df8c8`, adds
`of_clk_src_onecell_get` and returns the provider status after logging errors.
The compatible table at `of_match_clk_mt6877_mfgcfg`
(`0xffffff80099df738`) matches `mediatek,mt6877-mfgcfg`; init is at
`0xffffff8009c24138` with level-3 initcall descriptor
`0xffffff8009d382d8`.

The descriptor is ID 0 `mfgcfg_bg3d`, parent `mfg_internal2_ck`, shift 0,
register tuple `(sta,clr,set)=(0,8,4)`, shared setclr ops
`0xffffff8009a56380`, zero flags, and power metadata
`(0xef8,0xefc,-1,0x3f,0x3f)`. The exact Image entry matches the BL8000 donor
and the restored active source. The stock DT has compatible
`mediatek,mfgcfg`/`mediatek,mt6877-mfgcfg` at `0x13fbf000`, phandle `0xeb`,
with `pwr-regmap=<0x39>`.

The active reconstruction now includes `clk-mt6877-mfgcfg.c`, the
`COMMON_CLK_MT6877_MFGCFG` Kconfig/Makefile entry, and the stock defconfig
selection. The file is byte-identical to the BL8000 donor
(`44212a8061b70bf257b8bcec46af8ba42c1826eea98ab3dba21a013d789b7069`). The
matching node is present in this DT capture, but probe success/runtime binding
is not established.

## MSDC provider: one gate and DT caveat

The exact Image dispatcher `clk_mt6877_msdc_probe` at
`0xffffff80080bf014` reads match data, returns `-EINVAL` if absent, invokes the
selected callback with `pdev`, then logs and returns callback errors. Its
block function `clk_mt6877_msdc0_probe` is at `0xffffff80080bf0b4`, allocates
one clock slot, reads the node at `pdev+0x308`, registers one descriptor at
`0xffffff80099e02d0`, adds `of_clk_src_onecell_get` and returns that provider
status. `of_match_clk_mt6877_msdc` is at `0xffffff80099e0140`; the source
candidate has one compatible, `mediatek,mt6877-msdc0sys`, whose match data
selects the MSDC0 callback. Driver init is at `0xffffff8009c24178`, with
level-3 initcall descriptor at `0xffffff8009d382e8`.

The single exact Image descriptor is ID 0, `msdc0_msdc_rx`, parent
`msdc_new_rx_ck`, shift 0, register tuple `(sta,clr,set)=(0x68,0x68,0x68)`,
zero flags and null power metadata. It uses the inverse no-setclr operations
object at `0xffffff8009a56790`. This agrees with the BL8000 donor descriptor
and restored active file, including `CLK_MSDC0_NR_CLK=1`.

The captured Android stock DT does not contain `mediatek,mt6877-msdc0sys`.
It contains `msdc0_top@11f50000` with compatible `mediatek,msdc0_top`, which is
a different node and must not be treated as this clock provider. Therefore the
linked driver/config are proven, but binding/probe of this clock provider is
not shown by this DT capture. The active reconstruction now includes
`clk-mt6877-msdc.c`, `COMMON_CLK_MT6877_MSDC` Kconfig/Makefile wiring, and the
stock defconfig selector; source is byte-identical to the BL8000 donor.
Whether this compatible exists in the exact #103 handoff DT remains unknown.

## IPESYS provider: gate table and power metadata

The exact Image's `clk_mt6877_ipe_probe` is at `0xffffff80080bed84`. It takes
`pdev`, reads its OF node from `pdev+0x308`, allocates 8 onecell slots,
registers 8 gate records at `0xffffff80099deec0`, adds
`of_clk_src_onecell_get`, logs provider-registration failure and returns that
status. The compatible table at `of_match_clk_mt6877_ipe` (`0xffffff80099ded30`)
matches `mediatek,mt6877-ipesys`; `clk_mt6877_ipe_init` is at
`0xffffff8009c240f8`, with level-3 descriptor `0xffffff8009d382c8`.

The exact Image's 8 records match the BL8000 donor and active restoration by
ID, name, parent, shift, ops pointer, flags, register tuple and power pointer.
The records are `ipe_larb19`/`ipe_ck`/0, `ipe_larb20`/`ipe_ck`/1,
`ipe_smi_subcom`/`ipe_ck`/2, `ipe_fd`/`ipe_ck`/3, `ipe_fe`/`ipe_ck`/4,
`ipe_rsc`/`ipe_ck`/5, `ipe_dpe`/`dpe_ck`/6, and `ipe_gals`/`ipe_ck`/8.
All use `(sta,clr,set)=(0,8,4)`, `mtk_clk_gate_ops_setclr`
(`0xffffff8009a56380`), zero flags and power metadata
`(0xef0,0xef4,-1,BIT(11),BIT(11))`.

The captured stock DT has `mediatek,mt6877-ipesys` at `0x1b000000`, phandle
`0x86`, with `pwr-regmap=<0x39>`. The active reconstruction now includes
`clk-mt6877-ipe.c`, the `COMMON_CLK_MT6877_IPESYS` Kconfig/Makefile entry, and
the stock defconfig selection. The file is byte-identical to the BL8000 donor
(`8e9db6560c5cf1e5573d0b8a6ed97dc08210db47deefcf14e0791d9cf679bc50`). The
Image and DT prove static provider availability and a matching node, not that
the provider or its consumers bound at runtime.

## MDPSYS provider: two gate banks

The exact Image function `clk_mt6877_mdp_probe` at `0xffffff80080bee28` takes
`pdev`, reads the OF node from `pdev+0x308`, allocates 19 onecell slots,
registers 19 descriptors at `0xffffff80099df260`, adds
`of_clk_src_onecell_get`, logs provider-registration failures and returns the
provider status. The compatible table at `of_match_clk_mt6877_mdp`
(`0xffffff80099df0d0`) matches `mediatek,mt6877-mdpsys`; init is at
`0xffffff8009c24118`, with level-3 descriptor `0xffffff8009d382d0`.

The exact table matches all 19 BL8000 donor and active-source descriptors.
Records 0–16 use bank 0 `(sta,clr,set)=(0x100,0x108,0x104)` and shifts
`0..13,15..17`; records 17–18 use bank 1 `(0x120,0x128,0x124)` at shifts 0
and 8. The names/parents by ID are: 0 `mdp_rdma0`/`mdp0_ck`; 1
`mdp_tdshp0`/`mdp0_ck`; 2 `mdp_img_dl_async0`/`mdp0_ck`; 3
`mdp_img_dl_async1`/`mdp0_ck`; 4 `mdp_rdma1`/`mdp0_ck`; 5
`mdp_tdshp1`/`mdp0_ck`; 6 `mdp_smi0`/`mdp0_ck`; 7 `mdp_apb_bus`/`mdp0_ck`;
8 `mdp_wrot0`/`mdp0_ck`; 9 `mdp_rsz0`/`mdp0_ck`; 10 `mdp_hdr0`/`mdp0_ck`;
11 `mdp_mutex0`/`mdp0_ck`; 12 `mdp_wrot1`/`mdp0_ck`; 13
`mdp_color0`/`mdp0_ck`; 14 `mdp_aal0`/`mdp0_ck`; 15 `mdp_aal1`/`mdp0_ck`;
16 `mdp_rsz1`/`mdp0_ck`; 17 `mdp_img_dl_rel0_as0`/`mdp0_ck`; 18
`mdp_img_dl_rel1_as1`/`mdp0_ck`. All use shared setclr operations
`0xffffff8009a56380`, zero flags, and power metadata
`(0xef0,0xef4,-1,BIT(18),BIT(18))`.

The captured stock DT contains the compatible syscon at `0x1f000000`, phandle
`0x81`, with `pwr-regmap=<0x39>`. The active reconstruction now includes
`clk-mt6877-mdp.c`, `COMMON_CLK_MT6877_MDPSYS` Kconfig/Makefile wiring and the
stock defconfig selection. The restored file is byte-identical to the BL8000
donor (`fd411dad2cf4c942921359cfc629fc83f9a7f14bfef2ac33ae70cfc302e0ad06`).
Static presence and node compatibility do not prove runtime binding or
consumer readiness.

## DISPSYS provider: display gate banks

The exact Image function `clk_mt6877_mm_probe` at `0xffffff80080bef70` takes
`pdev`, reads the OF node at `pdev+0x308`, allocates 26 onecell slots,
registers the array at `0xffffff80099dfaa8`, adds `of_clk_src_onecell_get`, and
returns the provider status after logging errors. Its compatible is
`mediatek,mt6877-dispsys`, from `of_match_clk_mt6877_mm`
(`0xffffff80099df918`); init is at `0xffffff8009c24158`, with level-3 initcall
descriptor at `0xffffff8009d382e0`.

All 26 Image records match the BL8000 donor and active restored source. IDs
0–23 are bank 0 `(sta,clr,set)=(0x100,0x108,0x104)` at shifts
`0..11,13..19,22..26`; IDs 24–25 are bank 1 `(0x1a0,0x1a8,0x1a4)` at shifts
0 and 10. In ID order the names are `mm_disp_mutex0`, `mm_apb_bus`,
`mm_disp_ovl0`, `mm_disp_rdma0`, `mm_disp_ovl0_2l`, `mm_disp_wdma0`,
`mm_disp_ccorr1`, `mm_disp_rsz0`, `mm_disp_aal0`, `mm_disp_ccorr0`,
`mm_disp_color0`, `mm_smi_infra`, `mm_disp_gamma0`, `mm_disp_postmask0`,
`mm_disp_spr0`, `mm_disp_dither0`, `mm_smi_common`, `mm_disp_cm0`, `mm_dsi0`,
`mm_smi_gals`, `mm_disp_dsc_wrap`, `mm_smi_iommu`, `mm_disp_ovl1_2l`,
`mm_disp_ufbc_wdma0`, `mm_dsi0_dsi_domain`, and `mm_disp_26m_ck`. Every parent
is `disp0_ck`; each uses `mtk_clk_gate_ops_setclr`
(`0xffffff8009a56380`), zero flags and power tuple
`(0xef0,0xef4,-1,BIT(18),BIT(18))`.

The stock DT has the matching syscon node at `0x14000000`, phandle `0x77`,
with `pwr-regmap=<0x39>`. The active reconstruction includes
`clk-mt6877-mm.c`, `COMMON_CLK_MT6877_DISPSYS` Kconfig/Makefile wiring and
stock defconfig selection. Its file is byte-identical to the BL8000 donor
(`88f6d3ba4cd4af46ce360b2d56c3a8bd618a32ac475d63310fcee1c657115c22`). The
matching DT node and decoded tables establish static compatibility, not probe
success or consumer readiness.

## VDE provider: indirect dispatch and inverse gate

The exact Image dispatcher `clk_mt6877_vde_probe` at `0xffffff80080bf1fc`
obtains the callback from OF match data, returns `-EINVAL` if none is present,
calls the callback with `pdev`, then logs and returns callback failures. Its
match entry at `of_match_clk_mt6877_vde` (`0xffffff80099e0500`) uses compatible
`mediatek,mt6877-vdecsys`; the CFI branch at `0xffffff800926f14c` targets
`clk_mt6877_vde2_probe` (`0xffffff80080bf29c`). That block probe reads the node
at `pdev+0x308`, allocates one clock slot and registers the table at
`0xffffff80099e0690`, then adds `of_clk_src_onecell_get` and returns its status.
Driver init is at `0xffffff8009c241b8`; its level-3 descriptor is
`0xffffff8009d382f8`.

The single Image gate is ID 0 `vde2_vdec_cken`, parent `vdec_ck`, shift 0,
register tuple `(sta,clr,set)=(0,4,0)`, zero flags, and power metadata
`(0xef0,0xef4,-1,BIT(12),BIT(12))`. It uses inverse setclr ops at
`0xffffff8009a56520`. The record matches the BL8000 donor and restored active
source. The stock DT contains the matching syscon node at `0x1602f000`,
phandle `0x82`, with `pwr-regmap=<0x39>`.

The active reconstruction now includes `clk-mt6877-vde.c`,
`COMMON_CLK_MT6877_VDE` Kconfig/Makefile wiring, and the stock defconfig
selection. The source is byte-identical to the BL8000 donor
(`3e82cfd378bcf3a7753b4be72f4dd7dd8e1c11724ec95d09b3883c9a42df1758`). Static
dispatch and DT compatibility do not prove provider binding or probe success.

## VEN provider: encoder clock dispatch

The exact Image dispatcher `clk_mt6877_ven_probe` at `0xffffff80080bf340`
fetches match data, returns `-EINVAL` if absent, invokes the callback with
`pdev`, and logs/propagates nonzero callback status. Its match-table entry at
`of_match_clk_mt6877_ven` (`0xffffff80099e06e0`) contains
`mediatek,mt6877-vencsys`; its CFI branch at `0xffffff800926f154` targets
`clk_mt6877_ven1_probe` (`0xffffff80080bf3e0`). That probe reads the OF node
from `pdev+0x308`, allocates 4 onecell slots, registers 4 descriptors at
`0xffffff80099e0870`, adds `of_clk_src_onecell_get`, logs provider errors and
returns the registration status. Driver init is at `0xffffff8009c241d8`, with
level-3 initcall descriptor at `0xffffff8009d38300`.

The four exact Image gates are IDs 0–3 `ven1_cke0_larb`/shift 0,
`ven1_cke1_venc`/4, `ven1_cke2_jpgenc`/8 and `ven1_cke5_gals`/28; all use
parent `venc_ck`, tuple `(sta,clr,set)=(0,8,4)`, inverse setclr ops
`0xffffff8009a56520`, zero flags and power tuple
`(0xef0,0xef4,-1,BIT(14),BIT(14))`. The table matches the BL8000 donor and
restored active file. The stock DT node is at `0x17000000`, phandle `0x98`,
with the same compatible and `pwr-regmap=<0x39>`.

The active reconstruction includes `clk-mt6877-ven.c`,
`COMMON_CLK_MT6877_VEN` Kconfig/Makefile wiring, and its stock defconfig
selection. The file is byte-identical to the BL8000 donor
(`ff01d942654997a309384e4ac8f128023b916eb3299d9733a2a6e44186084c69`). This
establishes static compatibility only, not successful runtime provider binding.

## SCP_ADSP provider: single audio-DSP gate

The exact Image function `clk_mt6877_scp_par_probe` at
`0xffffff80080bf158` takes `pdev`, reads the node at `pdev+0x308`, allocates
one clock slot, registers one descriptor at `0xffffff80099e04b0`, adds
`of_clk_src_onecell_get`, logs provider errors and returns the provider status.
Its compatible table at `of_match_clk_mt6877_scp_par`
(`0xffffff80099e0320`) matches `mediatek,mt6877-scp_adsp`; init is at
`0xffffff8009c24198`, with level-3 initcall descriptor
`0xffffff8009d382f0`.

The gate is ID 0 `scp_par_audiodsp`, parent `adsp_ck`, shift 0, register
tuple `(sta,clr,set)=(0x180,0x180,0x180)`, no-setclr ops
`0xffffff8009a566c0`, zero flags and null power metadata. This exact Image
record matches the BL8000 donor and restored active source. The stock DT has
the compatible syscon at `0x10720000`, phandle `0x7c`; its SCP clock-control
consumer uses that phandle for clock ID 0 named `clk_adsp_ck_cg`. The same
consumer separately uses the SCPSYS provider for `scp_sys_adsp`; these are
distinct clocks and provider IDs.

The active reconstruction includes `clk-mt6877-scp_par.c`,
`COMMON_CLK_MT6877_SCP_ADSP` Kconfig/Makefile wiring, and stock defconfig
selection. It is byte-identical to the BL8000 donor
(`78b67a168e2f08802de4c989127ff7599fdb7affce2aa5dc2103699041622dbb`). The DT
and Image establish static consumer/provider agreement, not successful probe
or clock enable at runtime.

## APU provider: six Image-dispatched gate tables

The exact Image dispatcher `clk_mt6877_apu_probe` is at
`0xffffff80080bdf7c`. It reads match data, returns `-EINVAL` when absent,
calls the selected callback with `pdev`, logs a nonzero callback status and
returns it. The table at `of_match_clk_mt6877_apu`
(`0xffffff80099dbd90`) binds six compatibles through CFI branch stubs to the
six block probes:

The focused Ghidra dossier for the dispatcher is
`ev_46e6dfb52d6649690bf49de075eae619810b097451f087b697490fa1affdd4c9`.
It observes `of_device_get_match_data(&pdev->dev)`, a NULL→`-EINVAL` branch,
the compiler-inserted indirect-call CFI check, `clk_probe(pdev)`, an error-only
`dev_err`, and return of that status. The active source uses the same callback
ABI `int (*)(struct platform_device *)` and branch order. The CFI slow-path
callee remains unnamed here; no semantic name is inferred from the decompiler.

Additional exact-Image dossiers from the same extended slice confirm the
shared block-probe body for three different gate-op families: AUDSYS
`clk_mt6877_audsys_probe` (`0xffffff80080be3f4`, evidence
`ev_99f02090acf3d74076ee69ee644f8ae8445ba4366c121f3d109e3534bfc2450a`),
MSDC0 (`0xffffff80080bf0b4`, `ev_7bea5ed8d8d62121dba2ef0d5f49acc3f1b57e1d0e2261e33d3a583e9b78fae3`),
SCP_PAR (`0xffffff80080bf158`, `ev_8b137b518b69a713b87cd66cf28b99add74dccde212fb55f9fa455e88db3c132`),
and VDE2 (`0xffffff80080bf29c`, `ev_eb6f87204cd892bd93b84d497f20643a1abbf97c50f7e50e85cfdecacee1f43f`).
Each takes one `platform_device *`, loads its node from `pdev+0x308`, logs
init-begin, allocates onecell data (23, 1, 1, 1 slots), registers its table
(arrays `0x99dd0f8`, `0x99e02d0`, `0x99e04b0`, `0x99e0690`), adds the
onecell provider, logs only a nonzero provider-add result, logs init-end and
returns that result. `mtk_clk_register_gates`'s return is ignored in all four.
The active source has the same ordering and return behavior. CAM's dispatch
dossier (`ev_5787668da951e1e410b199db7c6550a26cbb8382c71a956b0082a9ca860513db`)
also confirms the same match-data/CFI-call/error-propagation shape as APU.
These are bounded representative body comparisons, not a claim that every
peripheral probe and helper has been instruction-audited.

| Compatible | CFI entry | Probe target | Image gate array | Count |
|---|---:|---:|---:|---:|
| `mediatek,mt6877-apu0` | `0xffffff800926f0d8` | `0xffffff80080be01c` | `0xffffff80099dce98` | 3 |
| `mediatek,mt6877-apu1` | `0xffffff800926f0dc` | `0xffffff80080be0c0` | `0xffffff80099dcdc8` | 3 |
| `mediatek,mt6877-apu_vcore` | `0xffffff800926f0e0` | `0xffffff80080be164` | `0xffffff80099dccb8` | 4 |
| `mediatek,mt6877-apu_conn1` | `0xffffff800926f0e4` | `0xffffff80080be208` | `0xffffff80099dcb68` | 5 |
| `mediatek,mt6877-apu_conn2` | `0xffffff800926f0e8` | `0xffffff80080be2ac` | `0xffffff80099dc6d8` | 18 |
| `mediatek,mt6877-apu_mdla0` | `0xffffff800926f0ec` | `0xffffff80080be350` | `0xffffff80099dc308` | 15 |

Every block probe takes `pdev`, reads OF node `pdev+0x308`, allocates the
listed number of onecell slots, registers its static array, adds
`of_clk_src_onecell_get`, logs provider-registration failures and returns the
status. Driver init is `clk_mt6877_apu_init` at `0xffffff8009c24058`, with
level-3 initcall descriptor `0xffffff8009d382a0`.

All 48 Image gate records match the BL8000 donor table and restored active
source by ID, name, parent, shift, register tuple, ops, flags and power metadata.
All records use `mtk_clk_gate_ops_setclr` (`0xffffff8009a56380`), zero flags,
and power tuple `(0x178,0x178,-1,BIT(5),BIT(5))`. APU0 and APU1 use
`(sta,clr,set)=(0x100,0x108,0x104)`; APU-vcore, both connection blocks and
MDLA0 use `(0,8,4)`.

| Block / Image power object | ID-ordered gate names / parents / shifts |
|---|---|
| APU0 / `0xffffff8009d8dd94` | `apu0_apu/dsp1_ck/0`, `apu0_axi_m/dsp1_ck/1`, `apu0_jtag/dsp1_ck/2` |
| APU1 / `0xffffff8009d8dd80` | `apu1_apu/dsp2_ck/0`, `apu1_axi_m/dsp2_ck/1`, `apu1_jtag/dsp2_ck/2` |
| APU-vcore / `0xffffff8009d8dd6c` | `apuv_ahb/clk_null/0`, `apuv_axi/clk_null/1`, `apuv_adl/clk_null/2`, `apuv_qos/clk_null/3` |
| APU connection 1 / `0xffffff8009d8dd58` | `apu_conn1_axi/dsp_ck/0`, `apu_conn1_edma_0/dsp_ck/1`, `apu_conn1_edma_1/dsp_ck/2`, `apu_conn1_iommu_0/dsp7_ck/4`, `apu_conn1_iommu_1/dsp_ck/5` |
| APU connection 2 / `0xffffff8009d8dd44` | `apu_conn2_ahb/dsp_ck/1`, `apu_conn2_axi/dsp_ck/2`, `apu_conn2_isp/dsp_ck/3`, `apu_conn2_cam_adl/dsp_ck/4`, `apu_conn2_img_adl/dsp_ck/5`, `apu_conn2_emi_26m/dsp_ck/6`, `apu_conn2_vpu_udi/dsp_ck/7`, `apu_conn2_edma_0/dsp_ck/8`, `apu_conn2_edma_1/dsp_ck/9`, `apu_conn2_edmal_0/dsp_ck/10`, `apu_conn2_edmal_1/dsp_ck/11`, `apu_conn2_mnoc/dsp_ck/12`, `apu_conn2_tcm/dsp_ck/13`, `apu_conn2_md32/dsp_ck/14`, `apu_conn2_iommu_0/dsp7_ck/15`, `apu_conn2_iommu_1/dsp7_ck/16`, `apu_conn2_md32_32k/dsp_ck/17`, `apu_conn2_cpe/dsp_ck/18` |
| MDLA0 / `0xffffff8009d8dd30` | `apum0_mdla_cg0` through `apum0_mdla_cg12`, all `dsp4_ck`, shifts 0–12; `apum0_apb/dsp4_ck/19`, `apum0_axi_m/dsp4_ck/20` |

The stock DT contains all six matching nodes: APU-vcore phandle `0x18e`, APU0
`0x18f`, APU1 `0x190`, MDLA0 `0x191`, connection 2 `0x182`, and connection 1
`0x183`. Each node points `pwr-regmap` to phandle `0x39`. The active
reconstruction now includes `clk-mt6877-apu.c`,
`COMMON_CLK_MT6877_APU` Kconfig/Makefile wiring and the stock defconfig
selection. The file is byte-identical to the BL8000 donor
(`fd9b4f0bb67dbbec7006fe459e4631ae1ba22b0fa31eebcb281eb5ebbd9ead29`). Static
DT/table agreement proves neither provider probe success nor runtime clock
state.

## 2026-12-11 USB supplier provider-probe flow comparison

Compared the four provider dispatch/probe bodies in the exact factory Image
against active `drivers/clk/mediatek/clk-mt6877.c`:

| Factory function | Image offsets / ABI | Observed behavior and active-source comparison |
|---|---|---|
| `clk_mt6877_probe` | `0x641b34..0x641bd3`; `x0=platform_device *` | Reads match data from `pdev->dev`; NULL returns `-EINVAL`; otherwise indirect-calls it with `pdev`, logs a nonzero result with `pdev->name`, and returns it. Active C follows this flow. |
| `clk_mt6877_apmixed_probe` | `0x641bd4..0x641cb7`; `x0=platform_device *` | Finds `mediatek,mt6877-dramc`; absent node logs `get dram node failed` and returns zero; failed `dram_type` read logs and returns `-EINVAL`; value 8 selects the LPDDR5 table, otherwise the standard table; both registration calls pass count 13. Active C matches, including `PTR_ERR(NULL)==0` on the absent-node branch. |
| `clk_mt6877_ifrao_probe` | `0x641cb8..0x641d57`; `x0=platform_device *` | Gets node at `pdev+0x308`, allocates 63 onecell slots, registers 63 gate descriptors, adds the OF provider, logs provider-add failure, emits the end notice, and returns that provider-add status. Active C matches. |
| `clk_mt6877_top_probe` | `0x641d58..0x641e77`; `x0=platform_device *` | Gets resource 0, maps it and returns its error after the factory log on failure; allocates 206 slots; registers 118 factors, 63 muxes and 21 composites in that order; adds the provider, logs failure, emits the end notice and returns provider-add status. Active C matches. |

Factory raw instructions are retained in `clock-evidence/clock-code.s`;
KALLSYMS identities are in `clock-evidence/symbols.txt`. Read-only Ghidra
exports for the dispatch, IFRAO and TOP probes are saved in
`clock-evidence/mt6877-usb-provider-probes-pseudocode-20261211.c` (SHA-256
`42694a7b10eeaaf520c10d41cf590f71d276cbe4aec32f595023e2906a8d1c1c`). The
saved Ghidra database does not define `clk_mt6877_apmixed_probe` as a separate
function, so that comparison uses its bounded raw instruction range; the
database was not modified or reanalyzed. The active source SHA-256 at review
was `33baf331dbf65439e1900308aa87fa8742fd0db200846e8ac800555270235f98`.

Captured live DT includes all three clock-provider compatibles; the USB
consumer requests infracfg IDs 36/51 (SSUSB/xHCI gates). It also includes the
DRAMC compatible with `dram_type=8`, so the saved tree selects the LPDDR5 PLL
table. This ties static dispatch/table selection to that DT capture only; it
is not proven identical to the final LK FDT for attempt #103. Provider probe
control flow is now closed at bounded source level. Runtime provider success,
per-gate registration (the shared helper logs and continues after individual
gate-constructor errors), other PLL consumers, generic callee parity and
complete MT6877 clock source parity remain open. The seven PLL callbacks and
bounded wrapper/per-entry registration path were subsequently compared in
`mt6877-pll-ops-image-source-review-20261211.md`. No source change, build,
test, phone operation or flash occurred.

## Active-tree initcall/Kbuild ordering cross-check — 2026-12-11

Rechecked the current reconstruction's source and Kbuild order for the
factory root-clock-registration → default-platform-population barrier. The
13 per-block init functions in `drivers/clk/mediatek/clk-mt6877-*.c` use
`arch_initcall()` (level 3); the root `clk_mt6877_init()` in
`clk-mt6877.c` uses `arch_initcall_sync()` (level 3s). The corresponding
factory inventory places those 13 descriptors at level 3, then the root
descriptor at `0x01cb8368` (3s), then
`of_platform_default_populate_init` at `0x01cb8388` (3s).

The active Kbuild source order is consistent with that same-level ordering:
`drivers/Makefile` includes `clk/` at line 36 and `of/` at line 145;
`drivers/clk/Makefile` includes `mediatek/` at line 79; inside it,
`clk-mt6877.o` is listed before the block-driver objects, and the block objects
are listed in the factory descriptor order (APU, AUDSYS, CAM, IMG, I2C, IPE,
MDP, MFGCFG, DISPSYS, MSDC, SCP_ADSP, VDE, VEN). `drivers/of/Makefile` places
`platform.o` after `base.o` and `device.o`; the population function is
`arch_initcall_sync()` in `drivers/of/platform.c`. The active defconfig selects
`COMMON_CLK_MT6877=y` and `ARCH_MEDIATEK=y`; the active ARM64 Kconfig selects
`OF` and `OF_EARLY_FLATTREE`, satisfying the clock option's declared
`ARCH_MEDIATEK && ARM64 && OF` dependency at source/Kconfig level. The captured
factory config independently has `CONFIG_OF=y`.

This closes the source/Kbuild ordering path at static-source level and is
consistent with the exact factory descriptor order. It does not prove the
generated `vmlinux` initcall section order, that the current defconfig has
been freshly resolved after its latest edits, or that any
clock provider probe succeeded in #103. No source change, config generation,
build, test, phone operation or flash occurred.

## MT6877 PLL callback and operation closure — 2026-12-11

The earlier partial PLL-operation review is superseded for the seven callbacks
reachable from the factory `mtk_pll_ops` object. The exact callback table,
CFI-to-body addresses, argument ABIs and bounded prepare/unprepare/status/rate
operations were compared against active `clk-pll.c` and the active
`struct clk_ops` layout. The selected factory and active defconfig branch is
`CONFIG_MACH_MT6877=y`; no callback-layout or operation-order mismatch was
observed. Full details, Image ranges and hashes are in
`early-boot/mt6877-pll-ops-image-source-review-20261211.md`.

This closes only those callback bodies and dispatch slots. PLL registration
helpers/error paths, remaining shared clock helpers, runtime provider/gate
success and other peripheral-block parity remain open. No build, test,
config generation, phone operation or flash was performed.

That registration scope is now narrowed by the following section in
`mt6877-pll-ops-image-source-review-20261211.md`: the bounded factory
`clk_mt6877_pll_registration` wrapper and inlined
`mtk_clk_register_plls()`/`mtk_clk_register_pll()` per-entry path match the
active sources, including per-clock error cleanup/continue and unconditional
PLL-global stores after provider registration. The generic callees still need
their own cross-subsystem coverage; this does not establish runtime provider
success.

## 2026-12-11 shared provider helper follow-up and parity-ledger correction

The saved corrected Ghidra project was queried in `-readOnly -noanalysis`
mode. Bounded Image/source checks now cover `of_clk_add_provider()` including
its rollback path, `of_clk_src_onecell_get()`, `of_clk_set_defaults()` outer
control flow, `of_iomap()` including ARM64 `PTE_NG` selection, and
`syscon_regmap_lookup_by_phandle()` wrapper semantics. Reports and exact
exports are linked from the current boot-closure checklist. These closures do
not include the called OF parsers, clock-core operations, lower MMIO mapping,
syscon cache/provider setup or `clk_register()`.

Revalidated the existing hash-guarded peripheral-table report against current
active sources. `peripheral-clock-table-parity-20261202.json` still reports
12 providers, all 163 Image table entries, initcall/object order and wiring
matched with zero mismatches; every recorded peripheral C-source SHA-256
matches its current active file. Therefore peripheral table parity is closed.
The remaining gap is full per-block probe/helper control-flow parity and
runtime provider/gate success, not table-content parity. The boot-closure
checklist has been corrected accordingly. Exact #103 final-FDT/provider
attribution and generated-object order proof remain open. No source/config
change, build, test, config generation, phone operation or flash was performed.
