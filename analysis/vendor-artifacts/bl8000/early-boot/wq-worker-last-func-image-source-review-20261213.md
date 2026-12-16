# `wq_worker_last_func` and `worker.last_func` — factory Image/source review

## Scope and evidence

This review closes one source slice needed by the factory PSI task-state path: preserving a worker's just-completed callback and exposing it to scheduler code. It does not close PSI initialization, `psi_task_change()`, or the boot-critical PSI checklist row.

- Factory binary: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`
- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Saved read-only Ghidra export: `wq-last-func-producer-image-evidence-20261213.json`
- Export SHA-256: `52c7a3259942a7cdd5df4f039083c7d0790dbe0fee503e561d33af50096fa695`
- Factory KALLSYMS attribution: `wq_worker_last_func` at `0xffffff800824e1a0` (`driver-bound-kallsyms-targets-20261213.txt`, line 78); `process_one_work` at `0xffffff800825397c` (also named by saved Ghidra caller index).

The export was made from the saved Ghidra project using read-only/no-analysis mode. It includes all 326 raw instructions and pseudocode for `process_one_work` (`0xffffff800825397c..0xffffff8008253ea3`) and all six instructions plus pseudocode for `wq_worker_last_func` (`0xffffff800824e1a0..0xffffff800824e1b7`). The recorded incoming references are five for `process_one_work` (four call sites and one data reference) and one data reference to the accessor entry. These are entry references, not a complete outgoing xref inventory.

## Factory instructions and verified branch

In `process_one_work`, `x20` is the worker base: earlier accesses establish `current_func` at `worker+0x18` (`ldr x9,[x20,#0x18]`) and `current_work` at `worker+0x8`. After the callback, lock reacquisition, optional CPU-intensive flag clear, and its conditional branch, the common completion path is:

```text
0xffffff8008253d9c  ldr x9,[x20,#0x18]   ; current_func
0xffffff8008253da0  ldr x8,[x20,#0x8]    ; current_work
0xffffff8008253da4  str x9,[x20,#0x88]   ; worker.last_func = current_func
...
0xffffff8008253dbc  stp xzr,xzr,[x20]    ; list/entry cleanup
```

The saved decompiler output then clears the worker's `current_func`, `current_pwq`, and `current_work` members after the stored value is captured. The separate KALLSYMS function at `0xffffff800824e1a0` calls `kthread_data` at `0xffffff8008257768`, then executes `ldr x0,[x0,#0x88]`, returning that worker member. Factory `psi_task_change` also compares the accessor result against the `psi_avgs_work` callback when deciding whether to suppress a wake-clock update; see `psi-task-change-stock-export-20261212.txt` and `psi-task-change-image-source-review-20261212.md`. This confirms the producer, accessor, and scheduler-facing use are connected at the source-semantic level.

## Active source comparison and correction

Before this correction, active `kernel/workqueue_internal.h` ended `struct worker` at `rescue_wq`; it had no `last_func`, declaration, or accessor. Active `kernel/workqueue.c::process_one_work()` cleared `current_func` without first saving it.

The active structure layout independently supports the Image offset. With the existing AArch64 member types and `WORKER_DESC_LEN=24` (`include/linux/workqueue.h`), the initial fields place `current_work` at `+0x8`, `current_func` at `+0x18`; the tail places `rescue_wq` at `+0x80` and the appended function pointer at `+0x88`. This is source-layout arithmetic, not compiler/DWARF proof. The same field and placement, accessor declaration/body, and assignment point are present in the available BL8000 pseudo-source `sources/bl8000-linux-4.19/kernel/workqueue_internal.h` and `kernel/workqueue.c`; this donor was corroboration only, with the factory Image supplying the concrete address/offset/ordering evidence.

Restored in active source:

- `kernel/workqueue_internal.h`: append `work_func_t last_func` and declare `wq_worker_last_func()`.
- `kernel/workqueue.c`: implement the accessor as `kthread_data(task)->last_func`.
- `kernel/workqueue.c::process_one_work()`: assign `worker->last_func = worker->current_func` after the optional CPU-intensive clear and before releasing/clearing the current work.

Relevant resulting source locations: `kernel/workqueue_internal.h:57-58,75-77`; `kernel/workqueue.c:912-924,2196-2207`.

## Limits

This proves the bounded member/accessor/producer slice against the captured factory Image. It does not prove complete function parity, initialization semantics before a worker executes its first work item, compiled structure offsets for a future build, or any runtime path on attempt #103. No build, test, config generation, device action, boot, or flash was performed. PSI checklist row 942 remains Partial.
