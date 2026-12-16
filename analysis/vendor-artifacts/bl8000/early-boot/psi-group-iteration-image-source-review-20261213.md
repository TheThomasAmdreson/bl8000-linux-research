# Factory PSI cgroup-to-global group iteration

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Containing factory function: `psi_task_change`, VA `0xffffff8008298d40`  
Saved raw/pseudocode export SHA-256: `89648c67edbbfb5beeefac4cc483df37ea8f30b4f32ba43c54790390a107f537`

## Factory iteration path

The saved pseudocode and raw instructions at `0xffffff8008298dfc..0xffffff8008298e54`
show an iterator that starts from the task's css_set and default-hierarchy
cgroup, walks parent links, skips the hierarchy root as a per-cgroup PSI
group, then visits global `psi_system` exactly once and terminates on the next
loop. Factory layout anchors used by this branch are:

- `task_struct.cgroups` at `task+0x910`;
- `css_set.dfl_cgrp` at `css_set+0x48`;
- cgroup parent link at `cgroup+0x108`;
- embedded cgroup PSI group at `cgroup+0x388`;
- global PSI group symbol `psi_system` at `0xffffff8009dc1900`.

At each selected per-cgroup group, `psi_task_change()` obtains the group's
per-CPU storage and applies the transition. When no non-root cgroup remains,
the Image substitutes `psi_system`; after processing that group it returns.
This establishes static iteration logic, not the current cgroup chain of any
runtime task.

## Active source recovery

Restored `iterate_groups()` and the `psi_system` storage declaration in active
`kernel/sched/psi.c`. The Image-confirmed cgroup PSI field and offsets were
already reviewed in `psi-cgroup-structure-image-review-20261212.md` (including
its later field-interpretation correction). The active `cgroup_psi()` inline
API was absent, so restored it in `include/linux/cgroup.h` for both
`CONFIG_CGROUPS` and disabled-cgroup stub paths; enabled path returns
`&cgroup->psi`. These changes follow the Image-backed field address and the
4.19 API shape. File SHA-256 after this restoration:

- `kernel/sched/psi.c`:
  `bac3e1fe20c33773b035ba1714a9a19ef1f5513f5c650a6e791718a9af3c0f35`.
- `include/linux/cgroup.h`:
  `a85d39a5a3f94dc747c1e0c26ccf65cfdce4a27a82ed3210ee8051fa1bbaba94`.

The helper is not yet connected to a restored `psi_task_change()` caller.
Kbuild remains unwired. No additional Ghidra export was needed because the
saved factory function export contains both code facets. Static audit only;
no build, test, config generation, device access, boot, or flash.
