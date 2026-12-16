# Factory PSI reporting helper recovery

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory symbol/entry: `psi_show`, `0xffffff800829963c`  
Body: `0xffffff800829963c..0xffffff80082997a3` (90 instructions)  
Saved read-only Ghidra export SHA-256: `aab1002ff0c114bd75023e78988fa8968a87fbef4c1fe2c9e8926f67ca1f5a02`

## Checked factory behavior

The focused saved-project export contains pseudocode, raw instructions, and
seven incoming refs. Factory `psi_show` returns `-EOPNOTSUPP` when the PSI
disabled key is active. Otherwise it locks `group->avgs_lock`, reads
`sched_clock()`, collects `PSI_AVGS` totals, updates averages if the current
time reached `avg_next_update`, stores the returned deadline, and unlocks.

It then prints one line for each state: SOME and FULL for I/O and memory, but
only SOME for CPU. State selection is `res * 2 + full`. Average values are
formatted as integer/fraction from fixed-point values (Image shifts by 11,
consistent with `FIXED_1=2048`); accumulated nanoseconds are converted to
microseconds by division by 1000. The output format is
`%s avg10=%lu.%02lu avg60=%lu.%02lu avg300=%lu.%02lu total=%llu\n`.

The average collector and update helper invoked here have separate factory
exports and source-recovery reports. No assertion is made that this reporting
path ran or that output was read at runtime.

## Source recovery

Restored `psi_show()` in active
`sources/linux-4.19.191-stock-reconstruction/kernel/sched/psi.c`; added the
`linux/seq_file.h` include. The locking, time/collector/update order, state
loop, fixed-point formatting, and total conversion correspond to the Image
pseudocode and instructions. Active psi.c SHA-256:
`827e283ecb125be69d195f5755df41d1a535aef8ed9da43615ee2a12dead3fd6`.

The seq-file wrappers, proc/sysfs registration, trigger file operations,
callers and Kbuild closure remain open. PSI row 942 and the broader boot audit
remain Partial. No build, test, config generation, device run, boot or flash
was performed.
