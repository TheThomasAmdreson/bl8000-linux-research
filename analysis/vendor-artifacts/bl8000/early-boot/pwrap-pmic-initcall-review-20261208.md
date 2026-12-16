# BL8000 PMIC Wrap initcall recovery — 2026-12-08

## Evidence

- Shipped BL8000 Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`,
  SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- The saved KALLSYMS decoder validates 168,096 symbols and the complete marker
  table against the Image. Its exact symbol `pwrap_soc_init` is at
  `0xffffff8009c5b778` (Image file offset `0x01bdb778`).
- The bounded Image disassembly is saved in
  `pwrap-pmic-initcall-disassembly-20261208.s`.
- KALLSYMS initcall descriptor at `0xffffff8009d381d0` is
  `__initcall_64_4648_pwrap_soc_init2`. In this tree, initcall level `2` maps
  to `postcore_initcall` in `include/linux/init.h`.
- The descriptor names `pmic_mt_init` at level `5`; current
  `drivers/misc/mediatek/pmic/common/upmu.c` uses `fs_initcall`, which is level
  `5`. Its bounded Image body registers `pmic_mt_driver`, logs the result, and
  returns the registration status.
- Stock runtime config has `CONFIG_MTK_PMIC_WRAP=y`,
  `CONFIG_MTK_PMIC_COMMON=y`, `CONFIG_MTK_PMIC_CHIP_MT6359P=y`,
  `CONFIG_RT_REGMAP=y`, and `CONFIG_MTK_PLATFORM="mt6853"` while
  `CONFIG_MACH_MT6877=y`.
- The captured live DT has `pwrap@10026000` with compatible
  `mediatek,mt6877-pwrap` and a nested `mediatek,mt6359-pmic` node.

## Recovered behavior

`pwrap_soc_init` passes the address of `pwrap_drv` and a null module owner to
`__platform_driver_register`. It returns `0` when registration succeeds and
`-ENODEV` when registration fails. The active reconstruction previously used
`module_platform_driver(pwrap_drv)`, which places built-in registration at the
later device-initcall level. The source now uses the Image-confirmed
`postcore_initcall(pwrap_soc_init)` and normalizes registration failure to
`-ENODEV`.

## Remaining gaps

- The active `drivers/soc/mediatek/mtk-pmic-wrap.c` now includes the
  Image-confirmed MT6359 slave descriptor and match. It still lacks the
  MT6877 master match data and its feature-specific probe/register behavior.
- `pmic_mt_init` timing agrees with the Image. Its driver implementation and
  PMIC children still need their own function/DT binding audit.
- The stock Image exports the RT Regmap API (`rt_regmap_device_register_ex`,
  register/block read/write, cache helpers and update-bits); the active tree
  lacks `mt-plat/rt-regmap.h`. Recover the header declarations and structures
  against the stock CFI type symbols and actual callsites before using them to
  claim a finished build.

## Follow-up: stock MT6877 match data and descriptor (2026-12-08)

- The exact `of_pwrap_match_tbl` address is `0xffffff8009a5edc8`. The
  `pwrap_probe` instructions pass this address to OF child matching. Its
  `of_device_id` records are `0xc8` bytes apart; the record at
  `0xffffff8009a5f598` contains the exact string
  `mediatek,mt6877-pwrap` and a data pointer to `pwrap_mt6877` at
  `0xffffff8009e0adc8`.
- The exact `of_slave_match_tbl` address is `0xffffff8009a5fb10`; its MT6359
  record at `0xffffff8009a5fd68` contains `mediatek,mt6359-pmic` and points to
  data at `0xffffff8009a60118`. This matches the compatible string of the
  nested live-DT child. The descriptor's first pointer references
  `mt6359_regs` at `0xffffff8009a6041c` (43 words, bounded by the next named
  table); its read/write callback slots at `+0x20/+0x28` point to the exact
  CFI entries `pwrap_read16` / `pwrap_write16`. KALLSYMS places the next
  descriptor, `pmic_mt6397`, exactly `0x30` bytes later; its first word points
  to `mt6397_regs` and its type word is `4`. The MT6359 type word is `3`, and
  its descriptor's 48-byte layout exactly matches the active
  `struct pwrap_slv_type` field layout. Factory slave descriptors observed in
  this table use type values 0=MT6323, 1=MT6357, 2=MT6358, 3=MT6359, 4=MT6397.
  The active enum had 1/2/3 assignments for MT6351/MT6380/MT6397. It has since
  been corrected to factory values 0..4, retaining local-only MT6351/MT6380
  values at 5/6; the active slave table now carries the exact MT6359 record.
- `pwrap_mt6877` spans `0x48` bytes, ending at the next KALLSYMS object
  `pwrap_mt6885`. Its first two pointer fields reference exact Image data
  objects `mt6877_regs` (`0xffffff8009e0e01c`) and `mt6877_regs1`
  (`0xffffff8009e0e4b8`). Its callback slot at `+0x38` contains the CFI entry
  `0xffffff8009262618`, which KALLSYMS names
  `pwrap_common_init_reg_clock.cfi_jt`; the slot at `+0x40` is null.
- The named register objects have bounded Image extents from adjacent KALLSYMS
  symbols: `mt6877_regs` is `0x49c` bytes (295 little-endian words), and
  `mt6877_regs1` is `0x4a0` bytes (296 words). The first array's initial 35
  words are zero; its nonzero words begin at index 35. The second array is zero
  through index 294 and has `0x14` at index 295. This does **not** establish
  that either array uses the active tree's `enum pwrap_regs` ordering; no index
  mapping is claimed. The raw MT6877, MT6359 and MT6397 words, extracted
  without interpretation, are saved in
  `pwrap-mt6877-register-tables-20261208.csv`, SHA-256
  `1d4069eac669dcff52b6dcea40baabc64dd45da19d65bd832b41faea9ea7ce83`.
- The raw 32-bit words in the descriptor are preserved here as observations;
  field names beyond the references/callback above are deliberately not
  assigned until their use is proven from the probe/init instruction paths:

  | Offset | Word |
  | --- | ---: |
  | `+0x10` | `0x0000000a` |
  | `+0x14` | `0x0000777f` |
  | `+0x18` | `0x00000000` |
  | `+0x1c` | `0x00001000` |
  | `+0x20` | `0x00002000` |
  | `+0x24` | `0xffffffff` |
  | `+0x28` | `0x00000000` |
  | `+0x2c` | `0x00000000` |
  | `+0x30` | `0x00000a00` |
  | `+0x34` | `0x00008000` |

- Full bounded `pwrap_probe` disassembly is saved as
  `pwrap-probe-disassembly-20261208.s`, SHA-256
  `28742ef8ad94854f61856e851938ab4f77c904be3f84c472e481a6d3ed0029a1`.
  It spans Image VA `0xffffff80086d7ed0..0xffffff80086d9924`. At the beginning
  of probe setup, machine code reads a master field at `+0x30` and tests bits
  9 and 1; later paths read master words at `+0x30` and `+0x34`. The implementation
  source's current `struct pmic_wrapper_type` cannot describe this image layout:
  it has one register-table pointer and is only `0x30` bytes on arm64.
- The exact `pwrap_common_init_reg_clock` body occupies
  `0xffffff80086dfc94..0xffffff80086dfef0`, saved in
  `pwrap-common-init-reg-clock-disassembly-20261208.s`, SHA-256
  `9301533a546c311d27009bbf5ecfea5012ce5868bfa066e1a2cf91994d00ab4b`.
  For descriptor `type == 10` (the value at `pwrap_mt6877+0x10`), it takes the
  no-op success path and returns zero; register writes in this helper are
  limited to types 3..7, 12 and 15. This distinguishes the MT6877 main probe
  sequence from the common clock callback and avoids assigning that callback
  undocumented clock setup behavior.
- Active source now has the exact MT6359 type value, 48-byte descriptor,
  compatible match, and all 43 raw DEW table words. This closes the factory
  MT6359 slave-match data for the live DT; it does not close its PMIC child
  drivers. No MT6877 master match or descriptor was added yet. The complete
  MT6877 master descriptor semantics, register-index mapping, and
  probe/init/error paths remain open. The two register arrays and
  `pwrap_common_init_reg_clock`
  callback alone do not prove that the current generic driver can safely run
  against the phone's DT and register block.

## Follow-up: WACS2 alias selection (2026-12-08)

The exact `pwrap_read16` / `pwrap_write16` bodies are saved in
`pwrap-read-write16-disassembly-20261208.s` (SHA-256
`896b084b6cf889979d1e096b53b358647cd99d76bad005ce1a1dbc502d218fd8`). Both
functions load the master descriptor feature word at `+0x30` and branch on
bit 9. With that bit clear they index the normal WACS2 entries. With it set
they select the following alternate table indices:

| Register purpose | Normal index | Alternate index | MT6877 alternate offset |
| --- | ---: | ---: | ---: |
| WACS2_RDATA/status | 35 | 237 | `0x8a8` |
| WACS2_CMD | 34 | 238 | `0x880` |
| WACS2_VLDCLR | 36 | 247 | `0x8a4` |

The instructions and raw array agree on these offsets. The MT6877 descriptor
has feature word `0xa00`, so the bit-9 path is active. This does not establish
the index mapping for the rest of the 295-word table. The active generic source
still has no MT6877 master descriptor or bit-9 alias handling, so its current
read/write routines are not target-ready. Reconstruct the full set of probe
and init aliases, master layout, resource and clock setup, and error unwinds
before claiming driver closure.

## Probe feature-path observations

Cross-checking the bounded `pwrap_probe` instructions against the recovered
descriptor and first register array adds these exact branch facts:

- Flag bit 9 is tested before alternate WACS register accesses. Probe reads
  table index 33 when clear and index 227 when set. The raw MT6877 table has
  zero at both indices. The probe's exact semantic purpose for this read is
  unresolved; it is not assigned to INIT_DONE2 here.
- Flag bit 2 gates writes through table indices 62 and 63 (byte offsets 248
  and 252 in the table). Flag bit 3 gates a four-register sequence through
  indices 135..138, writing `0x6543c210`, `0xfedba987`, `0x87654210`, and
  `0xfed3cba9` respectively. These are source-observed values and table
  positions; register names are not assigned here.
- Flag bit 1 gates the optional bridge MMIO/reset path. Flag bit 11 gates
  acquisition of `ulposc` and `ulposc_osc` clocks, stored in the wrapper at
  offsets `+64/+72`. Flag bit 12 instead gates `wrap_sys` and `wrap_tmr`, at
  `+80/+88`. MT6877 flags are `0xa00`: bits 9 and 11 are set, bits 1, 2, 3,
  and 12 are clear. Thus the MT6877 probe skips those bridge and optional
  timing paths but must handle alternate WACS and the two ULPOSC clocks.
- `spi` and `wrap` clocks are acquired on the base path and stored at wrapper
  offsets `+48/+56`. With feature bit 9 set, probe also resolves the exact
  resource name `spi_mst`, maps that second `IORESOURCE_MEM` resource with
  `devm_ioremap_resource`, and stores the mapped base at wrapper offset `+16`.
  The name pointer resolves to `spi_mst` in the exact Image. The later use of
  this mapping is not identified in `pwrap_probe`; do not conflate it with the
  independent WACS2 table aliases selected by the same feature bit.

This narrows the target-specific path but does not recover the complete
master table/index model, every `pwrap_init` operation, or the probe's cleanup
and deferred-probe behavior. The active source still must not bind MT6877 until
those are reconstructed.

### Correction: probe table index 227

The earlier working note identified index 227 as an INIT_DONE2 alias and gave
it value `0x3e4`. That was an off-by-one and semantic overclaim. The bounded
instruction is `ldrsw ..., [table, #908]`, which is index 227; the preserved
raw table records index 227 as zero and index 228 as `0x3e4`. This report now
records only the raw index/value evidence. The separately confirmed WACS2
aliases remain 237/238/247 with values `0x8a8/0x880/0x8a4`.

## Current active-source state

Active source now contains the recovered MT6359 slave table/descriptor and
factory PMIC type values. It also has a feature-gated WACS2 alias selector for
the three exact read/write aliases above and conditionally maps `spi_mst`; no
active master descriptor sets that flag yet. The MT6877 compatible/master
record, 0x48-byte descriptor and both register tables remain absent. Active
source now conditionally looks up and enables `ulposc`/`ulposc_osc` for bit 11,
with reverse-order disable/unprepare on later probe failures. The remaining
factory PWRAP register/init sequence and the later use of the `spi_mst` map are
not reconstructed.
Consequently the live-DT parent remains unmatched. This is a PWRAP source and
device-functionality gap, not a proven first-log blocker. No build or device
operation has been run.

## Continuation 2026-12-10 — `pwrap_disable` and the `spi_mst` map

A bounded disassembly of factory `pwrap_disable` at `0xffffff80086d7e1c` resolves
one concrete later use of the second `spi_mst` resource. When descriptor feature
bit 9 is set, the routine loads wrapper `+0x20` (master descriptor), checks
master `+0x30`, loads wrapper `+0x10` (the separately mapped `spi_mst` base),
then reads a signed offset from `mt6877_regs1` at byte offset `0x49c`, table
index 295. The exact raw table entry is `0x14`, so it writes zero to
`spi_mst_base + 0x14`. When bit 9 is clear, the routine instead uses the
primary wrapper base at `+8`, the primary master register table at descriptor
`+0`, index 1, and writes zero there. This is the first confirmed use of
`mt6877_regs1` as the second-resource offset table. The semantic register name
and hardware meaning are not recovered; do not guess them.

The `pwrap_probe` disassembly independently confirms that with bit 9 set it
maps the exact `spi_mst` memory resource and stores its base at wrapper `+0x10`
(`0xffffff80086d8034..0xffffff80086d805c`). `pwrap_disable` has a data
reference from `0xffffff80092a8ff8`; the saved Ghidra database does not resolve
a code xref to that pointer slot, so the owner, caller path, and runtime
reachability remain unknown. A nearby raw pointer table contains
`pwrap_sw_monitor_clr` (`0xffffff80086d7b74`), `pwrap_node_to_regmap`
(`0xffffff80086d7ccc`), two unnamed entries (`0xffffff80086d7d08` and
`0xffffff80086d7da8`), `pwrap_disable` (`0xffffff80086d7e1c`),
`pwrap_probe` (`0xffffff80086d7ed0`), `pwrap_remove` (`0xffffff80086d9924`),
and `pwrap_interrupt` (`0xffffff80086d992c`). Its owner/use is unverified.

Bounded raw instruction artifacts:

- `pwrap-disable-spi-mst-alias-disassembly-20261210.s` — SHA-256
  `8fbfb7a725cad6031cc297d71cdf5689a88435bb90d2e151de61c9bf21529b9`.
- `pwrap-spi-mst-resource-map-disassembly-20261210.s` — SHA-256
  `f2a1e7353df916beea85b69711c4419d40b04d4732524517acdff7a1c4e52672`.

The active `mtk-pmic-wrap.c` maps `spi_mst` under bit 9 but does not yet
reconstruct this `pwrap_disable` zero-write path. Do not enable the MT6877
match based on this partial recovery. The complete descriptor/table model,
probe/init/error paths, and callback reachability remain open. No source,
build, test, or device operation was performed.

### Follow-up: registration object versus `pwrap_disable` reference

The exact `pwrap_drv` object at `0xffffff8009e0a948` is passed by
`pwrap_soc_init` (`0xffffff8009c5b778`) to `__platform_driver_register` with a
null owner argument. Its raw words include probe/remove CFI entries at `+0/+8`,
zero at `+0x10`, the string `mt-pmic-pwrap` via `+0x28`, and
`of_pwrap_match_tbl` at `+0x50`; words `+0x58..+0xd8` are zero. The bounded
Ghidra pseudocode is `pwrap-soc-init-ghidra-pseudocode-20261210.c`.

This registration object does not contain a `pwrap_disable` pointer in its
observed raw extent. The `pwrap_disable` function's data reference from
`0xffffff80092a8ff8` belongs to the separate ascending PWRAP function-address
sequence beginning at `0xffffff80092a8fc0`. Saved Ghidra xrefs do not identify
an owner/consumer for that sequence; queried incoming references to the slots
are absent in that database. Therefore do not label `pwrap_disable` as the
platform driver's PM callback yet. Its external/indirect call path and runtime
reachability remain open. Full details and xref artifact hash:
`pwrap-driver-registration-and-disable-xref-review-20261210.md`.

### Correction — function-address sequence is KALLSYMS, not a callback table

The preceding callback-table hypothesis is withdrawn. The qword at
`0xffffff80092a8ff8` is entry 19839 of the validated `kallsyms_addresses`
array, decoding to `pwrap_disable`; it is not evidence of a runtime callback.
The saved Ghidra incoming xref to the function is exactly this KALLSYMS data
entry, and the bounded direct-call census finds no `BL` caller. The full body
has since been recovered, and active `mtk-pmic-wrap.c` now includes the
conditional debug, barrier, feature-selected zero write, and delay behavior.
The call trigger and full MT6877 descriptor/table/probe/init/error parity
remain open. See
`pwrap-disable-absolute-pointer-census-20261210.txt`,
`pwrap-wrapper-layout-partial-20261210.md`, and the appended sections in
`pwrap-driver-registration-and-disable-xref-review-20261210.md`.

## Correction — active master descriptor declaration now has factory offsets

The earlier note that `struct pmic_wrapper_type` could not describe the Image
is superseded by the 2026-12-10 correction in
`pwrap-driver-registration-and-disable-xref-review-20261210.md`. The active
structure now places `features` at `+0x30`, `init_reg_clock` at `+0x38`, and
`init_soc_specific` at `+0x40`, with a total `0x48`-byte AArch64 layout. This
matches the directly observed MT6877 feature word, callback CFI slot, null
callback slot, and KALLSYMS object extent. Feature bit 0 selects the bridge
resource/init path; the local MT8135 descriptor sets it. Descriptor words at
`+0x24/+0x28/+0x2c/+0x34` remain unclassified (MT6877 `+0x34` is `0x8000` and
is read in probe). The MT6877 match remains intentionally absent pending
complete table, descriptor-word, and probe/init/error recovery. Current active
PWRAP source SHA-256:
`4857308aad02a906b0f842b5432c7464b9fc969929648dc73416757df9bec7e5`. No
build/test/device/flash operation was run.
