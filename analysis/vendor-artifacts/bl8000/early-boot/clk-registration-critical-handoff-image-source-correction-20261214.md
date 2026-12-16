# BL8000 CCF registration and late unused-clock cleanup

2026-12-14 · Boot checklist row 42 · Static comparison and source correction

The factory Image takes two critical-clock references on the normal success path.
It also has a separate flag for clocks already enabled at registration. These
are different mechanisms. The USB DMA parent `axi_sel` selects the two critical
steps. Its flags do not select the additional handoff step.

## Evidence and scope

- `../vendor-4.19.Image`, SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Each file offset in this report maps to VA by adding `0xffffff8008080000`.
- `clk-registration-critical-handoff-image-evidence-20261214.txt` records same-Image KALLSYMS ranges, the relevant descriptor and initcall data, the two public enabled-state functions, and selected raw words and disassembly from registration. It also records hashes and byte comparisons for the retained listings. The JSON export for unprepare reports a program image base of zero. Its actual instruction addresses match the mapped VAs and all 253 instructions match file bytes using the mapping above.
- `clk-register-image-export-20261211.txt` has the prior Ghidra listing and pseudocode for `clk_register` at `0xffffff80086b3c48`. The branch analysis uses the instructions. The active source's `__clk_core_init` corresponds to code inside this symbol.
- `ssusb-ccf-clock-xrefs-ghidra-readonly-20261214.log` records three direct calls to `clk_core_enable` from registration, the disable call from unused cleanup, and references to the disable walk. The xref inventory covers selected addresses. No runtime execution follows from a recorded edge.
- The active tree is `sources/linux-4.19.191-stock-reconstruction`. Before this correction, `drivers/clk/clk.c` had SHA-256 `a0ad9404dd6fcd1a3639f0f29bc3cd2f1b703ac1c3b65916b59961524f7d0c75` and `include/linux/clk-provider.h` had SHA-256 `af95145588799c3a703428ffbd21379f4a179ddf112addc27a5a175974b58b93`. The identifiers `CLK_ENABLE_HAND_OFF`, `need_handoff_enable` and `need_handoff_prepare` follow the naming in `sources/xiaomi-kernel-ruby`. The BL8000 loads, stores, bit tests and calls below establish the behavior independently.

## Which USB supplier reaches the critical path

The stock merged FDT selects `dma_ck` as `<0x45 0x2d>`, as detailed in
`factory-usb-fdt-resource-closure-20261211.md`. The rows in
`../clock-evidence/selected-tables.txt` link IFRAO ID 45 `ifrao_apdma` to
the 1:1 factor ID 78 `axi_ck` and TOP ID 122 `axi_sel`. The first
`top_muxes` record at `0xffffff8009a59eb0` contains ID 122, flags
`0x800` at `+0x18`, ops `0xffffff8009a56c90` at `+0x30`, and seven parents
at `+0x38`. The `.init` slot of this particular ops table at
`0xffffff8009a56d30` is zero. This clock therefore skips both optional
callback calls while retaining both critical-clock checks.

In `../clock-evidence/clock-code.s`, `mtk_clk_register_muxes` at
`0xffffff80086c0d00` reads the descriptor flags at file offset `0x640ddc`,
ORs in `0x4`, and stores `0x804` at `sp+0x28` for this entry. The compiler
uses `sp+8` as the start of the init record. The call at `0x640e0c` passes
a NULL device and the new clock hardware to `clk_register`. At
`0x633d08/0x633d18` the framework copies `init+0x20` to `core+0x70`.
See `drivers/clk/mediatek/clk-mt6877.c` (factor, enabled mux table and
IFRAO entries) and `drivers/clk/mediatek/clk-mux.c::mtk_clk_register_mux`.

The descriptor parent count remains a signed byte. At `0x640df0/0x640df4`
the constructor extends it and writes **32 bits** to `init+0x18`.
At `0x633d1c/0x633d24/0x633d2c`, registration loads all 32 bits, copies
them to `core+0x40` and uses the zero-extended count for allocation sizing.
The active `struct clk_init_data.num_parents` used an 8-bit field. The
correction uses `unsigned int` for that field, preserving the flags offset.
The visible value seven fits either type. Width follows the accesses.

## Two critical-clock passes

Within `clk_register`, the allocation result is kept in `x19` from
`0x633c94`. `x21` holds each orphan in the later traversal.

| File offsets | Observed branch and corresponding operation in `__clk_core_init` |
|---|---|
| `0x6341b8–0x6341e8` | Load `core->ops`, test slot `+0xa0`, call `.init(core->hw)` if present. Then compute accuracy, phase, duty cycle and rate. |
| `0x6342e0–0x634378` | Store rate and requested rate. Evaluate enabled state and write `boot_enabled` at `+0x7b`. Test bit 3 in byte `+0x71`, i.e. flag bit 11. If clear, jump to `0x63441c`. |
| `0x634380/0x6343e4` | Call `clk_core_prepare(x19)` then `clk_core_enable(x19)` within the enable lock. The lock surrounds only the enable operation. |
| `0x63441c/0x634834–0x634888` | Evaluate hold state. For an eligible core, `clk_core_prepare_enable` returns the status used to update `need_sync`. |
| `0x634424–0x63459c` | Walk the orphan list. Empty-list branches at `0x634428/0x634430` and loop termination at `0x634484` all lead to `0x6345a0`. Reparenting and recalculation operate on the orphan. |
| `0x6345a0–0x6345e0` | Reload **the new core's** ops through `x19`. Invoke the same optional `.init` again at `0x6345d8`. Recheck bit 11 and skip to `0x634684` if clear. |
| `0x6345e8/0x63464c` | Repeat prepare and locked enable on `x19`. Both runs can occur even if there were no orphans. |

The prepare calls target `0xffffff80086b6bdc`. Each result is overwritten
by lock setup before any use. The enable calls target `0xffffff80086b72b0`.
Each flows into owner/depth checks and unlock with no branch or saved status
based on the enable result. The old source had one pass, propagated both
errors and called unprepare after an enable failure. The corrected critical
passes ignore both return values. This reproduces the observed attempt to
enable even if preparation failed. The enable helper itself still guards
unprepared clocks. When both passes succeed, the second normally increments
software counts without a second hardware enable. See
`mtu3-ccf-enable-gate-dispatch-image-source-review-20261214.md` for the
separate CCF provider dispatch analysis.

## Bit 15 and the two state bytes

At `0x634684/0x634688`, bit 7 of the same high byte selects the additional
handoff path. If clear, execution reaches success at `0x63468c`.
If set, `0x6347b0–0x634830` evaluates the enabled state again, falling back
to `enable_count` at `0x63488c` if the callback is absent. A false result
also goes to success. For an enabled clock the following sequence applies.

1. `0x634894–0x63489c` stores halfword `0x0101` at `core+0x88` before the prepare attempt. Two separate consumers below identify the two bytes. In the active `struct clk_core`, they replace an opaque eight-byte slot. On ARM64 the next naturally aligned `unsigned long` remains at `+0x90`.
2. `0x6348a0–0x6348a8` saves the prepare result in `w21`. A nonzero status goes to `0x634698`, skipping the reference initialization at `0x634694`. The error reaches cleanup via `0x6346ac`.
3. Successful prepare reaches the locked enable at `0x63490c`. Its status is discarded. Both lock-release paths join `0x63468c` and initialize the reference count at `core+0xdc`.

This explains why the third call has distinct error handling. The prior
source omitted this branch entirely. These generic operations do not
establish that a particular BL8000 provider selected bit 15.

## Enabled-state helper and runtime PM

Both inlined queries inspect the byte `core+0x79` before taking or
releasing a runtime-PM reference. The check is also present in two public
wrappers. The old `clk_core_is_enabled` used the device pointer as its guard.
The corrected source uses `core->rpm_enabled`, set on registration only if a
device is present with runtime PM enabled.

| Query | Runtime-PM gate before callback | Gate before put, including inactive branch |
|---|---|---|
| First registration query | `0x6342ec` | `0x634344`, `0x63495c` |
| Bit-15 query | `0x6347bc` | `0x634814`, `0x634980` |
| `clk_hw_is_enabled` at `0xffffff80086aff38` | `0x62ff54` | `0x62ffb4`, `0x62ffec` |
| `__clk_is_enabled` at `0xffffff80086b0014` | `0x630034` | `0x630094`, `0x6300d0` |

Both wrappers read the first pointer as the core. `__clk_is_enabled` also
returns false for a NULL input. A missing `.is_enabled` slot at ops `+0x30`
uses `enable_count` at `+0x7c`. With PM enabled, the active check follows
the increment at `dev+0x208` and tests status at `+0x21c` and disable depth
at `+0x210`. The release calls `__pm_runtime_idle(dev, 5)`, matching
`pm_runtime_put` in `include/linux/pm_runtime.h`. With the mux's NULL device
this distinction has no effect. It matters for a device whose runtime PM
was disabled at clock registration.

## Late cleanup and sync-state guards

The 7s initcall slot `0xffffff8009d39ec8` points to `0xffffff80092720f8`,
whose branch reaches `clk_disable_unused` at `0xffffff80086b11d8`.
The listing `../clock-evidence/vendor-clk-disable-unused.dis` checks
`clk_ignore_unused` first. The ordinary path holds the prepare lock and
visits roots then orphans for disable (`0x631268/0x631298`), then roots
and orphans for unprepare (`0x6312c4/0x6312f0`).

Both subtree functions walk children first. At `0x637610–0x63763c` and
`0x637bc0–0x637bec`, they check `core->dev`, the driver's sync callback
(`dev+0xa8`, then `+0x40`) and the bus callback (`dev+0xa0`, then `+0x48`).
When either callback exists and flag bit 14 is clear, the code goes straight
to the corresponding return path (`0x637ab0` or `0x637f14`). This matches
`dev_has_sync_state` in `include/linux/device.h` and `CLK_DONT_HOLD_STATE`
in `include/linux/clk-provider.h`. The old source lacked both checks.

- `clk_disable_unused_subtree` at `0xffffff80086b75c0` reads byte `+0x88` at `0x637640`. If set, it clears the byte at `0x637650` and calls `clk_core_disable` at `0x6376b4` under the enable lock. Only then does it evaluate `CLK_OPS_PARENT_ENABLE`. The retained prefix is `../clock-evidence/vendor-clk-disable-unused-subtree.dis`. The return path is in `clk-disable-unused-tail-ghidra-20261214.json`. Its listing omits 14 words after warning traps. The evidence file includes the corresponding Image bytes.
- `clk_unprepare_unused_subtree` at `0xffffff80086b7b78` reads `+0x89` at `0x637bf0`. If set, it clears this byte at `0x637bfc`, calls `clk_core_unprepare` at `0x637c00` and only then tests `prepare_count` and `CLK_IGNORE_UNUSED`. See `clk-unprepare-unused-subtree-ghidra-20261214.json` for the body, pseudocode and direct entry references.

These paths identify which byte releases each reference. The source now
performs that cleanup at the observed point in the late traversal. The
recorded DATA references to the subtree entries do not identify their
consumer. This review covers the specified branches and their active
source counterparts. It leaves generated object layout, unrelated
callbacks, actual clock counts, register contents and runtime boot behavior
unverified.
