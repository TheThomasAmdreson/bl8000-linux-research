# Factory `mem_cgroup_page_lruvec()` pagevec lookup — Image/source review

## Binary and saved evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory KALLSYMS identity: `mem_cgroup_page_lruvec` at
  `0xffffff80083f5cb0` (Image offset `0x375cb0`), body through
  `0xffffff80083f5cfb`. Its exact name is retained in
  `out-of-memory-helper-targets-stock-20261212.txt`.
- Read-only Ghidra export:
  `mem-cgroup-page-lruvec-ghidra-evidence-20261213.json`, SHA-256
  `28a2045b9427c2f896499d2710386ee93ef9662e39fa4b8aedd385040f1db124`.
  It contains 19 instructions, pseudocode and 34 incoming references; computed
  or unrecorded refs are not excluded.
- Active `mm/memcontrol.c` SHA-256:
  `8ee0adc2424901316c7d351559ed5c4504033bab721b89f2405244e889b104e5`.
  Factory config SHA-256:
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`;
  it has `CONFIG_MEMCG=y` and `CONFIG_NUMA` unset.

## Checked branch

The saved caller `FUN_ffffff80083a4fac` invokes this helper with the page and
the owning `pgdat` while draining the LRU pagevec, then passes its result to
the `__pagevec_lru_add_fn` callback. The factory body implements both source
branches:

1. If the memcg-disabled state is set, choose the node's root `pgdat->lruvec`.
2. Otherwise read the page's memcg pointer; use the global root memcg when it
   is null, select that memcg's per-node lruvec, then compare the lruvec's
   stored `pgdat` pointer with the caller's node. Update the pointer only when
   they differ.

The corresponding active logic is `mem_cgroup_page_lruvec()` in
`mm/memcontrol.c:1119–1150`: disabled memcg selects `&pgdat->lruvec`; enabled
memcg selects `page->mem_cgroup ?: root_mem_cgroup`, obtains the per-node
`lruvec`, and lazily refreshes `lruvec->pgdat`. The Image's offsets and branch
order match this behavior at bounded scope. Whether memcg is disabled at a
particular runtime moment is not determined by this static comparison. No
source discrepancy or patch was found.

## Limits and next step

This closes the lruvec selector called from the migration LRU pagevec path.
The captured single-node pagevec lock, `release_pages()` ordinary-page path
and pagevec reset were subsequently compared in
`migration-lru-pagevec-drain-release-pages-image-source-review-20261213.md`;
that report supersedes those parts of this earlier boundary. Lower list/stat
helpers, trace registration, and allocator/reclaim as a whole remain open. No
runtime memcg state or migration result is inferred. No build, test, config
generation, device action, boot, or flash was performed.
