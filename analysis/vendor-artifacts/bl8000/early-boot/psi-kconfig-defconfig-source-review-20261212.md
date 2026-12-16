# Factory PSI config option recovery

## Factory evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Provenance-backed exact autoconf header:
  `stock-config-exact-autoconf-20261205.h`, SHA-256
  `905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb`.
- The header defines `CONFIG_PSI=1`, `CONFIG_TASKSTATS=1`,
  `CONFIG_TASK_XACCT=1`, and `CONFIG_TASK_IO_ACCOUNTING=1`; it does not define
  `CONFIG_PSI_DEFAULT_DISABLED`.
- The factory Image contains `psi_init`, the `psi_enable` data global, and the
  `setup_psi` boot-parameter handler. The handler's initial boolean is `1`
  and can be changed through `psi=`; see
  `psi-enable-setup-image-source-review-20261212.md`.

## Active-source discrepancy and correction

Before this correction, active `init/Kconfig` had no `config PSI` or
`config PSI_DEFAULT_DISABLED` entries, and
`arch/arm64/configs/bl8000_initramfs_defconfig` had no `CONFIG_PSI=y` line.
That prevented the source configuration from expressing the factory's
provenance-backed PSI selection.

The two Kconfig declarations were added to the existing CPU/task accounting
menu, and `CONFIG_PSI=y` was added to the BL8000 initramfs defconfig. The
Kconfig prompt/help and default-disabled option shape are corroborated by the
available generic 4.19 reference tree. The factory config and Image establish
that PSI is enabled and not default-disabled for BL8000; the reference tree
does not establish BL8000 behavior.

No `obj-$(CONFIG_PSI) += psi.o` line was added: the active source still lacks
`kernel/sched/psi.c`, and connecting a nonexistent object would not produce a
usable reconstruction. PSI implementation/Kbuild, generated-config
resolution, and all runtime behavior remain open. No configuration was
generated, and no build, test, device operation, boot or flash was performed.


## Subsequent source and Kbuild recovery — 2026-12-14

The earlier statement that no `psi.o` entry was added described the then-current
state, when the active tree had no PSI implementation. The factory-backed PSI
source has since been restored in `kernel/sched/psi.c`. Factory `sched_init`
calling `psi_init`, the PSI implementation symbols, and the level-6
`psi_proc_init` descriptor establish the required object path. Added
`obj-$(CONFIG_PSI) += psi.o` to active `kernel/sched/Makefile`; see
`psi-kbuild-linkage-image-source-correction-20261214.md`. This does not claim a
successful build or close PSI layout/caller/source parity.
