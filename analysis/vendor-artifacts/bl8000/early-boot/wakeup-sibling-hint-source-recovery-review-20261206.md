# Factory wakeup sibling-count hint recovery

Date: 2026-12-06  
Authority: factory `vendor-4.19.Image` (SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`).  
Comparison sources: local BL8000 4.19 candidate and Xiaomi Ruby, corroborative
only.

## Factory evidence

- `try_to_wake_up` entry: `0xffffff8008264370`, Image file offset `0x1e4370`.
  The Image pseudocode ABI is `(task, state, wake_flags,
  sibling_count_hint)`. At the scheduler-class indirect call the fourth input
  is forwarded as argument five after `(task, cpu, sd_flag, wake_flags)`.
  Pseudocode: `cpu-isolated-mask-callers-pseudocode-20261206.c`; raw function
  listing: `try-to-wake-up-image-disassembly-20261206.s`.
- `select_task_rq_fair` entry: `0xffffff8008275a78`. Its fifth argument
  participates in the wake-wide decision: when the hint is at least the
  per-CPU `sd_llc_size`, the affinity test is treated as wide and the affine
  preference is skipped. When the hint is smaller, Image continues with the
  waker/wakee flip-count comparison. The exact threshold branch is in
  `select-task-rq-fair-image-pseudocode-20261206.c` around lines 878-888;
  provider type propagation warns, so this is paired with caller register
  evidence below.
- `wake_up_q` call at `0xffffff8008264334` loads the queued wake count from
  `head+0x10` into `w3` and calls `try_to_wake_up(task, TASK_NORMAL, 0, count)`.
  Raw caller listing: `wake-up-q-image-disassembly-20261206.s`.
- `wake_up_process` and `wake_up_state` set `w3=1` at callsites
  `0xffffff8008267b5c` and `0xffffff8008267b78`. `default_wake_function`
  sets `w3=1` at `0xffffff800826929c`.
- `wake_up_new_task` calls its scheduler-class selector at
  `0xffffff800826829c` with five arguments; its fifth register `w4` is 1.
  This independently confirms the scheduler-class callback ABI and the
  ordinary single-task hint.

## Direct call census

The reproducible scanner `analysis/scripts/find_aarch64_direct_callers.py`
decodes the factory KALLSYMS table, scans aligned ARM64 instruction words
before the table, and records direct `BL` encodings targeting the exact
`try_to_wake_up` offset. It finds 106 direct-call candidates assigned to 87
nearest `t/T` text-symbol owners. The complete bounded census is
`try-to-wake-up-direct-bl-candidates-20261206.txt` (Image SHA recorded inside).
The word decoder proves each candidate has the exact ARM64 `BL` target bits;
the scan also covers pre-KALLSYMS data, so candidates are retained as such
until individually instruction-boundary checked. Representative scheduler
callsites above were confirmed with LLVM's AArch64 disassembler. This local
census replaces the broad REA caller request that timed out after 450 seconds;
it does not claim Ghidra relationship completeness.

## Source recovery applied

In active `sources/linux-4.19.191-stock-reconstruction`:

- Extended `try_to_wake_up` and `sched_class.select_task_rq` with
  `sibling_count_hint` and forwarded it to the class selector.
- `wake_up_q` now passes `head->count`; ordinary wake wrappers, new-task and
  exec placement pass 1. This follows the observed Image callsites.
- Fair `wake_wide()` now accepts the hint and returns wide when it reaches
  `sd_llc_size`; `select_task_rq_fair()` forwards the value. RT, deadline and
  idle selector callbacks accept the ABI argument but do not use it.

Current SHA-256: `kernel/sched/core.c`
`6794d61cf87c17c3743a8ea55a98bfd98adfe215030fef595fbde59c8aa90af8`,
`sched.h` `ca4f375469dfb39c9be1591ac09f645b13416117cf6e84c941d10f76c5090c27`,
`fair.c` `488e88f8c2c343670335f34708f4c324427cb64e4ce9af082ad99c48d970bf61`,
`rt.c` `52c34c25a742bf2558dc78f299d93c40141d26fafae4848d68bd63825ade0cd3`,
`idle.c` `b415a5ab7ac608c0657913d5b5074bcd26d8cf9ba8d99953d9a56b25e00315a2`,
`deadline.c` `5cf9268697bde3a951383e0834a6d0f564ac5559857031bc99482c212479e4c0`.

## Remaining

This closes only the wake sibling-hint ABI slice. The active source still lacks
the factory isolated-mask destination gate in `try_to_wake_up`, full
`select_task_rq_fair`/EAS logic, and several UCLAMP/SchedTune/MediaTek caller
paths. Source edits have not been built or compiler-verified. No device action
or flashing was performed.
