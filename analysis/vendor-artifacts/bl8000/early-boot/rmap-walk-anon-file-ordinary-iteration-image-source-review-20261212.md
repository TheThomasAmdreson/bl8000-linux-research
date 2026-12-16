# Factory ordinary anon/file reverse-map iteration Image/source review — 2026-12-12

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS entries: `rmap_walk_anon` at `0xffffff80083dd9cc` and
`rmap_walk_file` at `0xffffff80083ddc60`. Their combined saved Ghidra export
contains pseudocode and complete raw instruction bodies in
`rmap-walk-anon-file-ghidra-export-20261212.txt`; per-entry incoming refs are
`rmap-walk-anon-ghidra-xrefs-20261212.txt` and
`rmap-walk-file-ghidra-xrefs-20261212.txt`. Helper identities are listed in
`rmap-walk-anon-file-kallsyms-targets-20261212.txt`.

Captured factory config SHA-256:
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
Relevant options: `CONFIG_KSM=n`, `CONFIG_PREEMPT=y`,
`CONFIG_DEBUG_VM=n`, `CONFIG_TRANSPARENT_HUGEPAGE=n`. Active source hashes:
`mm/rmap.c` `f2c28d35b7b1ff48ff9e85a863f558e90521dbef7ff3c82def02445fcf98e993`;
`include/linux/preempt.h` `ac0be310195b207a4d10a383bc73a18c1cd0d03cfe962b5b6649eb0f2c2ffafa`;
`include/linux/page-flags.h`
`47faf46ed24ee90765327f8f5612a5b4ad2cc1e539bc47ee3d1a32fb4f378485`.

## Checked ordinary all-VMA branches

The following compares only the `target_vma == NULL` branch; the non-NULL
single-VMA shortcut is covered separately by
`rmap-walk-target-vma-image-source-review-20261212.md`.

### Anonymous pages — `rmap_walk_anon()`

The Image uses `page_anon_vma()` directly for a locked walk. For an unlocked
walk it calls the supplied `anon_lock` callback when present; otherwise it
gets `page_anon_vma()` and takes `down_read()` on that anon-vma. A missing
anon-vma returns without callbacks. It then derives the page-offset interval,
starts `anon_vma_interval_tree_iter_first()`, and iterates with
`anon_vma_interval_tree_iter_next()`. For each chain it computes the VMA
address, calls `invalid_vma` and skips when true, calls `rmap_one` and stops
when false, then calls `done` and stops when true. The unlocked path releases
the read lock on its exit paths. This corresponds to active
`mm/rmap.c:1807–1851` and its interval-tree helpers.

### File pages — `rmap_walk_file()`

The Image obtains `page_mapping()` and returns when absent, takes the mapping
read lock only for an unlocked walk, and iterates the VMA interval tree from
`vma_interval_tree_iter_first()` through `vma_interval_tree_iter_next()` over
the page-offset interval. It uses the same invalid-VMA skip, `rmap_one`
false-stop, and `done` true-stop order as the active source, then releases the
read lock only if it acquired it. This corresponds to
`mm/rmap.c:1866–1914`. The `CONFIG_DEBUG_VM=n` factory configuration compiles
out the source `VM_BUG_ON_PAGE` assertions; `CONFIG_PREEMPT=y` makes
`cond_resched()` a no-op in these loops, consistent with the lack of an Image
call at those sites.

No confirmed source discrepancy was found; no source patch was made.

## Limits

This closes ordinary anon/file interval traversal semantics at bounded scope,
in addition to the separately checked target-VMA and dispatcher branches. It
does not prove runtime VMA membership, callback return values, lock state or
the exact caller reached. It does not close KSM-enabled, THP, HugeTLB or other
configurations, the deeper `page_vma_mapped_walk()` callback state, all reverse
map callers, or overall allocator/boot parity. No build, test, generated
config, device operation, boot or flash was performed.
