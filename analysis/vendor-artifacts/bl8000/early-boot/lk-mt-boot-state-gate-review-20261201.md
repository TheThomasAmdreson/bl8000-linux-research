# `mt_boot` state gate and coordinator entry

Date: 2026-12-01  
Artifact: `analysis/lk-a-core.bin`, SHA-256 `be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`  
Method: static Thumb disassembly of bounded byte ranges; no device interaction.

## Call site and behavior

At `0x4602a726..0x4602a734`, candidate `mt_boot` loads a pointer from a global-derived slot, reads the pointed-to 32-bit word, and compares it to decimal 99. If it is 99, the coordinator call at `0x4602a734` is skipped. For every other value it calls `0x4606b70c`; a nonzero return would write 3 through that pointer and loop, while zero falls through to the coordinator. Since the helper always returns zero, the `mt_boot` pre-gate never writes 3.

The exact target bytes at file offset `0x6b70c` decode as:

```asm
4606b70c: 2000       movs r0, #0
4606b70e: 4770       bx lr
```

There are no arguments read, memory accesses, or other side effects on this helper path. It always returns zero. The helper's return value is zero at coordinator entry; coordinator does not consume a state argument and independently loads a different global pointer/state before dispatching values 0–9 through `TBB` at `0x4602a3d8`. Thus the `mt_boot` pre-gate word and coordinator's dispatch state must be tracked separately.

## Register and pointer notes

- `mt_boot` candidate entry: `0x4602a674`; callback parameter is the descriptor pointer in `r0` per the table dispatcher review.
- `mt_boot` `r6` is formed from literal `0x0012ef58` at file offset `0x2a7e8` and PC-relative addition, yielding link address `0x46158ddc`.
- Its pointer slot uses offset `0x520`, yielding `0x461592fc` (runtime `0x483592fc`). The initialized raw slot word is `0x46908f9a`, an external DRAM address. The stock LK log's mblock range `[0x40000000,0x48080000)` contains it. It is unaligned by two bytes; no saved memory dump or source-level type identifies the pointed object. Do not call this coordinator's dispatch-state pointer.
- Coordinator uses a separate base: its literal `0x0012f20e` plus PC yields `0x461595dc`; offset `0x520` gives slot `0x46159afc`, whose raw initialized word is `0x4835c5d4`. This is an LK runtime address in the startup zero-fill interval `[0x48359cb8,0x4848db1c)`. This is the pointer dereferenced at coordinator `0x4602a3d0..0x4602a3d2` and therefore the dispatch-state word location. It starts at zero after LK BSS clear, but code writes to it before and during boot.

## Coordinator dispatch state producers

Static xrefs to the coordinator state target `0x4835c5d4` include 42 exact data references; 15 are direct stores. The following recovered writers establish that BSS zero is only the startup value, not necessarily the value at `mt_boot`:

- `FUN_460045a8` (called at `0x46003a4e` from `FUN_46003800`, the platform-init candidate reached by bootstrap2 before the app-init dispatcher) writes values 99, 4, or 2 depending on boot-mode/early-key conditions. It calls `FUN_460260a4` first to consume an input mode if accepted; otherwise it inspects reset/PMIC and key conditions. One fallback return path writes 2; key-selection and special boot paths can write other values or return without an assignment. Exact conditions and target state are in the Ghidra pseudocode evidence, but real stock selector state was not captured.
- `FUN_46005bbc` is a key-selection loop and writes 2, 99, or 0 based on observed key transitions; another branch writes 0 and sets a separate flag to 1.
- `FUN_460260a4` checks an external `PLPL` signature and accepts only input values in `{1,2,4,5,6,7,99}` before copying the byte-sized input into the coordinator state word. A normal input of 0 is not accepted by this helper.
- Other recovered later writers include `FUN_4601f1e8` (writes 7 on a guarded branch), `FUN_46022798` (writes 0), `FUN_46022834` (writes 8 or 0), `FUN_460261e0` (writes 2 on an image/config validation failure), and `FUN_46056e64` (transitions 8→9 on its guarded path). These are not evidence that any one path ran in the normal stock boot.

Important exact write sites to revisit in source-to-instruction work: `FUN_460045a8` stores 99 at `0x460045ec`, 2 at `0x46004620`, 4 at `0x460046ee`, and 99 at `0x460046fa`; `FUN_46005bbc` stores through its loaded coordinator-state pointer at `0x46005cde`, `0x46005dec`, `0x46005df8`, and `0x46005e04`; `FUN_4601f1e8` stores 7 at `0x4601f42e`; `FUN_46022798` stores 0 at `0x460227e8`; `FUN_46022834` stores 8 at `0x4602287c` and 0 at `0x4602289a`; `FUN_460260a4` stores the accepted PLPL-provided mode byte/value at `0x460260f8`; `FUN_460261e0` stores 2 at `0x46026232`; `FUN_46056e64` stores 9 at `0x46056ec8`. These are exact instruction-level writes to `0x4835c5d4` per Ghidra data xrefs; writer predicates remain necessary to determine which is reached.

The pre-dispatch call graph is partly closed. `FUN_46003800` is called by bootstrap2 before `FUN_46027e78` and calls `FUN_460045a8` at `0x46003a4e`. Within the selector, `FUN_460260a4` is called at `0x460045c6`, `FUN_46022834` at `0x46004728`, and the key loop `FUN_46005bbc` at `0x4600475e`. `FUN_46022834` calls `FUN_46022798` at `0x46022836`; that function calls `FUN_4601f1e8(1)` at `0x4602279c`, so the guarded write of state 7 is reachable through this selector subpath. Later, `FUN_46003800` itself calls `FUN_4601f1e8(0)` at `0x46003d20`, explicitly suppressing its `param_1`-gated state-7 store. Other platform-init calls after selector return have not been exhaustively proven free of indirect state writers.

The `TBB` byte table at `0x4602a3dc..0x4602a3e5` is `92 92 67 92 05 92 05 92 92 92`. With the table base at `0x4602a3dc` and Thumb TBB's doubled byte offsets, states 0,1,3,5,7,8,9 dispatch to `0x4602a500`; state 2 dispatches to `0x4602a4aa`; states 4 and 6 dispatch to `0x4602a3e6`. State 2 and states 4/6 each reach the AVB parent at `0x460611b0` along distinct setup paths; the default group has a separate call at `0x4602a51c`. This is now an exact state-to-block mapping, but not a runtime-state attribution.

REA Evidence: coordinator-state xrefs `ev_9fb91aa85d4603aeb90a00fd8b644849473193c623875fa643d1fac8274c3219` (42 refs); `FUN_460045a8` pseudocode `ev_fec042b35e2bed84e88ba698e6817ec41bfc3e768b1b92a958fdfae741a0ede6`; PLPL mode selector `FUN_460260a4` pseudocode `ev_183194e8c41d7282b8173abbb103790ccebf050cbfcce763621191ac0f63125e`; key-selection loop `FUN_46005bbc` pseudocode `ev_9f28a7c5b531888f2b5abcbf24bcf64869244e21d0fa8ffb9c03173fb5ef3b1a`; platform-init caller `FUN_46003800` pseudocode `ev_99acefe1cef00340f7da7d95203a5fc9596661ac7d095b9f9d1c1a9c4f61d254`; `FUN_46022834` pseudocode `ev_3f2216b981029be579526ea74dffa84634a4c22405073f28e5a7a884bbd54889`; `FUN_46022798` pseudocode `ev_1436649dd1dc5df02e8fc32a9c3f48bd1adc3cc764841bf07c38aff4bdad64fc`; `FUN_4601f1e8` pseudocode `ev_c490fa6d730e89d5e7e9ae5ceb8391354c6f12268892d4dc570ec280e82f5f3b`.
- The helper has no parameters in the observed body and returns constant `0`; do not infer its name or intended source-level purpose from the call site alone.

## Consequence for the boot audit

## Normal-boot state selection: exact stock-log correlation (2026-12-01)

The stock capture `diagnostics/alpine-stock-20261125/lk.log` records, in order at timestamp 1852 ms, `[is_force_boot] Bypass Kernel Power off charging mode and enter Normal Boot` (line 2072) and `< Kernel Enter Normal Boot >` (line 2074). The first string is referenced by forced-Thumb code at `0x460227d2` in `FUN_46022798`; the second is referenced at `0x4600472e` in `FUN_460045a8` after its call to `FUN_46022834`.

On this branch, `FUN_46022798` first calls `FUN_4601f1e8(1)` (`0x4602279c`) and proceeds only when it returns zero. After `FUN_4600458c()` returns zero, the normal-boot path emits the bypass message and stores literal zero through the coordinator-state pointer at `0x460227e8`. It returns 1. `FUN_46022834` receives that nonzero result and takes its early return at `0x46022880..0x46022890`, returning zero without the later state-8/state-0 alternatives. `FUN_460045a8` then takes its zero-result branch at `0x4600472e`, emits `< Kernel Enter Normal Boot >`, and returns immediately. Therefore the paired messages in this exact stock log identify the normal selector route that wrote coordinator state 0; they are stronger attribution than the separate later text `lk boot mode = 0`.

After the selector returns to platform-init, the state xref at `0x46003a58` is a read used to conditionally run another initializer, not a store. The later `FUN_4601f1e8(0)` call at `0x46003d20` cannot take its parameter-gated state-7 store. The platform-init call to `FUN_46057194` can reach `FUN_46056e64`, but that writer stores 9 only when current state is 8; it leaves state 0 unchanged. Other exact references surfaced by the 42-xref census (`0x4601e6c4`, `0x46023660`, `0x4602bf38`, `0x46005304`, `0x460569ea`, `0x460571c2`) are loads/compares, not writes. Thus the recovered **direct** coordinator-state references and identified guarded writer calls in this platform-init path do not overwrite the selected zero before `mt_boot`. Unmodeled indirect side effects of other callees are not globally excluded by this address census. This closes the ordinary stock-log state's statically recovered path into coordinator dispatch; it does not assign a state to experiment #103, whose retained PLLK dump has no LK log.

State 0 indexes the default TBB block at `0x4602a500`. That block calls parent candidate `0x460611b0` at `0x4602a51c`, statically wiring state 0 to the default AVB/boot-image preparation route. The same stock log then gives runtime corroboration: at 2509 ms it creates the AVB workspace, at 2715 ms reports a `boot_a` hash mismatch, at 2794–2795 ms reserves `dtb_kernel_addr_mb`, `kernel_addr_mb` and `ramdisk_addr_mb`, and by 2815 ms records `avb_ret = 0` and `ret = 0`. It later reports `load boot image takes 5317 ms` at 7826 ms and creates those named ranges at 8382 ms before booting Linux. With the already-correlated state-0 selector in this same capture, these messages support that the state-0 parent route was entered and reached successful boot-image preparation in this stock run. The initial hash error is not the final AVB outcome; the log records subsequent success. This does not identify the exact runtime partition records or every parser/FDT branch. It does not attribute any of those values or successful guards to experiment #103.

The parent candidate’s conditional call to body `0x46060e88`, AVB-result guard and DTB/FDT consumers remain documented in `lk-fdt-output-slot-writer-audit-20261201.md` and `lk-boot-item-cache-and-avb-loop-20261201.md`. Their detailed runtime branch choices are not individually printed in the stock log, so keep those claims at candidate-path granularity.

Exact supporting listings: `lk-normal-boot-state-selection-thumb-20261201.s` (the selector/force-boot helper) and `lk-platform-init-state-readers-thumb-20261201.s` (the coordinator-connected platform-init range). The first is decoded from the shipped LK core SHA recorded above. Function names are analyst labels, and the Thumb decode is checked against the observed strings and call targets.

The conditional `state=3` write in the `mt_boot` pre-gate is unreachable for this exact helper body. The ordinary run represented by the 2026-11-25 stock LK log is now statically attributed to coordinator state 0 by the paired normal-selector messages and exact state store. The later string `lk boot mode = 0` is still not proven to print this same state variable. Experiment #103 remains unassigned to a TBB state because its retained PLLK capture has no LK log or saved coordinator memory. The #103 runtime value requires an attributed LK trace or memory evidence; static reconstruction of that attempted kernel's exact LK path remains open. This supersedes the earlier uncertainty in the initial paragraph and in the older status paragraph above, which predate the paired-string/source correlation.

## Same-boot confirmation in the 2026-11-30 stock capture

The paired normal-selector messages also occur in
`diagnostics/android-stock-boot-20261130/pl_lk.txt` at 1873 ms. In that same
file, LK reports `avb_ret = 0` / `ret = 0` at 2881 ms, finishes `load boot
image` at 7891 ms, creates the kernel and DTB workspaces, and logs
`booting linux @ 0x40080000` followed by `jump to K64 0x40080000`. This makes
the coordinator-state-0 attribution and successful parent boot-preparation
path same-capture evidence for the factory run used in the other cross-checks,
not only the separate 2026-11-25 ordinary stock trace. It still does not log
the nested FDT parser's exact branch, the SMC tuple, or FDT bytes, and must not
be attributed to #103.

Bounded source listing for the caller: `lk-mt-boot-entry-thumb-20261201.s`. The coordinator listing is `lk-boot-state-coordinator-thumb-20261201.s`. The helper’s surrounding code at `0x4606b710+` is unrelated to this call target and must not be conflated with the two-instruction function at `0x4606b70c`.
