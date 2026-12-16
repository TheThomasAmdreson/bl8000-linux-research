# Factory PSI average update and decay helper recovery

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
`update_averages`: `0xffffff8008299a20..0xffffff8008299beb`  
Saved export SHA-256: `813578be0fd69816707809c6757d147bc504f253834842b382eb8a727242cf27`.

## Factory behavior recovered

The complete saved Ghidra pseudocode and raw instructions confirm:

- `avg_next_update` is read from group `+0x58`, and `avg_last_update` is written at `+0x50`.
- The fixed scheduling/averaging interval is `0x77729d00` ns (2 seconds). The byte global `psi_period` at `0xffffff8009d73240` only selects whether the interval contribution is enabled: nonzero selects 2 seconds; zero selects zero. This matches the earlier Image-specific `psi_init`/`group_init` review.
- Missed intervals are counted from `now - avg_next_update` using the fixed 2-second divisor when the selected interval is no greater than elapsed. The returned next deadline is `expires + (missed_periods + 1) * selected_interval`.
- The current sample window is `now - avg_last_update - missed_periods * selected_interval`; `avg_last_update` is advanced to `now`.
- For each of five pressure states, the newly accumulated total is the 32-bit delta of `group->total[PSI_AVGS][state] - group->avg_total[state]`, capped to the 32-bit sample window. The accepted sample is added to `avg_total`.
- If periods were missed, each average is first decayed toward zero using the three factory exponents `0x68d`, `0x7bd`, and `0x7f2` with the missed-period count. The current sample is converted to percent in 11-bit fixed point, then folded into each average with the Image's rounding behavior.

The helper calls at `0xffffff8008299acc`, `0xffffff8008299ae8`, and `0xffffff8008299b04` target `0xffffff800827097c`. A new read-only Ghidra export for that exact address has SHA-256 `c448cf0b4b52c8788b736c5f122dd7b6b5e16054b816a8c80a341fa1591445d7`, 27 raw instructions, pseudocode, and four incoming refs (three calls from this function and one data ref). Its exact pseudocode performs the 11-bit fixed-point exponentiation and `load * exp + active * (FIXED_1 - exp)` update, rounding when `load <= active`. The Ghidra project labels it `FUN_ffffff800827097c`; its precise factory symbol name is not established by this export. The source/API name `calc_load_n` is inferred from this behavior and the available BL8000 4.19 comparison, not asserted as a KALLSYMS match.

## Active source correction

Restored `calc_avgs()` and `update_averages()` in active `kernel/sched/psi.c`, preserving the fixed factory interval and marker semantics. The implementation uses the source `calc_load_n()` API shape used by the BL8000 reference. Active base 4.19 kept `calc_load_n()` private to `kernel/sched/loadavg.c`, unlike the BL8000 source API; because the Image has a separate call target for this four-argument helper, restored its external declaration in `include/linux/sched/loadavg.h` and removed `static` from its existing implementation. The helper body already present in active `kernel/sched/loadavg.c` is the standard rounded fixed-power/load update and matches the exported factory helper's pseudocode at the operation level. This avoids duplicating the math in PSI and restores the called interface.

Active source SHA-256: `kernel/sched/psi.c` `e66c3443269e3a4a4700e7bf18b7513974f63d82b73333459ec22be856b1e1b8`, `kernel/sched/loadavg.c` `2fd42b02e86128f91a206c67215fb17444ded4481bc08d4b07e0f89125792767`, `include/linux/sched/loadavg.h` `e63184976152769be406e482b32d7fd0682bcb0f5bb8c56524783bba66d40b7f`. No build was run. The available BL8000 donor supplies the `calc_load_n` API name and shape; the Image supplies the call boundary, arguments, and mathematical behavior.

## Limits

This closes only the bounded average-update/decay helper and its load-average helper interface. It does not complete PSI initialization, group creation, reporting/triggers, cgroup lifecycle, poll worker, all scheduler callers, or Kbuild. The factory enabled/disabled branch is static code only; no runtime PSI state or #103 result is inferred. No build, test, config generation, device action, boot, or flash was performed. Checklist row 942 remains Partial.
