# BL8000 PWRAP driver registration and `pwrap_disable` references — 2026-12-10

## Authority and method

- Factory Image: `../vendor-4.19.Image`, SHA-256
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Saved Ghidra project: `../ghidra-project/bl8000-vendor-4.19-corrected.gpr`.
  Queried with Ghidra 12.2 `-readOnly -noanalysis`; no full reanalysis or
  project write was requested.
- Address xrefs: `pwrap-callback-table-xrefs-20261210.txt`, SHA-256
  `77bd0681ef7c39c8159242fc898c2b88cbe4dbfaf5ab42ed2fa158f507d03c8f`.
- Bounded `pwrap_disable` instructions and the exact `spi_mst` map are in the
  adjacent `pwrap-disable-spi-mst-alias-disassembly-20261210.s` and
  `pwrap-spi-mst-resource-map-disassembly-20261210.s` artifacts.

## Registration object

The exact KALLSYMS object `pwrap_drv` begins at `0xffffff8009e0a948`. The
`pwrap_soc_init` body at `0xffffff8009c5b778` passes this address with a null
second argument to `__platform_driver_register`; the Ghidra pseudocode and
bounded instructions are saved in `pwrap-soc-init-ghidra-pseudocode-20261210.c`.
The object words directly observed in the Image include:

| Offset | Value | Evidence-level interpretation |
| --- | --- | --- |
| `+0x00` | `0xffffff800926f798` | KALLSYMS: `pwrap_probe...cfi_jt` |
| `+0x08` | `0xffffff800926f674` | KALLSYMS: `pwrap_remove...cfi_jt` |
| `+0x10` | `0` | null word |
| `+0x28` | `0xffffff8009919e7b` | bytes at target spell `mt-pmic-pwrap` |
| `+0x50` | `0xffffff8009a5edc8` | exact `of_pwrap_match_tbl` |

The object is followed by KALLSYMS symbol `pwrap_wait_for_state.__func___rs`
at `0xffffff8009e0aa28`. The raw words from `+0x58` through `+0xd8` are zero.
No observed word in this object points to `pwrap_disable` or to the earlier
pointer sequence at `0xffffff80092a8fc0`.

## Platform sleep and PM callback slots

The active 4.19 `struct platform_driver` layout in
`include/linux/platform_device.h` places `probe`, `remove`, `shutdown`,
`suspend`, and `resume` in the first five pointer slots, followed by the
embedded `struct device_driver` at offset `+0x28`. The factory object has
`probe.cfi_jt` at `+0`, `remove.cfi_jt` at `+8`, and zero at `+0x10`, `+0x18`,
and `+0x20`. Thus its direct shutdown/suspend/resume callbacks are null.

Within the embedded device_driver, the `pm` pointer follows four initial
pointers, the two 32-bit `suppress_bind_attrs`/`probe_type` fields, then nine
function/data pointer slots through `groups`; on AArch64 this places `pm` at
embedded offset `+0x70`, or pwrap_drv object offset `+0x98`. The factory raw
word there is zero, within the observed all-zero span `+0x58..+0xd8`. Thus
`pwrap_drv` has no `dev_pm_ops` registration either. This closes the hypothesis
that `pwrap_disable` is wired as this platform driver's system suspend/resume
or `dev_pm_ops` callback. It does not exclude an unrelated caller or computed
indirect control flow elsewhere in the Image.

The layout/offset derivation is from the active target-version headers and the
exact factory `pwrap_drv` object bytes; the Image remains authoritative for
the observed null slots. No source change/build/test/device/flash operation
occurred.

Raw-byte recheck: with Image base `0xffffff8008080000`, `pwrap_drv` VA
`0xffffff8009e0a948` maps to file offset `0x1d8a948`. The exact Image SHA was
reverified as `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Little-endian qwords are: `+0x00=0xffffff800926f798`,
`+0x08=0xffffff800926f674`, `+0x10..+0x20=0`,
`+0x28=0xffffff8009919e7b`, `+0x30..+0x48=0`,
`+0x50=0xffffff8009a5edc8`, and every qword `+0x58..+0xd8=0`.
Consequently the decisive PM word at `+0x98` is directly observed zero, not
inferred from the xref database.

## Additional code-address materialization census

To look beyond direct `BL` and absolute pointers, scanned every aligned
32-bit word from Image offset `0` to `_etext` (offset `0x1200000`) for AArch64
`ADR` and `ADRP` encodings. No `ADRP` resolves to the target function's page
`0xffffff80086d7000`, and no `ADR` resolves to `pwrap_disable` itself. This
finds no ordinary `ADRP` + low-page-offset pattern for constructing the
implementation address. Combined with zero direct `BL` candidates, only the
KALLSYMS absolute pointer in the whole-Image byte scan, the missing
`pwrap_disable.cfi_jt` symbol, and null driver PM slots, there is no observed
normal call or callback registration path in the Image. This is stronger
negative evidence, but remains short of a full decoded CFG proof: encoded
relative tables or unusual computed control flow are not excluded. Raw
coverage and decoder formulas are in
`pwrap-disable-relative-address-census-20261210.txt`.

## Available source-tree call-site cross-check

A whole-source lexical scan of C/header/assembly files found `pwrap_disable`
only at its definition in Xiaomi Ruby and the BL8000 donor tree; those two
driver files are byte-identical (SHA-256
`82e2fa7e571ec38d29ce9870df1876b4a6705e69183c0670652ced0929f6d134`). The
reconstruction contains only the recovered declaration and definition in
`drivers/soc/mediatek/mtk-pmic-wrap.c`; it has no source call site either.
The donor helper's behavior is structurally consistent with the factory
Image's bit-9 register choice and 10-microsecond delay, but the donor is not
authority for factory reachability. This source search corroborates the
interpretation of an unreferenced helper; it cannot detect indirect calls
without the name or generated runtime references. Combined factory evidence
supports “likely unreferenced/dead helper” as the current best explanation,
not proven global unreachability. Do not register it as a new callback.

## `pwrap_disable` pointer evidence and limits

The raw Image qword at `0xffffff80092a8ff8` is the address
`0xffffff80086d7e1c` (`pwrap_disable`). It lies in an ascending sequence of
PWRAP function addresses at `0xffffff80092a8fc0..0xffffff80092a9078`, including
`pwrap_thread_kthread`, `pwrap_reenable_pmic_logging`, `pwrap_monitor_info`,
`pwrap_sw_monitor_clr`, `pwrap_node_to_regmap`, `pmic_wrap_eint_status`,
`pmic_wrap_eint_clr`, `pwrap_disable`, `pwrap_probe`, `pwrap_remove`,
`pwrap_interrupt`, read/write and state helper functions. KALLSYMS places
`__start_rodata`/`_etext` at `0xffffff8009280000` and `__end_rodata` at
`0xffffff8009c19000`, so this sequence lies in read-only Image data (file
offset `0x1228fc0`). Do not treat it as a PM-ops or callback table yet: its
owning object and consumer are not identified. It may be metadata or a static
function-address table; current evidence does not distinguish these.

In the saved Ghidra reference database, the `pwrap_disable` function has a data
reference from `0xffffff80092a8ff8`; the queried table slots themselves have no
incoming xrefs recorded. The object `pwrap_drv` is positively connected to the
registration initcall and its observed words include the probe and remove CFI
entries, but it does not contain a `pwrap_disable` pointer in its raw observed
extent. The current evidence therefore does not establish that
`pwrap_disable` is the platform driver's PM callback, identify another caller,
or prove runtime reachability. This narrows the next task to identifying the
owner/use of the `0x92a8fc0` function-address sequence and the actual callback
registration path. No semantic register name is assigned to the `spi_mst+0x14`
write documented in the prior PWRAP review.

No build, tests, or device/flash actions were performed during the pointer-table
investigation; the later `pwrap_remove` reconstruction is recorded below.

## `pwrap_remove` source recovery

The factory `pwrap_drv` raw word at `+0x08` is the CFI entry
`0xffffff800926f674`, named `pwrap_remove...cfi_jt`; the same registration
object is passed to `__platform_driver_register`. The saved Ghidra xref export
also shows that entry referenced from `pwrap_drv+0x08`.

KALLSYMS bounds the implementation `pwrap_remove` at
`0xffffff80086d9924`, immediately before `pwrap_interrupt` at
`0xffffff80086d992c`. A bounded decode of the first 12 bytes confirms its
complete body is two instructions: `mov w0, wzr; ret` at `0x86d9924` and
`0x86d9928`. The saved artifact is
`pwrap-remove-stock-disassembly-20261210.s` (SHA-256
`d1e0a5f627d30828a30ef7e8f52af633b487c0e9ecb99ba6a5f71591064337eb`). This is an observed no-op that returns success; it
releases no resources and does not change the prior `pwrap_disable` reachability
conclusion.

The active `mtk-pmic-wrap.c` previously omitted `.remove`. It now reconstructs
`static int pwrap_remove(struct platform_device *pdev) { (void)pdev; return 0; }`
and assigns `.remove = pwrap_remove`, matching the observed callback behavior
and ABI. No build/test/device/flash operation was run.

## Correction — the apparent `pwrap_disable` pointer sequence is KALLSYMS

The earlier interpretation of `0xffffff80092a8fc0..0xffffff80092a9078` as a
possible PWRAP callback/function table was incorrect. Re-decoding the exact
Image's KALLSYMS tables identifies the qword at `0xffffff80092a8ff8` as entry
19839 of `kallsyms_addresses`, not a runtime callback slot:

- Image SHA-256 remains
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- The validated address array begins at file offset `0x1202400`, contains
  168096 qwords, and ends at `0x134a900`. The decoded names begin at `0x134aa00`;
  the extractor independently verified the marker offsets.
- File offset `0x1228ff8` is aligned within that array at index 19839. The
  decoded name at the same index is `pwrap_disable`, and its qword is
  `0xffffff80086d7e1c`.
- A bytewise search of the full Image finds this exact absolute function
  pointer only once, at `0x1228ff8`. A bounded aligned-word AArch64 `BL`
  census over file offsets `0..0x1202400` finds zero direct-call candidates.

Therefore the saved Ghidra data reference at `0xffffff80092a8ff8` is explained
by KALLSYMS metadata and does not identify a callback owner or caller. The
earlier claim that this sequence might be a runtime callback table is withdrawn.
The platform-driver object still positively contains only the observed
probe/remove CFI entries in those callback slots; it does not point to
`pwrap_disable`. Static call reachability of `pwrap_disable` is not established:
the direct-call census does not cover computed branches, and the absolute
pointer search does not cover encoded/relative references. Do not describe the
KALLSYMS slot as proof of callback registration.

Evidence: `pwrap-kallsyms-address-table-validation-20261210.txt`,
`pwrap-disable-cfi-symbol-review-20261210.txt`, and
`pwrap-disable-direct-call-census-20261210.txt`. The first artifact records the
Image identity, full table-layout validation, decoded symbol range, and nearest
symbols. No source/build/test/device/flash operation was performed for this
correction. The `pwrap_disable` routine's register-write behavior remains a
factory observation; active-source reconstruction and the broader MT6877
probe/init/error parity audit remain open.

## `pwrap_disable` body and global context — further recovery

Extended the disassembly through the complete KALLSYMS-bounded function body
(`0xffffff80086d7e1c..0xffffff80086d7ed0`) and decompiled the saved Ghidra
function. The prior 0x7eb0 truncation omitted the conditional debug block. The
observed flow is:

1. If byte `0xffffff8009f6e33a` has bit 2 set, call the dynamic debug helper at
   `0xffffff800867405c` with the `wrp` device and the
   exact string `"pmic wrap disable\n"`. Otherwise skip logging.
2. Execute `dsb st`.
3. If `wrp->master` feature bit 9 is clear, store zero to
   `wrp->base + master->regs[1]`. If set, store zero to
   `wrp->spi_mst_base + master->regs1[295]` (raw signed table entry `0x14`).
4. Call `__delay` at `0xffffff8009224ee8` with
   `(loops_per_jiffy * 0x00a3d75c) >> 32`.

Address/name checks identify the global pointer as `wrp` at
`0xffffff800a184ee8`, `loops_per_jiffy` at `0xffffff8009daf4b0`, and the call
target as `__delay`. The factory `__udelay` body at `0xffffff8009225048`
multiplies by `250 * 0x10c7`; the constant in `pwrap_disable` is exactly
`2500 * 0x10c7`. Thus its direct `__delay` argument is arithmetically
equivalent to the factory `__udelay(10)` conversion. This recovers the delay
duration from the Image rather than importing a donor-source guess.

`pwrap_probe` stores its allocated wrapper pointer to global `wrp` at
`0xffffff80086d7f5c`; the global xref export records this write and the
`pwrap_disable` read. This establishes shared singleton state, but not a call
edge into `pwrap_disable`. The full-image direct-call census still finds no
direct `BL` candidate, and the only absolute qword pointer remains the
KALLSYMS entry. Exact function signature/call trigger remains unresolved; Ghidra
currently infers `void(void)`, but the function body does not consume input
register `x0`, so that alone does not prove the declaration.

Evidence artifacts:

- `pwrap-disable-complete-disassembly-20261210.s` (full function through the
  alternate debug path and common register-write/delay path).
- `pwrap-disable-stock-pseudocode-20261210.c` (saved Ghidra decompilation;
  signature is an inference).
- `pwrap-disable-global-xrefs-20261210.txt` (read-only xrefs to `wrp`, the
  debug flag byte, and `loops_per_jiffy`).
- `pwrap-delay-helpers-stock-disassembly-20261210.s` (factory helper arithmetic).
- `pwrap-disable-global-nearest-symbols-20261210.txt` and
  `pwrap-probe-call-targets-20261210.txt` (global and helper identity checks).
- `pwrap-wrapper-layout-partial-20261210.md` (confirmed `wrp` offsets, probe
  stores, and the active declaration's remaining layout gap).
- `pwrap-disable-function-xrefs-20261210.txt` (the saved Ghidra database has
  exactly one incoming reference to the function, the KALLSYMS data slot).

The active `mtk-pmic-wrap.c` now includes the recovered global `wrp`, the
`pwrap_disable()` body, the confirmed `regs1` descriptor slot, matching known
wrapper member order, and probe assignment to the singleton. No callback
registration was added because the factory call trigger remains unproved. The
MT6877 match remains absent; its complete descriptor/table and probe/init/error
parity still need reconstruction. Active source SHA-256 after this change:
`4d6ea13717e4c82121dba02db381c0fd3e5777acb1e1910870c226fdda52cebc`. No
build/test/device/flash action was run.

## Correction — complete factory wrapper pointer layout

The probe disassembly accounts for all `0x78` bytes of its wrapper allocation.
It stores/uses these trailing members after the confirmed descriptor pointers:

| Offset | Factory-observed member | Evidence |
| --- | --- | --- |
| `+0x30` | `clk_spi` | `devm_clk_get(dev, "spi")` |
| `+0x38` | `clk_wrap` | `devm_clk_get(dev, "wrap")` |
| `+0x40` | `clk_ulposc` | feature-bit-11 path, `devm_clk_get(dev, "ulposc")` |
| `+0x48` | `clk_ulposc_osc` | same path, `devm_clk_get(dev, "ulposc_osc")` |
| `+0x50` | `clk_wrap_sys` | feature-bit-12 path, `devm_clk_get(dev, "wrap_sys")` |
| `+0x58` | `clk_wrap_tmr` | same path, `devm_clk_get(dev, "wrap_tmr")` |
| `+0x60` | `rstc` | reset ID `"pwrap"` |
| `+0x68` | `rstc_bridge` | bridge-feature path, reset ID `"pwrap-bridge"` |
| `+0x70` | `bridge_base` | bridge-feature path, resource name `"pwrap-bridge"`, then ioremap |

The names were checked directly in the exact Image string pool. The calls to
`0xffffff80086ae0dc` are `devm_clk_get` (also identified independently in the
MTU3 API review); the results are stored at the offsets above. The probe's
`devm_kzalloc` size is `0x78`, exactly 15 64-bit pointer slots. The active
`struct pmic_wrapper` now includes `clk_wrap_sys` and `clk_wrap_tmr` in the
recovered sequence; its expected size is therefore `0x78` on AArch64. Current
source SHA-256 after adding the two recovered clock fields and their layout
comment: `58f5206f14fe591145ce2129dcb131d284acca91081e4b721eb6f6abc4e58f9e`.

This settles member offsets/size, not full probe parity: the current source
still needs comparison against factory acquisition, clock-enable, cleanup,
and error paths for the feature-bit-12 clocks. No build, test, or device/flash
operation was run. See `pwrap-wrapper-layout-partial-20261210.md` for the
offset evidence and limits.

## Correction — factory master descriptor offsets

The probe reads its master feature word at descriptor `+0x30` (for example,
`ldr w9, [master, #48]` at `0xffffff80086d8024` and
`0xffffff80086d8218`). The MT6877 object has `0xa00` at `+0x30`; the same
feature word gates the bit-9 alternate WACS2 table, bit-11 ULPOSC clock pair,
bit-12 `wrap_sys`/`wrap_tmr` clock pair, and bit-0 bridge resource path.
The descriptor's `+0x38` slot contains the `pwrap_common_init_reg_clock.cfi_jt`
entry and probe calls through the corresponding callback slot; `+0x40` is
null in the MT6877 object. Its full extent is `0x48` bytes.

The previous active `struct pmic_wrapper_type` placed `features` at `+0x38`
and callbacks at `+0x28/+0x30`, so its declared layout did not match those
factory-observed fields. Reordered the active definition: `features` is now at
`+0x30`, callback pointers at `+0x38/+0x40`, and words `+0x24/+0x28/+0x2c/`
`+0x34` remain explicitly unclassified. Replaced the source-only `has_bridge`
bitfield with `PWRAP_MASTER_HAS_BRIDGE` at feature bit 0; the existing MT8135
entry sets that bit. The structure now has the factory object's expected
`0x48` size on AArch64. Current active source SHA-256:
`4857308aad02a906b0f842b5432c7464b9fc969929648dc73416757df9bec7e5`.

This corrects the descriptor layout but does not recover the semantics of the
other descriptor words. In particular, factory code reads `master +0x34`
(`0xffffff80086d85f0`) and the MT6877 value is `0x8000`; its bounded probe use
is described below, but the semantic field name and other consumers are
unresolved. The active source's corresponding `image_word_0x34` is a
preservation slot only and is not consumed. MT6877 must remain unmatched until
the descriptor words, both register arrays, and full probe/init/error behavior
are mapped. No build/test/device/flash operation was run.

## Raw master words `+0x24`, `+0x28`, `+0x2c`, and `+0x34`

Kept these descriptor words explicitly unnamed in C until their role is
stronger than a value-only guess. The probe does provide limited use evidence:
word `+0x24` is loaded at `0xffffff80086d8944` and written through master table
slot 54 at `0xffffff80086d8958..0xffffff80086d8960`; for MT6877 that table entry is zero
and the word is `0xffffffff`. Word `+0x28` is conditionally loaded at
`0xffffff80086d8974` only when feature bit 8 is set, then written through a
master table slot selected by feature bit 9. MT6877 has bit 8 clear and the
word is zero. No master read of `+0x2c` was found in the bounded probe. Word
`+0x34` is loaded at `0xffffff80086d85f0`, AND-tested against the value just
read through master table index 35, and controls a subsequent branch; MT6877
stores `0x8000` there. These uses are now documented without imposing names
such as watchdog or interrupt masks unsupported by the observed use. In the
active declaration the storage-only members are named `image_word_0x24`,
`image_word_0x28`, `image_word_0x2c`, and `image_word_0x34`.

After those name-only C identifier changes, active PWRAP source SHA-256 is
`1a768e308cc187ecabe3cc8c43c81190357d972d3268be2f56b2a20a53550bc7`.

## MT6877 feature mask applicability

The exact factory `pwrap_mt6877` word is `0x00000a00`, so the target has bits 9
and 11 set; bits 0, 8, and 12 are clear. The active reconstruction already
contains the source paths for bit 9 (separate `spi_mst` map, alternate WACS2
indexes, and recovered `pwrap_disable` write) and bit 11 (both `ulposc` clock
gets, enables, and failure cleanup). It does not yet have the MT6877 descriptor
or compatible match, so neither branch is currently selected by an actual
target table entry. The bit-12 `wrap_sys`/`wrap_tmr` acquisition and clock
unwind gap identified above applies to other factory descriptor variants; it
is not selected by the BL8000 MT6877 value `0xa00`. Do not add a generic bit-12
path ahead of the target-specific descriptor/table and probe audit solely to
close a non-target branch.

This narrows the immediate target work: recover MT6877 descriptor fields and
the active master-table indexes actually reached with bits 9/11, then match the
factory probe/init branches when the PMIC is already initialized by LK and
when it is not. Current source SHA-256 remains
`1a768e308cc187ecabe3cc8c43c81190357d972d3268be2f56b2a20a53550bc7`; no
build/test/device/flash operation was run.

## Probe's bootloader-initialized versus reset path — 2026-12-10

The exact branch around `0xffffff80086d850c..0x86d8634` is now traced for the
BL8000 feature mask. After enabling the wrapper's dynamic clock controls,
factory code tests master feature bit 9. On this target it is set, so the code
loads a signed word from master table index 227 (`[table, #908]`). The raw
factory table value at index 227 is `0`, so the MMIO read is from primary
wrapper `base + 0`. After `dsb ld`, zero branches at `0x86d85b8` to
`0x86d862c`, which asserts the primary and optional bridge reset controls,
then enters the wrapper reset/initialization sequence beginning at
`0x86d8644`. A nonzero value instead reads master-table index 35 (raw
`0x8a8`, the already-confirmed WACS2_RDATA alias), then AND-tests that result
against descriptor word `+0x34` (`0x8000` for MT6877) at `0x86d85f0..0x86d85f8`;
this decides the subsequent branch into the already-initialized handling.

More precisely, if the `WACS2_RDATA & 0x8000` result is zero, branch at
`0x86d85f8` reaches `0x86d8918`, assigns `-ENODEV` (`-19`), and joins probe's
error/clock-cleanup path. If nonzero, the bit-9 path reaches `0x86d893c` and
continues with the subsequent wrapper configuration writes without entering
the reset sequence. Therefore the successful LK-preserved path requires both
`base + table[227] != 0` and `(WACS2_RDATA & 0x8000) != 0`; this is an
instruction-derived condition, while the hardware meaning of both signals
remains unclassified.

This gives a direct control-flow split, but not a proven semantic name for
table index 227 or for the descriptor mask. Do not call it `INIT_DONE2`:
that prior assignment was explicitly corrected as an off-by-one/semantic
overclaim in the earlier section above. The exact raw evidence is: table[227]
is zero, table[228] is `0x3e4`, and the target read instruction uses index 227.
At this point the table[227] index-to-register identity was unresolved;
Xiaomi/Linux donor definitions were comparison material only. The exact
zero-inclusive cross-check appended below subsequently resolved the mapping.
The active source SHA is unchanged at
`1a768e308cc187ecabe3cc8c43c81190357d972d3268be2f56b2a20a53550bc7`. No
source edit, build, test, or device/flash operation was made.

## Resolution from exact register-array cross-check — 2026-12-10

The unknown register identities in the preceding historical notes are now
resolved by a full zero-inclusive comparison against the Xiaomi Ruby donor's
symbolic MT6877 arrays. All 295 words of `mt6877_regs` and all 296 words of
`mt6877_regs1` match exactly; see
`pwrap-mt6877-table-cross-check-20261210.md` for hashes and the full named
nonzero map. The donor enum gives table index 227 as
`PMIF_SPI_PMIF_INIT_DONE` at offset `0`, index 237 as
`PMIF_SPI_PMIF_SWINF_2_STA` at `0x8a8`, and index 35 as the aliased
`PWRAP_WACS2_RDATA` at `0x8a8`. Thus the factory probe reads PMIF's INIT_DONE
register at base+0. This is distinct from generic `PWRAP_INIT_DONE2`; the
earlier warning against that particular semantic overclaim remains valid,
while the register name is no longer unknown.

The donor MT6877 descriptor has capability bits `BIT(9)|BIT(11)` at `+0x30`
and `PWRAP_STATE_INIT_DONE0_V3 == BIT(15)` at `+0x34`, matching factory raw
words `0xa00` and `0x8000` and their exact probe uses. This identifies the
successful-preservation condition as PMIF INIT_DONE nonzero followed by
`WACS2_RDATA & PWRAP_STATE_INIT_DONE0_V3` nonzero. The donor is a symbolic
cross-check only; continue validating all other code paths against the factory
Image.

In response to this combined evidence, the active reconstruction's master
structure now uses the recovered `wdt_src`, `wdt_src1`, `has_bridge`,
`features`, and `init_done` members at those offsets and includes the missing
`int1_en_all` slot at `+0x1c`. Current active PWRAP source SHA-256 is
`65b1ef02fe28c5d9c6aa5309cd987c55937e4388f89025d9e3468f781ffbcdeb`; this
layout correction is not a full MT6877 implementation.
