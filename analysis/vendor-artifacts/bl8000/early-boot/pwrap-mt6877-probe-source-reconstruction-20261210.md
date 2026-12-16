# BL8000 MT6877 PWRAP probe source reconstruction — 2026-12-10

## Evidence

Factory input is the exact BL8000 Image, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. The
bounded probe listing is
`pwrap-probe-disassembly-20261208.s`; table/CFG analysis is
`pwrap-mt6877-table-cross-check-20261210.md`. The exact table CSV is
`pwrap-mt6877-register-tables-20261208.csv`, SHA-256
`1d4069eac669dcff52b6dcea40baabc64dd45da19d65bd832b41faea9ea7ce83`.

## Source changes

Active file: `sources/linux-4.19.191-stock-reconstruction/drivers/soc/mediatek/mtk-pmic-wrap.c`.

- Factory descriptor feature bit 2 gates the pre-init DCM pair, matching Image
  `0xffffff80086d84b0..0xffffff80086d8508`; MT6877 features `0xa00`, so it skips.
- Init gate now dispatches by descriptor feature bit 9 (factory `ARB_V3`):
  legacy path reads `PWRAP_INIT_DONE2`; MT6877 reads table index 227,
  `PMIF_SPI_PMIF_INIT_DONE` at `0xffffff80086d8598`. If zero, source still calls
  existing `pwrap_init()`; its complete behavioral parity is NOT established.
- Post-init check reads WACS2 RDATA (MT6877 alias index 237, offset `0x8a8`) and
  tests descriptor `init_done=0x8000`, matching target
  `0xffffff80086d85cc..0xffffff80086d85f8`. Other descriptors leave that field
  zero, so code falls back to legacy `PWRAP_STATE_INIT_DONE0` (`BIT(21)`).
- MT6877 post-check path preserves factory writes: `wdt_src=0xffffffff` through
  legacy `PWRAP_WDT_SRC_EN` index 54 (table offset 0/base+0); PMIF timer index 228
  (`0x3e4`) receives 3; PMIF IRQ event enable index 231 (`0x450`) is read and
  written back OR `int_en_all=0`. Factory source anchors are
  `0xffffff80086d89f4` and `0xffffff80086d8a40`. The unresolved base+0 write is
  intentionally retained as observed; do not infer its hardware effect.
- Non-ARB_V3 descriptor path retains legacy watchdog-unit/source, timer and IRQ
  setup.

## Still open

1. The selected factory cold-init C path has now been compared against
   `pwrap_init()`: MT6877 descriptor type 10/features `0xa00` skips type-15 DCM;
   target MT6359 capability flags skip SPI-slave reset, SIDLY, dual-I/O and
   security setup; common sequence is WRAP_EN, HIPRIO_ARB_EN, WACS2_EN,
   `init_reg_clock`, WACS0/1/2 enables, STAUPD period/group, optional
   `init_soc_specific`, then INIT_DONE0/1/2. Table-index order and values match
   active source for this selected path. `writel()` in the active ARM64 tree
   expands to `__iowmb()` (`wmb()`, `dsb st`) before the store, matching factory
   pre-store barriers at the architectural source level. This closes the
   selected branch's C operation/order comparison only; compiler/object parity,
   exact reset-control implementation, null/non-null optional callback values,
   and runtime effects of indices 0–34 (all zero in target regs table) remain
   open. Do not remove or reinterpret base+0 stores.
2. Compare the reconstructed source probe's full setup/error cleanup and
   function registration path to factory instructions, including `clk_wrap_sys`
   and `clk_wrap_tmr` target feature handling and init callback semantics.
3. Review the MT6877 IRQ/helpers integration and type/layout changes as source
   candidates, including the verified source-level AEE warning path. They remain
   uncompiled and do not establish object parity.

No build, test, phone operation, or flashing was performed. The overall boot
audit remains incomplete.

## Cold-branch comparison continuation

Factory cold entry `0xffffff80086d862c` resets the wrapper at `+0x60` and optional bridge reset at `+0x68`; target has no bridge. The target-conditioned path skips the type-15 DCM block, MT6397 slave block and optional slave SPI reset (MT6359 caps are zero), then reaches common init at `0xffffff80086d8bc0`. That common sequence writes WRAP_EN, HIPRIO_ARB_EN, WACS2_EN, invokes descriptor callback `pwrap_common_init_reg_clock` (`+0x38`, returns success for type 10 without MMIO), enables WACS0/1/2, configures STAUPD period/group, and writes INIT_DONE0/1/2. Evidence and table ordinals are in the raw listing referenced above.

Active `pwrap_init()` already follows the common high-level sequence and now has the factory MT6877 INIT_DONE order branch. This does not establish exact parity: source `writel()` ordering/compiler barriers, the cold reset-to-init full path, error behavior, helper inlining, and all base+0 effects remain to be compared. Cold-path writes through table indices 0–34 alias the primary PWRAP base; preserve them as observed.

## Selected cold-init path follow-up — 2026-12-10

Compared the MT6877-selected factory cold path with active `pwrap_init()`.
Factory master type 10/features `0xa00` skips type-15-only DCM. The paired
MT6359 slave has zero capability flags, so SPI reset and serial input-delay,
dual-I/O and security blocks are skipped. The common path writes table index 1
(`WRAP_EN`) = 1, index 15 (`HIPRIO_ARB_EN`) = `arb_en_all`, index 32
(`WACS2_EN`) = 1; invokes `init_reg_clock`; writes indices 23/28/33
(`WACS0/1/2_EN`) = 1; indices 8/9 (`STAUPD_PRD/GRPEN`) = 5/0xff; conditionally
calls `init_soc_specific`; then writes indices 23/28/33 as INIT_DONE0/1/2 = 1
in that order. Active source emits the same selected operations/order.

The target entries 0–34 are zero, so these observed stores alias primary PWRAP
base+0. Keep them. Active ARM64 `writel()` calls `__iowmb()`/`wmb()` before the
store (`arch/arm64/include/asm/io.h:126,155–158`); factory assembly likewise
shows `dsb st` before stores. This supports barrier semantics but does not
prove generated object parity. Exact reset framework behavior, callback pointer
presence, the hardware effect of base+0, and all emitted instructions remain
unresolved. No build/test/device action.

Probe error-path note: the block at `0xffffff80086d8b80` calls
`0xffffff800822cdd8`, identified as `__stack_chk_fail` in
`start-kernel-call-target-symbols-20261201.txt`; following linear-disassembly
stores at `0x86d8b84..0x86d8bbc` are after the non-returning stack-canary failure
call and must not be interpreted as normal PWRAP cleanup. Normal checked error
edges for clocks, IRQ request, regmap creation and child population converge on
the probe error return/unwind path. Active source uses corresponding
`err_out1..err_out4` clock unwinds; target-specific enabled clock order and
reverse cleanup were compared earlier in this report. Exact instruction-level
branch parity and stack-protector build settings remain unverified.

## Probe success tail and resource-error unwind comparison — 2026-12-10

Factory instructions `0xffffff80086d8ac0..0xffffff80086d8b78` were checked
against active source. Both call `platform_get_irq(pdev, 0)`, request the IRQ
with the `pwrap_interrupt` handler, null thread handler, flags `4`
(`IRQF_TRIGGER_HIGH`), name `mt-pmic-pwrap`, and wrapper as `dev_id`; then call
`devm_regmap_init(dev, NULL, wrapper, slave->regmap)` and
`of_platform_populate(np, NULL, NULL, dev)`. Active `devm_request_irq()` is the
normal wrapper over `devm_request_threaded_irq()` with a null thread handler;
its remaining arguments match the factory call. The successful tail returns
zero. The active source's corresponding failures branch to `err_out4`, which
disables enabled ULPOSC clocks in reverse order, then wrap and SPI clocks.
Factory resource-error paths return the observed error and unwind enabled
clocks; the target bit-11 path was separately matched at the C control-flow
level above.

This closes the target-selected success-tail API/argument comparison and the
high-level error-unwind comparison for clocks, not object parity. The exact
compiler expansion of `devm_request_irq`, diagnostic/source-line strings,
dynamic-debug branch details, and all early acquisition-failure machine paths
remain unverified. Factory raw bytes are in
`pwrap-probe-disassembly-20261208.s`.

Current active source SHA-256: `81c21ff04cd9667cc9a23754be3822cb6a2040ebe23e413033480f230a2a9763`.

## Function and data ABI notes

- Factory implementation body: `pwrap_probe` at `0xffffff80086d7ed0`; callable
  CFI thunk is `0xffffff800926f798`. AArch64 argument `x0` is `struct
  platform_device *pdev`; the probe stores the allocated `struct pmic_wrapper *`
  in global `wrp` and as platform drvdata. The recovered wrapper fields used by
  this path are documented in `pwrap-wrapper-layout-partial-20261210.md`.
- Active source helpers use `(struct pmic_wrapper *wrapper, unsigned int reg)`
  for `pwrap_readl`, and `(wrapper, u32 value, unsigned int reg)` for
  `pwrap_writel`. For MT6877, register arguments here are table ordinals, not
  byte offsets; `master->regs[ordinal]` supplies the offset.
- Factory descriptor is at `0xffffff8009e0adc8`; type 10, features `0xa00`,
  `init_done=0x8000`, callback at `+0x38` to
  `pwrap_common_init_reg_clock` (`0xffffff8009262618` CFI thunk). Callback
  argument is the wrapper pointer in `x0`; for master type 10 it returns 0
  without register writes.

## Target clock-layout and error-unwind check

The active `struct pmic_wrapper` declaration orders its pointer members to match
the factory offsets through `+0x70` (`clk_ulposc` `+0x40`,
`clk_ulposc_osc` `+0x48`, `rstc` `+0x60`, bridge reset/base `+0x68/+0x70`).
The factory bit-11 branch prepares then enables the two ULPOSC handles in that
order; on failure its cleanup unwinds enabled clocks in reverse order. Active
source uses `clk_prepare_enable()` and the matching `err_out` labels. For the
BL8000 descriptor (`features=0xa00`), bit 11 is set and bit 12 is clear, so both
ULPOSC clocks are acquired/enabled while `wrap_sys`/`wrap_tmr` setup is not
entered. This closes the target-specific clock field/order comparison at the C
control-flow level; compiler-generated instruction parity is still unverified.
The separate bit-12 branch remains unsupported by the active generic probe but
is not selected by this exact target descriptor.

## IRQ helper source review continuation

Compared the active IRQ helpers with saved exact Image exports. The monitor
record loop reads the first record word at stride `0x14` and its WDATA word at
`+4`, for `0x280` bytes / 32 entries; this matches factory
`pwrap_monitor_info` (the intervening three record words are not read by this
helper). `pwrap_sw_monitor_clr` preserves target writes to indices 248 and 257.
The active re-enable helper's `BIT(6) || BIT(9)` condition is equivalent to
target `(features & 0x240) != 0` for the recovered descriptor word. MPU logging
selects the PMIF set for bit 9 and its handler acknowledgement covers the three
valid-bit sources.

Corrected wake-helper log label: factory `pwrap_wake_up` at
`0xffffff80086d6da0` logs `"[PWRAP] %s"` with argument `"wake_up_pwrap"`; the C
reconstruction had passed `__func__` and therefore logged the wrong name. MPU
branch indentation was normalized to expose the complete ack/warning scope.
Source SHA-256 after this correction: `c4538f5361f940bcdf1d25d8a229f79284f19d3fcd5b67dfa7ad269ca6c0a162`.

The active helper is now named `wake_up_pwrap`, matching target KALLSYMS at
`0xffffff80086d6da0` (and the donor cross-reference); its target log argument
remains the exact literal. Current source SHA-256: `1621e596a19c09feed951145800d8d550a3fe89332b4080ba9d63925eb48b684`.

## SWINF2 payload-address correction

Factory `pwrap_read16` at `0xffffff80086dc6e0` distinguishes SWINF2 status from
returned data. Its state predicates read table index 237 (`SWINF_2_STA`,
`0x8a8`); after the valid-state check, the MT6877 bit-9 route reads payload
from index 239 (`SWINF_2_RDATA_31_0`, `0x894`) and clears with index 247
(`SWINF_2_VLD_CLR`, `0x8a4`). Writes issue through index 238 (`SWINF_2_ACC`,
`0x880`). Raw instructions and full table mappings are in
`pwrap-read-write16-disassembly-20261208.s` and
`pwrap-mt6877-register-tables-20261208.csv`.

The active generic alias had incorrectly routed `PWRAP_WACS2_RDATA` to status
index 237 for both state and payload reads. Added `pwrap_read_wacs_data()` so
state polling remains at index 237 while the factory-validated 16-bit payload
read uses index 239 under ARB_V3; legacy wrappers still use their WACS2 RDATA
slot. Renamed alias constants to their actual SWINF2 register roles. WACS2
command and valid-clear aliases remain indices 238 and 247 respectively. The
unvalidated 32-bit source path remains unchanged. This is a source-level
correction, not tested or compiled.

Scope correction: the saved factory KALLSYMS confirms `pwrap_read16` but has
no `pwrap_read32` symbol; MT6877's matched MT6359 child uses the 16-bit
callback. The evidence-backed source correction is therefore limited to
`pwrap_read16`. The retained `pwrap_read32` path was left unchanged and its
behavior with MT6877 is unverified. Current source SHA-256: `625d1a40955c37842941f6929ab4f5e5ff6b0b496c73f66d705990e862094e94`.

## Existing stock-kernel runtime corroboration

The retained `diagnostics/pstore-after-stockkernel-peripheral-noextcon-test.txt`
(SHA-256 `95b70b4e289c46f5592ac2337ff250586d1db62c65f4fdef19f3fe7f88110269`)
is from a stock 4.19.191+ kernel control boot. It records MT6359 PMIC thermal
calibration reads beginning at 0.729434 s, PMIC regulator init calls at
0.734751–0.734945 s, and MT6359 RTC registration/time read at
0.791762–0.791921 s. Those consumers require successful PWRAP-backed PMIC
access, so the factory normal probe/PMIC path was operational in that run.
This is useful exact-device runtime corroboration, but it does not expose
INIT_DONE before/after values, isolate the `wdt_src` base+0 write, or establish
its hardware semantics; keep that anomaly open. The capture uses the recorded
peripheral/no-extcon test setup and is not proof of every boot configuration.

## Primary versus secondary MMIO resource distinction

Factory probe descriptor bit 9 maps the second named `spi_mst` resource and
stores it at wrapper `+0x10`; the primary `pwrap` resource is wrapper `+0x08`.
The table-backed SWINF2 status/payload/command accesses in the 16-bit PMIC
transfer path use the primary mapping at `0x10026000 + table[index]`. The
separate `pwrap_disable` body (`0xffffff80086d7e1c`) uses
`spi_mst_base + mt6877_regs1[295]` (`0x14`), i.e. physical `0x10028014`, to
disable SPIWRAP. The exact table and DT resource evidence are in
`pwrap-mt6877-table-cross-check-20261210.md` and
`pwrap-spi-mst-resource-map-disassembly-20261210.s`. The full-image direct-call
census and null platform-driver PM slots show no established Linux caller for
`pwrap_disable`; do not assume normal probe invokes this disable operation.

## MT6877 IRQ3 branch source-parity pass — 2026-12-11

Rechecked active `pwrap_interrupt()` (`mtk-pmic-wrap.c`) against the raw factory listing, especially factory `0xffffff80086d9d80..0xffffff80086da430` and the table-scaled accesses. For the captured MT6877 descriptor (`features=0xa00`, `int_en_all=0`), the source-level behavior now matches the recovered target route:

1. Read IRQ3 flags at table index 232 / MMIO `0x458`; zero skips to `IRQ_HANDLED`.
2. For nonzero flags, priority is CRC `BIT(2)`, then MPU `0x30`, then monitor match `BIT(27)`, then WDT timeout `BIT(28)`. The first matching class is handled; all nonzero IRQ3 flags are ultimately written to table index 233 / MMIO `0x45c`.
3. CRC path invokes logging/SWINF/monitor helpers, restores event mask at index 231, issues slave CRC SWRST writes `1` then `0` using DEW index 22 (`0x0412`), writes zero to CRC_EN using DEW index 4 (`0x0414`), writes zero to PMIF CRC control index 229 (`0x39c`), reads and masks STAUPD control index 230 (`0x04c`) with `0x1fe`, then reaches common IRQ3 clear.
4. MPU path calls the PMIF diagnostic helper, reads indices 277/283/289 and acknowledges each only when valid bit 31 is set, then emits the rate-limited AEE warning before common clear.
5. Monitor match calls `wake_up_pwrap`; WDT timeout only emits its debug log before common clear.

The active handler's ordering, table symbols, values, callback arguments, ack conditions, helper calls, and common clear agree with these target observations. The active 4.19 `arch/arm64/include/asm/io.h` maps `readl()` through `__iormb()` -> `rmb()` and `writel()` through `__iowmb()` -> `wmb()`; `arch/arm64/include/asm/barrier.h` defines these as `dsb ld` / `dsb st`. This confirms the accessors provide the same barrier classes seen around the factory MMIO operations. This is a bounded handler control-flow/source review, not compiler-object parity or proof of the unexplained `wdt_src` alias write. The non-ARB_V3 fallback remains generic and is not the captured BL8000 descriptor path. No code change, build, test, or device/flash operation was made for this pass.
