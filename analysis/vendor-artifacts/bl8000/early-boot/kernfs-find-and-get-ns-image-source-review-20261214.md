# Factory `kernfs_find_and_get_ns()` — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS symbol: `kernfs_find_and_get_ns`, VA
`0xffffff80084aebd8`, body range `0xffffff80084aebd8–0xffffff80084aec5b`.
The symbol identity is supported by the retained KALLSYMS nearest-symbol
lookup in `kernfs-link-node-helper-targets-20261213.txt`.  
Active source: `fs/kernfs/dir.c`, SHA-256
`eb3ae871f12d548528ce735d9a16a24c553f9f928bf281a198aa5f51e12b7549`;
`include/linux/kernfs.h`, SHA-256
`5db0ef372452de93c6fb288615ba4e69888245482ce1b139afe3fd190bf521ee`.

## Saved factory evidence

One focused Ghidra 12.2 DEV `-readOnly -noanalysis` export from the saved
`vendor-4.19.Image` project contains the helper's 33 raw AArch64 instructions,
pseudocode and 18 incoming references in
`kernfs-find-and-get-ns-image-evidence-20261214.json`. One direct incoming
reference is `sysfs_unmerge_group()` at `0xffffff80084b3b3c`. Static references
do not establish runtime execution.

The three direct callees used by this wrapper (`kernfs_find_ns()`,
`kernfs_remove_by_name_ns()` and `kernfs_put()`) are reviewed in the batched
report `kernfs-unmerge-kernfs-helper-image-source-review-20261214.md`.

## Bounded branch comparison

Factory code takes the global kernfs mutex, calls the internal lookup target
`0xffffff80084aec60` with the supplied parent/name/namespace, and if a node is
returned checks its count. A nonzero count takes the atomic increment target
`0xffffff800864dfb8`; a zero count enters the warning/BRK sequence. Ghidra's
function body ends at the BRK (`0xffffff80084aec58`), so the return branch is
not present in that function's instruction list. A focused instruction-range
query confirms the saved Ghidra listing ends at BRK; independently, the exact
raw Image word immediately afterward at `0xffffff80084aec5c` decodes to a
branch back to `0xffffff80084aec20`, the atomic-increment setup. The entry-byte
mapping check and branch decode are retained in
`kernfs-find-get-post-brk-image-bytes-20261214.txt`. The resulting factory
control flow matches the active `WARN_ON()` followed by `atomic_inc()`; the
warning exception handler's runtime behavior is outside this review. Both
found and not-found paths then unlock and return the lookup result. In
`fs/kernfs/dir.c:903–915`, active source performs `mutex_lock(&kernfs_mutex)`,
`kernfs_find_ns(parent, name, ns)`, `kernfs_get(kn)`, unlock, and return.
Active `kernfs_get()` at `dir.c:491–498` is NULL-safe, warns on a zero count,
then increments. The `kernfs_find_and_get()` wrapper in
`include/linux/kernfs.h:489–495` forwards the name and NULL namespace, matching
the call from `sysfs_unmerge_group()`.

At this scope, lock/call/unlock ordering, return behavior, NULL handling and
the reference-count warning/increment branch match active source; no source
patch is supported. This does not close `kernfs_find_ns()`, atomic helper,
warning-handler, or final `kernfs_put()` internals, and does not prove a
particular group lookup succeeds at runtime. No #103 evidence was used. No
build, test, config generation, device access, boot, or flash was performed.
