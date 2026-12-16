# Factory `migrate_pages()` retry and accounting shell — Image/source review (2026-12-12)

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves VA `0xffffff80083f3a68` (Image offset `0x373a68`)
to `migrate_pages`; the saved Ghidra body ends at
`0xffffff80083f445f`. The six arguments match the active prototype:
source list, new-page callback, free-page callback, callback-private data,
migration mode, and migration reason. The direct caller in
`compact_zone()` at `0xffffff80083c805c` passes the migrate-page list,
compaction callbacks, `cc`, `cc->mode`, and reason value zero (`MR_COMPACTION`).

One Ghidra 12.2 `-readOnly -noanalysis` pass against the saved BL8000 project
exported the function pseudocode/raw instructions and incoming refs:
`migrate-pages-stock-export-20261212.txt`, SHA-256
`88ce27cf44dbb5f5c5bc00665e8314a838c09ae7896c1129dfa716b01b4552a8`;
`migrate-pages-stock-xrefs-20261212.tsv`, SHA-256
`0e6fcb2f8a71ad20f4a1dd4650a585ce50f26e829d18d22a20016e2c8d32500c`.
Ghidra reports incoming calls from `compact_zone()` at `0xffffff80083c805c`,
`migrate_pages()`'s other caller at `0xffffff800839beec`, another caller at
`0xffffff80083cba30`, and one data ref without a containing function.

## Compared source slice

Compared the factory outer retry/result state machine and exit tail against
active `mm/migrate.c:1391–1471`, with `include/linux/migrate_mode.h` and
`include/linux/migrate.h` for enum values. The factory has `CONFIG_MIGRATION=y`
and `CONFIG_TRANSPARENT_HUGEPAGE=n`; the caller-selected compaction mode is
`MIGRATE_ASYNC` in the previously reviewed direct-allocation caller. The
function still accepts other modes; this comparison does not imply they ran.

* The factory saves whether `PF_SWAPWRITE` was already present, sets it only
  when absent, and restores it only when this invocation set it, matching the
  active prologue/epilogue.
* The outer pass counter is bounded at ten attempts and repeats only while the
  per-pass retry count is nonzero. Each pass safely traverses the migration
  list, calls the allocation callback with the page and private `cc`, and
  enters the per-page move path. This agrees with `for (pass = 0; pass < 10
  && retry; pass++)` and `list_for_each_entry_safe()`.
* Factory result handling distinguishes allocation failure (`-ENOMEM`,
  immediate exit), retryable contention (`-EAGAIN`, retained for another
  pass), success, and permanent page failure. The success/failure/retry
  counters feed the same final failed-page return calculation as active
  source. Factory logic includes the Image's THP split/retry sub-branch; the
  captured config disables THP, so that branch is not part of this selected
  config path.
* The exit path updates `PGMIGRATE_SUCCESS` / `PGMIGRATE_FAIL` only for
  nonzero counts, emits the migration trace with success, failure, mode and
  reason, restores `PF_SWAPWRITE` conditionally, and returns the failure
  count. This matches the active source ordering.

## Disposition and limits

The retry/accounting shell matches active source at bounded semantic scope;
no confirmed discrepancy or patch was found. The export shows an inlined
ordinary-page unmap/move path and callback dispatch. Their internal algorithms,
callback target bodies (`compaction_alloc()` / `compaction_free()`), exact
page-state outcomes and the separate caller modes remain open. No migration
success or allocator result is inferred. Static only; no config generation,
build, test, or device operation.
