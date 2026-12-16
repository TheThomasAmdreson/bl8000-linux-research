# Factory PSI `rt_mutex_setprio()` call-edge disposition

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Function VA: `0xffffff80082692a8`  
Call VA: `0xffffff800826a14c`

## Saved evidence

`psi-scheduler-transition-stock-exports-20261212.txt` is a read-only Ghidra
12.2 export from the retained BL8000 Image project; SHA-256
`8955ababca8733adcb1238d4f9884f364feb32c21bb60ab8e7d0f0b3f144e5b4`. It
contains `rt_mutex_setprio()` pseudocode and raw instructions. The corresponding
incoming xrefs are in `rt-mutex-setprio-entry-xrefs-20261212.tsv`, SHA-256
`9aa7a382fe311b1d10610d92576f81cba23b22763172b78f55cab5b290a37002`.

The export's decompiler diagnostics explicitly mark block
`0xffffff800826a128..0xffffff800826a150` unreachable. The raw listing still
contains a direct `bl psi_task_change` at `0xffffff800826a14c`, which is why the
ReferenceManager reports the xref.

## Branch check and source mapping

In the containing path, the selector `uVar16` starts as `0xa` or `0xe`. The
later priority branches preserve those values or OR in `0x10`/`0x20`; none
clears bit 1. The call block is guarded by `if ((uVar16 >> 1 & 1) == 0)`, so
the call edge is unreachable in the recovered CFG. The block would clear the
wake-requeue bit and set RUNNING plus optional MEMSTALL, but this Image edge
does not establish an executed or reachable runtime path.

Active `rt_mutex_setprio()` queues with `DEQUEUE_SAVE | DEQUEUE_MOVE |
DEQUEUE_NOCLOCK`; `DEQUEUE_SAVE` is the same flag bit as `ENQUEUE_RESTORE`.
Consequently, the restored `psi_dequeue()`/`psi_enqueue()` helpers suppress
task-state accounting for this save/restore requeue, matching the reachable
source behavior. No direct source call was added for the unreachable Image
block.

## Limits and disposition

This resolves the `rt_mutex_setprio()` incoming-reference disposition at
bounded CFG/source scope; it does not prove runtime non-execution beyond the
recovered static graph. The remaining factory PSI callers include
`cgroup_move_task()` and require their own source mapping. No build, test,
generated config, device access, boot, or flash was performed.
