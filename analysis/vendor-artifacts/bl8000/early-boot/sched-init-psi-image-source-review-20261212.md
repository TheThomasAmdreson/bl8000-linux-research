# Factory `sched_init()` PSI initialization edge

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory `psi_init()` entry: `0xffffff8009c36624`; direct call at
  `0xffffff8009c35e60` inside factory `sched_init()` (`0xffffff8009c35aac`).
- The saved Ghidra xref TSV records two incoming references, one direct call
  and one data reference: `psi-init-stock-xrefs-20261212.tsv`, SHA-256
  `1b2f2e66cbfa3369df1285227300487606d6821fc6d766413012d4dbb38f6cf8`.
- `psi_init()` pseudocode/raw export SHA-256:
  `e3e9e07709f034ff86bc93969a9edbe8eb5a9176003d60dbba082f0e79ab3b26`.
- The surrounding factory scheduler tail is retained in
  `sched-init-tail-stock-listing-20261206.s`, SHA-256
  `eda03ffee8715dfb363c23b7c039fdb6668b7d7b5f3a06a01f80cccd5b93e8a3`.
- Factory config header `stock-config-exact-autoconf-20261205.h`, SHA-256
  `905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb`, has
  `CONFIG_PSI`, `CONFIG_UCLAMP_TASK`, and
  `CONFIG_MTK_SCHED_BIG_TASK_MIGRATE` enabled.

## Factory sequence and active-source delta

At the end of `sched_init`, the factory listing shows, in order:

1. `init_schedstats()` at `0xffffff8009c35e5c`;
2. `psi_init()` at `0xffffff8009c35e60`;
3. `init_uclamp()` at `0xffffff8009c35e64`;
4. store `1` to `scheduler_running` at `0xffffff8009c35e70`;
5. `task_rotate_work_init()` at `0xffffff8009c35e74`.

The exact KALLSYMS identity for the last call is already retained in
`big-task-migration-feature-symbols-20261206.txt`. The factory `psi_init()`
body enables the disabled static key on its disabled branch; on its enabled
branch it stores `1` in `psi_period` and calls `group_init(&psi_system)`, as
documented in `psi-init-averaging-period-image-review-20261212.md`.

Before this review, active `kernel/sched/core.c::sched_init()` called
`init_schedstats()`, then `task_rotate_work_init()`, then `init_uclamp()`, and
set `scheduler_running = 1`; it had no PSI init call. The active source now
calls `psi_init()` under `CONFIG_PSI` immediately after `init_schedstats()`,
then performs uclamp initialization, sets `scheduler_running`, and only then
calls `task_rotate_work_init()` under its factory-configured option. The
minimal `include/linux/psi.h` declares `psi_init()` with a no-op stub when PSI
is disabled.

## Scope and limits

This restores the statically confirmed factory init call and ordering of the
reviewed tail. It does not reconstruct `psi_init()` implementation or the PSI
subsystem: active `kernel/sched/psi.c`, PSI Kconfig/Kbuild, boot-parameter
handling, cgroup integration, and other PSI callers remain open. The ordering
comparison is static; no init routine execution is claimed. No build, test,
config generation, device access, boot or flash was performed.
