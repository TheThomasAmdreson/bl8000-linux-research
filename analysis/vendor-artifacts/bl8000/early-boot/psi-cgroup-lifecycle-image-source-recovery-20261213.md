# Factory PSI cgroup lifecycle source recovery

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Saved function export SHA-256: `a50638c12c04d3094f7890360dc53d4bc402d3ca2dbfd286243b1e0719577c74`

## Recovered APIs

Factory `psi_cgroup_alloc()` at `0xffffff800829945c` has a disabled static-key bypass. When enabled it requests one per-CPU `psi_group_cpu` object (`size=0x80`, `align=0x40`, `GFP_KERNEL`), stores the result in `cgroup.psi.pcpu` at `cgroup+0x3a8`, returns `-ENOMEM` on NULL, and calls `group_init(&cgroup->psi)` at `cgroup+0x388` on success. Its direct caller is `cgroup_mkdir` at `0xffffff80082fda2c`; the saved callsite review records that allocator failure skips the later BPF inherit operation and BPF-inherit failure frees the newly initialized PSI group.

Factory `psi_cgroup_free()` at `0xffffff80082994c0` has the same disabled-key bypass. Enabled cleanup synchronously cancels `cgroup.psi.avgs_work`, frees `cgroup.psi.pcpu`, and checks the trigger-state mask before the one-time `psi: trigger leak` warning/break. Its two direct callsites include cgroup-create unwind and `css_free_rwork_fn` (`0xffffff8008301910`), with release ordering recorded in `psi-cgroup-lifecycle-image-source-review-20261212.md`.

Restored these two APIs in active `kernel/sched/psi.c` using the confirmed cgroup member/type and `group_init()`. Source calls `alloc_percpu(struct psi_group_cpu)`; the factory call passes size 0x80, alignment 0x40 and GFP_KERNEL to the underlying per-CPU allocator. It preserves the factory NULL failure and cleanup ordering. Active PSI file SHA-256: `{h}`. The cgroup API declarations/stubs and cgroup callsites were already restored in the active tree, as documented by `psi-cgroup-structure-image-review-20261212.md` and the lifecycle report addendum above.

## Limits

This closes the two lifecycle helpers only. It does not prove the full compiled `cgroup`/`psi_group` layout, all allocation-helper internals, cgroup lifecycle runtime outcome, PSI trigger/reporting core, or Kbuild. No runtime or #103 inference is made. No build, test, config generation, device action, boot, or flash was performed; checklist row 942 remains Partial.
