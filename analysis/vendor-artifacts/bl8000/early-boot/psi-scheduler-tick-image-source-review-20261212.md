# Factory `scheduler_tick()` PSI memstall hook review

## Scope and artifact identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Ghidra program: retained `vendor-4.19.Image`, read-only/no-analysis.
- Factory KALLSYMS symbol/address: `scheduler_tick`, VA `0xffffff80082690d0`.
- Body range: `0xffffff80082690d0..0xffffff8008269243`.
- Saved pseudocode/raw export SHA-256: `8f03fe6aacd3dcd316112c94d7c834c6ca50de21d539909beeb1fdd924a605aa` (`psi-scheduler-tick-stock-export-20261212.txt`).
- Saved incoming-reference TSV SHA-256: `4ca38f187cdc1a155c91f5dd80d6377593ce8cb2de8104e04e3c9f4c676a2434` (`psi-scheduler-tick-stock-xrefs-20261212.tsv`).
- Related saved Image export `page-alloc-psi-memstall-stock-exports-20261212.txt`, SHA-256 `88191a819685d9252136e4f52a7979ef692ad8de198559440060b49c9dd1074c`, contains the `psi_memstall_enter/leave` bodies.
- Factory config evidence includes `CONFIG_PSI=y` in `stock-config-exact-autoconf-20261205.h` (config SHA is recorded in the source-closure notes).

## Factory branch and source comparison

The reviewed `scheduler_tick()` path updates the current class tick and global
load, then tests the factory `psi_disabled` static key at
`0xffffff800a0e7790`. When the key is false, it tests bit 0 of the byte at
`curr + 0x37` and conditionally calls `psi_memstall_tick(curr, cpu)` at
`0xffffff8008269218`, before the runqueue unlock at `0xffffff8008269220`.
Because the flag word starts at `task_struct + 0x34`, this is bit
`0x01000000` of `task_struct->flags`. The separately exported factory
`psi_memstall_enter()` and `psi_memstall_leave()` read, set and clear exactly
that bit in the same word; the named `PF_MEMSTALL` meaning is corroborated by
the available 4.19 reference source. `psi_init()` provides the static-key
polarity: its disabled-PSI branch sets `psi_disabled`, while the enabled path
leaves the key false. Thus the Image tick hook runs only when PSI is enabled
and the current task has `PF_MEMSTALL` set.

Before this review, active
`sources/linux-4.19.191-stock-reconstruction/kernel/sched/core.c` performed
the same tick/load sequence but unlocked the runqueue immediately after
`calc_global_load_tick()`. It had no PSI hook. Active
`include/linux/sched.h` also omitted the factory-confirmed `PF_MEMSTALL`
constant, and active `include/linux/psi.h` had only enter/leave declarations.
The Image branch therefore identifies a concrete source omission, rather than
an inference from attempt #103.

The active tree now restores the bounded behavior: `PF_MEMSTALL` is defined
as `0x01000000`; under `CONFIG_PSI`, `scheduler_tick()` checks
`!static_branch_likely(&psi_disabled)` and `curr->flags & PF_MEMSTALL`, then
calls `psi_memstall_tick(curr, cpu)` while the runqueue is still locked. The
minimal PSI header declares the static key and tick function and supplies
no-op stubs when PSI is disabled. This is a source reconstruction from the
factory branch and same-Image flag writers. Xiaomi/other 4.19 source was used
only to corroborate API/flag naming and static-key idiom.

## Evidence limits and remaining work

This establishes static control/data flow in the factory Image and a bounded
source correction. It does not show that a memstall tick occurred at runtime,
that all PSI producers/consumers have been restored, or that the active tree
builds. In particular, `kernel/sched/psi.c`, PSI config/Kbuild integration,
full scheduler/cgroup hooks, and factory-vs-source coverage of the remaining
PSI functions are still incomplete. The broad checklist row 816 remains
partial for IRQ allocation/page allocator and PSI dependencies. No build,
test, config generation, device operation, boot or flash was run.
