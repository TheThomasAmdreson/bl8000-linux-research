# Factory `cgroup_move_task()` source review

Date: 2026-12-12  
Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base used for this export: `0xffffff8008080000`

## Factory evidence

The retained Ghidra export labels the function `FUN_ffffff8008299530`, body
`0xffffff8008299530..0xffffff800829963b` (Image offset `0x219530`). A fresh
read-only decode of the Image KALLSYMS resolves this exact entry to
`cgroup_move_task`; direct caller `0xffffff80082ff7d0` resolves to
`css_set_move_task`. The KALLSYMS sidecar is
`psi-cgroup-move-task-kallsyms-20261212.txt`, SHA-256
`657a8c75f0f554bcd3dd4cd2424593e870f4785025e26589fa87bb9d29b2341e`.

- Raw instructions and pseudocode: `psi-cgroup-move-task-stock-export-20261212.txt`, SHA-256
  `5496b74c5f1065dfa70ea441aa6678e0e7775c503ae42a164b3fb0a77234f9f8`.
- Incoming refs: `psi-cgroup-move-task-entry-xrefs-20261212.tsv`, SHA-256
  `83d25b020ec1f4e1c862969c902fcae2bd5867f1980e3ced63025e8596dbf5d1`.
- The Ghidra reference export records one direct call at
  `0xffffff80082ff8f8` from `css_set_move_task`, plus one
  data reference. The Ghidra xref inventory may omit computed references.
- The function's two calls to `psi_task_change()` are at
  `0xffffff80082995e4` and `0xffffff80082995fc`; arguments clear then restore
  the derived task-state mask around the cgroup pointer update.

## Verified branch and source mapping

The raw listing and pseudocode show this sequence on the PSI-enabled path:

1. If the `psi_disabled` selector is set, publish the target `task->cgroups`
   pointer and skip PSI accounting.
2. Otherwise acquire the task runqueue lock.
3. Derive `TSK_RUNNING` when `task->on_rq == 1`; otherwise derive `TSK_IOWAIT`
   from bit 1 of the task byte at offset `+0x570`. Add `TSK_MEMSTALL` from the
   task flags.
4. If the mask is nonzero, remove those states with `psi_task_change()`,
   publish the new `task->cgroups` pointer, then add the states back under the
   new cgroup ancestry. If the mask is zero, only publish the pointer.
5. Release the runqueue lock and restore the saved IRQ/lock state.

This matches the available comparison implementation at
`sources/bl8000-linux-4.19/kernel/sched/psi.c:905-946` at bounded semantic
scope. That other-device source is used only to identify the likely source
shape and API; the branch, masks, field offsets, call order, and locking
behavior above are established from the BL8000 Image.

The active reconstruction's `kernel/cgroup/cgroup.c:869` previously assigned
`task->cgroups` directly in `css_set_move_task()`. It now calls
`cgroup_move_task(task, to_cset)`, and `include/linux/psi.h` declares the
CONFIG_PSI API plus the direct-assignment stub when PSI is disabled. This
matches the reviewed source call boundary and preserves the no-PSI behavior.
The change is an Image-confirmed source correction.

## Limits and remaining work

This does not restore the factory helper implementation: the active tree still
has no `kernel/sched/psi.c`, and `kernel/sched/Makefile` does not yet include
`psi.o`. Since the factory-derived defconfig enables both `CONFIG_PSI=y` and
`CONFIG_CGROUPS=y`, a complete PSI implementation/Kbuild restoration is still
required before source closure. No build was run, so compile/link status is not
claimed. The export only has Ghidra's recorded incoming refs; computed refs
remain possible. Runtime execution or `psi_disabled` state is not inferred.

No build, test, config generation, device access, boot, or flash was performed.


## 2026-12-13 implementation update

The enabled `cgroup_move_task()` helper has now been restored in active
`kernel/sched/psi.c` from this Image-backed review. See
`psi-cgroup-move-task-image-source-recovery-20261213.md`; active file hash is
recorded there and in the latest RESUME.
