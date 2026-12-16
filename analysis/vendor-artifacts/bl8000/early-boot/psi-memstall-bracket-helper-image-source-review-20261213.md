# Factory PSI memstall bracket helpers — Image/source review

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory symbols: `psi_memstall_enter` VA `0xffffff8008299350` and
`psi_memstall_leave` VA `0xffffff80082993dc`.

## Retained evidence and source candidate

Reused the read-only Ghidra export
`page-alloc-psi-memstall-stock-exports-20261212.txt` (SHA-256
`88191a819685d9252136e4f52a7979ef692ad8de198559440060b49c9dd1074c`). It
contains raw AArch64 instructions and pseudocode for both helpers. Incoming
references are in `psi-memstall-enter-stock-xrefs-20261212.tsv` (SHA-256
`3fb144509d23c2c8b9d031041b544dd1836f1177c387f87b94111cfed15d5601`) and
`psi-memstall-leave-stock-xrefs-20261212.tsv` (SHA-256
`f16e5e05a374d77bb79e79843fadedba18fcc8ba73d8c9c68d02c2c0517a5232`). Both
functions, their incoming facets, and their direct call sites were already
retained, so no new Ghidra request or table export was needed.

The active reconstruction has `CONFIG_PSI=y` in
`arch/arm64/configs/bl8000_initramfs_defconfig`, declarations in
`include/linux/psi.h`, and calls from `mm/page_alloc.c`. At audit start it had
no `kernel/sched/psi.c` and no `obj-$(CONFIG_PSI) += psi.o` in
`kernel/sched/Makefile`. The available BL8000 donor source
`sources/bl8000-linux-4.19/kernel/sched/psi.c` has SHA-256
`70290e29bed24f100aa2a7567df1c784ecf234810e919e05c8efbde531733898`; the
two retained donor copies (BL8000 and Xiaomi) are byte-identical, so neither
copy alone establishes factory behavior. Donor locations below are only
candidate source locations, checked against the BL8000 Image.

## Factory behavior checked

For `psi_memstall_enter()` the Image checks the `psi_disabled` static-key
state; if enabled, it saves `current->flags & PF_MEMSTALL` through the caller's
pointer and returns without changing state when already nested. Otherwise it
locks the current runqueue with IRQs disabled, normalizes the runqueue PSI
state bits, sets `PF_MEMSTALL` (`0x01000000`), calls
`psi_task_change(current, 0, TSK_MEMSTALL=2)`, and unlocks.

For `psi_memstall_leave()` it returns when PSI is disabled or the saved flags
indicate an enclosing memstall section. Otherwise it takes the same runqueue
lock, normalizes the runqueue PSI state bits, clears `PF_MEMSTALL`, calls
`psi_task_change(current, TSK_MEMSTALL=2, 0)`, and unlocks. Thus nested
memstall sections do not double-count the transition.

The compared BL8000 donor bodies at `kernel/sched/psi.c:816–867` have this
same branch order, nesting behavior, IRQ/runqueue critical section, flag
updates, and `psi_task_change()` arguments. The helper bodies are therefore
Image-supported as a bounded source recovery; this does not authenticate the
remainder of that 36-KiB file. Xiaomi is not used as authority for the
behavioral conclusion.

Recovered these two verified bodies into the active
`sources/linux-4.19.191-stock-reconstruction/kernel/sched/psi.c` (SHA-256
`d3f6dd4b53f2013f8982bd712e062b3994c47d5ca99ccb16bf3e96f3bab54e85`). The
file is intentionally not wired into Kbuild yet: `psi_disabled`,
`psi_task_change()` and the rest of the PSI core still need Image-led recovery.

## Caller and active-tree state

Factory `__alloc_pages_nodemask()` calls `psi_memstall_enter()` at
`0xffffff80083988a0` before entering direct reclaim and calls
`psi_memstall_leave()` at `0xffffff80083988e8` after restoring the prior
`PF_MEMALLOC` and reclaim-state values. This matches the already corrected
active `mm/page_alloc.c::__perform_reclaim()` bracket; see
`page-alloc-direct-reclaim-psi-image-source-review-20261212.md`.

Only the two checked bodies were added; no donor-wide copy was made. Defining
these functions alone leaves the `CONFIG_PSI=y` reconstruction incomplete.
The exact static-key implementation,
`psi_task_change()`, initialization, scheduler/cgroup interfaces, trigger and
poll work, and the factory-specific `psi_period` behavior must be recovered
and checked before the core file/Kbuild wiring is added. In particular,
`psi_period` is an Image-confirmed enabled marker in this build, unlike the
interval semantics in both byte-identical donor files; see
`psi-init-averaging-period-image-review-20261212.md`.

This report closes only the two memstall wrapper bodies and their direct
allocator call ordering at bounded semantic scope. It does not claim PSI
runtime state, a boot-time reclaim event, or complete PSI source/link closure.
Static only; no build, test, config generation, device action, boot, or flash.
