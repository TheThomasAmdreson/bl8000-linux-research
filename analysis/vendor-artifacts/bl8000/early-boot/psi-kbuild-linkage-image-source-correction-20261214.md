# PSI Kbuild linkage correction from factory evidence

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Evidence and discrepancy

The provenance-backed factory autoconf artifact records `CONFIG_PSI=1` and
omits `CONFIG_PSI_DEFAULT_DISABLED`; details and source hash are recorded in
`psi-kconfig-defconfig-source-review-20261212.md`. Factory KALLSYMS and saved
Image exports contain the PSI implementation (`psi_task_change` at
`0xffffff8008298d40`, `psi_init` at `0xffffff8009c36624`, among others).
Factory `sched_init` directly calls `psi_init`; the call and function range are
documented in `psi-init-averaging-period-image-review-20261212.md`. The factory
also has the level-6 `psi_proc_init` descriptor at
`0xffffff8009d388e8`, resolved to `psi_proc_init` at
`0xffffff8009c366b8`; see `psi-file-operations-image-source-recovery-20261214.md`.

The active tree now contains `kernel/sched/psi.c`, PSI declarations in
`include/linux/psi.h`, and the factory-selected PSI Kconfig option. However,
`kernel/sched/Makefile` had no `psi.o` entry. With `CONFIG_PSI=y`, the
reconstructed implementation would therefore be omitted from the kernel
objects, leaving PSI callers unresolved and preventing the restored `psi_init`
and proc init code from entering the image.

## Correction

Added `obj-$(CONFIG_PSI) += psi.o` to `kernel/sched/Makefile`, following the
existing per-feature scheduler-object convention. The condition is supported
by the provenance-backed factory config; the source object and its factory
symbols/init paths are independently confirmed by the Image evidence above.
This corrects only the object-selection edge. It does not establish that the
active reconstructed source compiles, that all PSI semantics/layouts match,
or that the whole kernel links or boots.

Active-source hashes at this checkpoint: `kernel/sched/Makefile`
`567a4129daf366ef7d19001ae9d838cf7d444f6dbfefd0090ba39a8ade75ab57`,
`kernel/sched/psi.c`
`3343832a48dae00c0b8308a4a71f02bc5fde5e7a7716d3324c71d4b00def483c`, and
`include/linux/psi_types.h`
`5c66faa7e53c890172e1327340fcf623ab76dc232254639da86a77c1e497092e`.

No build, test, generated-config step, device action, boot or flash was run.
