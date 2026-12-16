# Factory `pwrap_disable.descriptor` is dynamic-debug metadata — 2026-12-10

## Finding

The KALLSYMS label `pwrap_disable.descriptor` at
`0xffffff8009f6e318` is a `struct _ddebug` callsite record, not evidence of
CFI metadata or a function-pointer owner. The prior session checkpoint's
description of this as a “CFI descriptor” was incorrect.

Evidence from the exact factory Image (SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`):

- The saved `pwrap_disable` disassembly reads byte
  `0xffffff8009f6e33a`, exactly descriptor address `+0x22`, then tests bit 2.
- The function passes the descriptor address to the dynamic-debug helper and
  uses the format string `"pmic wrap disable\n"` when that bit is set.
- The raw descriptor record at Image file offset `0x1eee318` is five 64-bit
  words, with the fifth word `0x1221`; the next record begins at `+0x28`.
- Translating the four pointer fields using the Image base
  `0xffffff8008080000` resolves them exactly as `_ddebug` expects:
  `mtk_pmic_wrap_v1`, `pwrap_disable`,
  `drivers/soc/mediatek/mtk-pmic-wrap_v1.c`, and `pmic wrap disable\n`.
- In this kernel's `include/linux/dynamic_debug.h`, `struct _ddebug` contains
  four pointers followed by `lineno:18` and `flags:8`. Thus the packed word
  `0x1221` has line number `0x1221` and zero flags. `_DPRINTK_FLAGS_PRINT` is
  flags bit 0, represented at descriptor byte `+0x22`, bit 2. That bit is
  clear in the factory record, matching the branch condition.

The active source header documents this layout at
`sources/linux-4.19.191-stock-reconstruction/include/linux/dynamic_debug.h:14`;
the active `pwrap_disable()` uses `dev_dbg()` at
`drivers/soc/mediatek/mtk-pmic-wrap.c:854`, which is consistent with the
observed callsite behavior. This resolves the descriptor's role, not the
function's external caller or registration path.

A bounded search of the saved text/log diagnostics for `pmic wrap disable`
and `disable pwrap before wdt` found no matching lines. The first message is
behind this factory callsite's disabled dynamic-debug bit, so its absence does
not show that Linux `pwrap_disable()` did not execute. The second message is
from the separate LK watchdog-reset routine; Linux and LK reset behavior must
remain distinct.

## Reachability status remains open

The exact-image scans still show one absolute qword pointer to
`pwrap_disable` (the KALLSYMS address entry), no aligned direct AArch64 `BL`,
and no `pwrap_disable` slot in the observed `pwrap_drv` registration object.
Those facts do not prove global unreachability: encoded/relative references,
computed control flow, and an unobserved callback table remain outside the
proof. The `.descriptor` record is unrelated to that question. Keep the
`pwrap_disable` trigger unresolved; do not register it as a PM callback based
on this evidence.

No source change, build/test, device command, reboot, or flashing occurred.
