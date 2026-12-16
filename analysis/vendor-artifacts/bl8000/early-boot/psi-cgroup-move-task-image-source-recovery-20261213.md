# Factory `cgroup_move_task()` source recovery

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory symbol/entry: `cgroup_move_task`, `0xffffff8008299530..0xffffff800829963b`  
Saved export SHA-256: `5496b74c5f1065dfa70ea441aa6678e0e7775c503ae42a164b3fb0a77234f9f8`

The active `kernel/cgroup/cgroup.c` already calls this helper from `css_set_move_task()` and `include/linux/psi.h` declares it with a PSI-disabled stub. Restored the missing enabled implementation in active `kernel/sched/psi.c` from the saved factory export and the earlier detailed report `psi-cgroup-move-task-image-source-review-20261212.md`:

- `psi_disabled` branch publishes `task->cgroups` directly and returns;
- enabled path takes `task_rq_lock`;
- derives `TSK_RUNNING` when `task_on_rq_queued()`, otherwise `TSK_IOWAIT` from `task->in_iowait`, then adds `TSK_MEMSTALL` for `PF_MEMSTALL`;
- clears the derived PSI state, publishes the new css_set pointer with RCU, restores the state under the new cgroup ancestry, and unlocks.

Factory raw addresses show the state clear at `0xffffff80082995e4`, pointer store at `0xffffff80082995ec`, state restore at `0xffffff80082995fc`; zero-state branch stores the pointer directly at `0xffffff8008299604..0xffffff8008299608`. The helper remains under `CONFIG_CGROUPS`. Active `kernel/sched/psi.c` SHA-256: `c74ea04d97b36448fe6c24294db1eb85985ab5580479f6b8318aa4b5d1825d9d`.

This closes only the cgroup migration helper. It does not establish a runtime migration, compiled task layout, all PSI callers, or complete source/build closure. Static only; no build/test/config/device/boot/flash.
