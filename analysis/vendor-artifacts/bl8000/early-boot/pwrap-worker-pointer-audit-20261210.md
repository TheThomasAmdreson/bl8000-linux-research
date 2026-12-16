# Factory PWRAP worker pointer audit — 2026-12-10

## Scope and artifacts

Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
KALLSYMS places `wake_up_pwrap` at `0xffffff80086d6da0`,
`pwrap_thread_kthread` at `0xffffff80086d6e10`, and `pwrap_interrupt` at
`0xffffff80086d992c`. Factory exports were obtained from the existing Ghidra
database read-only with analysis disabled:

- `pwrap-wake-up-ghidra-20261210.txt`, SHA-256
  `cafbdb294ed8f41a31c9393ccdd62cbb34ec6f763670413c9e50b60db57c066c`.
- `pwrap-thread-kthread-ghidra-20261210.txt`, SHA-256
  `cc5f742454cb84d462adac13173a8efbf2c1fd490b29ff124bf268ac88f6ff5d`.
- `pwrap-thread-handle-adrp-census-20261210.txt` and reusable scanner
  `analysis/scripts/audit_image_adrp_page.py`.

## Recovered behavior

`wake_up_pwrap` reads global `pwrap_thread_handle` at VA
`0xffffff800a184ef0`. If it is null, it logs “pwrap_thread_handle not ready”
and returns. Otherwise it calls the wakeup-source stay-awake helper on
`pwrapThread_lock` at `0xffffff800a184ef8`, then `wake_up_process(handle)`.

`pwrap_thread_kthread` is a sleep/work loop: re-enable PMIC logging, collect
monitor records, clear/arm the software monitor, issue a rate-limited AEE
warning (the helper is `___ratelimit(struct ratelimit_state *, const char *)`),
relax the wakeup source, mark the task interruptible, and schedule. No
initialization symbol for this worker was found in the factory KALLSYMS list.

The saved Ghidra references to `.a184ef0` are reads from `pwrap_interrupt`
and `wake_up_pwrap`; no writes were listed. A separate aligned instruction
census covered initialized Image code offsets `[0, 0x1200000)` (Image VA base
`0xffffff8008080000` through `_etext` `0xffffff8009280000`) and found no direct
page-relative store to the `.a184ef0` slot. It found 40 direct page-relative
memory references to the three examined globals, with `.ef0` references being
loads. The `.ef8` wakeup-source address is materialized in the wake helper,
worker, and an inlined interrupt path. Census method and residual limitations
are in its `.txt` artifact.

Across the available source snapshots, four initializer definitions were
found: BL8000 and Ruby `mtk-pmic-wrap_v1.c`, plus the kernel109 and kernel110
`mtk-pmic-wrap-vendor.c` files. All four definitions are wholly enclosed in
`#if 0` / `#endif`; each would initialize the wakeup source and assign the task
pointer from `kthread_create`. No call sites were found in any
`mtk-pmic-wrap*` file. The two `_v1.c` copies are byte-identical (SHA-256
`82e2fa7e571ec38d29ce9870df1876b4a6705e69183c0670652ced0929f6d134`); the two
vendor copies are byte-identical (SHA-256
`18ed31b091ccb7854180de1e69dbe2b66e8a8f5c26960061465bfcec5b9fc1bc`).
The separate byte-identical Ruby/BL8000 `mtk-pmic-wrap.c` copies implement the
worker and wake helpers but do not contain the initializer. The earlier
checkpoint's `#if 0` observation was correct; the subsequent correction that
claimed no donor contained the helper was too broad because it searched only
the non-v1 file. This distinction avoids treating a disabled source fragment
as factory proof. Taken together, the
available factory evidence strongly suggests the worker pointer remains unset
and the hardware-monitor IRQ path logs/skips the wake when it is null. Do not
claim absolute non-reachability: unusual computed aliases or writes outside
the scanned initialized code are residual possibilities.

## Reconstruction consequence / remaining work

Do not enable the disabled worker initialization based only on those source
snapshots. The factory Image census is stronger evidence for the shipped
behavior. Preserve the observed null-worker path unless exact factory evidence
later identifies a compiled initializer.

## Donor-to-factory handler cross-check

The BL8000 donor and Xiaomi Ruby `mtk-pmic-wrap.c` files are byte-identical
(SHA-256 `379b29c0e7f6d627d545181e2a6375874b8943b5ebfe5dc2610c282aff1282db`).
Their generic MT6877/PMIF IRQ branch has CRC bit 2, access-violation mask
`0x30`, monitor bit 27, WDT bit 28, and common IRQ3 clear, matching the factory
`pwrap_interrupt` export at the branch level. The factory address-bearing
evidence remains authoritative for this device: caps `0xa00`, indices 229–233
and 277/283/289, and the exact callback field addresses are in
`pwrap-interrupt-mt6877-table-index-audit-20261210.md`.

The BL8000/Ruby `mtk-pmic-wrap_v1.c` copies and kernel109/kernel110
`mtk-pmic-wrap-vendor.c` copies contain worker initializer definitions only
under `#if 0`; the source-file sweep found no calls to them, so their presence
does not indicate the initializer was built.
The active reconstruction does not yet contain `PMIF_SPI_PMIF_IRQ_FLAG_3`, a
MT6877 master match/data record, or any of the five IRQ helper definitions.
The donor file provides candidate C logic for those helpers, while the separate
disabled initializer snapshots show why worker creation must not be assumed.
The next source step therefore needs
factory-validated PMIF register table entries, helper bodies, MT6877 descriptor
and IRQ route, while preserving the observed null-worker behavior. No code was
changed in this cross-check.
The MT6877 IRQ helper bodies are now recovered separately, but the active
reconstruction still has a generic IRQ handler and lacks verified MT6877 match
wiring. The boot audit remains open. No build, test, device command, reboot, or
flash was performed for this checkpoint.
