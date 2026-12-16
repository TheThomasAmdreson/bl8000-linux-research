# Factory PSI task-state field source correction

Date: 2026-12-13  
Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory function: `psi_task_change`, VA `0xffffff8008298d40`  
Function export SHA-256: `89648c67edbbfb5beeefac4cc483df37ea8f30b4f32ba43c54790390a107f537`

## Factory evidence

The saved raw listing and pseudocode in
`psi-task-change-stock-export-20261212.txt` show a 32-bit task-relative load
from `task + 0x8d8`, a check against the requested PSI set/clear masks, and a
store back to that same offset after applying `(old & ~clear) | set`. This
field is used by the exact factory `psi_task_change()` body; the memory-stall
wrappers call it with `TSK_MEMSTALL` (`2`). The binary and export hashes above
were rechecked during this review. The factory body also uses task CPU at
`+0x4c` and PID at `+0x5b0`; these are independent anchors, not proof of the
entire `task_struct` layout.

## Source gap and correction

The active reconstruction has `CONFIG_PSI=y` in
`arch/arm64/configs/bl8000_initramfs_defconfig`, but its
`include/linux/sched.h` had no `psi_flags` member. The nearby `ioac` and
`CONFIG_TASK_XACCT` members correspond to the same location in the available
BL8000 4.19 source tree, where `unsigned int psi_flags` appears under
`CONFIG_PSI` between `ioac` and the task accounting fields. Added that
conditional member at the corresponding source location in the active tree.
This restores the field consumed by the factory function and preserves the
configuration guard.

The Image proves that a 32-bit PSI state field is accessed at offset `0x8d8`;
the source-tree comparison supports the member name and conditional placement.
This review does **not** prove that the active reconstructed `task_struct`
compiles to offset `0x8d8`: other task fields/configuration and layout-affecting
options still require separate Image-backed audit. No layout assertion or
compiled offset is claimed. After this correction, active
`include/linux/sched.h:1011–1014` has SHA-256
`860d4eb29a6ab10c0f9881d0675de953ca0226167d3d0ac3c09a42f5154dff14`.

## Scope

This is one source-closure correction only. It does not recover
`psi_task_change()`, PSI accounting/group helpers, initialization, reporting,
polling, or the complete PSI core, and does not make `kernel/sched/psi.c`
Kbuild-ready. The historical statement in
`psi-task-change-image-source-review-20261212.md` that `psi.c` is absent was
true when that report was written; the current file is partial and contains
only the reviewed memstall wrappers. Checklist row 942 remains Partial.
Static review only; no build, test, config generation, device access, boot, or
flash was performed.
