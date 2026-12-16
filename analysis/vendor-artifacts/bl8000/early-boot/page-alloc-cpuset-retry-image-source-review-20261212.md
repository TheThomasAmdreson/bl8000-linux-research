# Factory allocator cpuset retry gate

## Artifact identity and evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory function: `__alloc_pages_nodemask`, `0xffffff800839815c`; its slowpath
is inlined. The checked branch is in saved pseudocode at
`page-alloc-nodemask-stock-pseudocode-20261212.c` around the exit from the
retry-watermark scan and in the matching raw listing. Factory target lookup
`page-alloc-cpuset-oom-helper-targets-stock-20261212.txt` resolves
`0xffffff80083094c8` to `cpuset_nodemask_valid_mems_allowed`.

## Branch checked

After all eligible zones fail the reclaimability/watermark test, the Image
checks the cpuset enable state and whether the allocation context has a
nodemask. With both conditions true, it calls
`cpuset_nodemask_valid_mems_allowed()`:

* If the helper returns false, the Image clears the allocation nodemask and
  jumps back to the retry setup. This allows the retry to use the current
  cpuset's allowed-memory mask instead of retaining a now-invalid restriction.
* Otherwise, if cpusets are enabled, the Image compares the current task's
  `mems_allowed_seq` with the cookie captured for this allocation. A mismatch
  returns to retry setup before OOM handling.
* If neither condition requests a retry, control continues into the following
  OOM decision; that branch remains a separate open item.

The saved pseudocode shows the check/call/clear branch at
`0xffffff8008398dc0–0xffffff8008398dcc`, with call target
`0xffffff80083094c8`; the sequence-cookie check follows at
`0xffffff8008398dd0–0xffffff8008398ddc`. A false helper result branches to
`0xffffff8008399048`, the retry-setup path. The exact helper target is a
factory KALLSYMS identity, not an inferred donor symbol.

## Active-source comparison

The branch matches active `check_retry_cpuset()` in
`mm/page_alloc.c:4112–4141`: when cpusets are enabled and a nonnull nodemask
is no longer valid for current allowed memory, clear it and request a retry;
otherwise retry when `read_mems_allowed_retry(cpuset_mems_cookie)` detects a
concurrent update. No source correction was indicated.

## Limits and next step

This compares the callsite predicates, invalid-nodemask reset, sequence-cookie
retry, and ordering before OOM. It does not compare the body of
`cpuset_nodemask_valid_mems_allowed()`, establish any runtime cpuset state, or
close the OOM/no-fail path. The boot-critical allocator row remains Partial.
No build, test, config generation, device access, boot, flash, or #103 runtime
attribution was used.

Next follow the remaining Image OOM arbitration path after this cpuset gate.
