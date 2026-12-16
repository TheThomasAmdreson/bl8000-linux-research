# Factory `mem_cgroup_soft_limit_reclaim()` Image/source review — 2026-12-12

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `mem_cgroup_soft_limit_reclaim` to
`0xffffff80083f83bc`, body `0xffffff80083f83bc..0xffffff80083f88ab` (316
instructions). A single saved-project Ghidra 12.2 read-only/no-analysis pass
exported the function, pseudocode, raw instructions and three entry refs:

- `mem-cgroup-soft-limit-reclaim-ghidra-export-20261212.json`
- `mem-cgroup-soft-limit-reclaim-ghidra-export-20261212.s`
- `mem-cgroup-soft-limit-reclaim-ghidra-export-20261212.c`
- `mem-cgroup-soft-limit-reclaim-ghidra-xrefs-20261212.tsv`

The two code refs are at `0xffffff80083ac8e0` and `0xffffff80083ae49c`;
the third is data. The first is inside the factory `do_try_to_free_pages()`
path from the allocator; the other is a separate caller. Active source hashes:
`mm/memcontrol.c` `8ee0adc2424901316c7d351559ed5c4504033bab721b89f2405244e889b104e5`;
`mm/vmscan.c` `00f1dbde5a98fbcb40c567f611ce40b28e678306af8872f9d892a06a20d4bb13`.
Factory config has `CONFIG_MEMCG=y`, `CONFIG_SWAP=y`, and `CONFIG_NUMA` unset.

## Checked branch and source correspondence

The factory body implements both the outer per-node soft-limit tree scan and
the inlined `mem_cgroup_soft_reclaim()` loop. Its observed branches match
active `mm/memcontrol.c:1517–1563, 2841–2922`:

1. Positive allocation order returns zero; a missing/empty node tree also
   returns zero.
2. Select the largest soft-limit-excess node, hold the CSS reference, and
   iterate its memcg hierarchy with `mem_cgroup_iter()`. Each victim is passed
   to `mem_cgroup_shrink_node()` (factory KALLSYMS name at
   `0xffffff80083acb04`), with scanned/reclaimed counts accumulated. The
   bounded no-progress hierarchy walk uses the same quarter-excess threshold
   and 100-loop guard as the source constants.
3. Under the per-node tree lock, remove the processed node, choose another
   largest node only if reclaim made no progress, recompute excess, reinsert
   only if still over limit, and release CSS references.
4. The outer no-progress walk permits the same three attempts encoded by
   source `loop > MEM_CGROUP_MAX_SOFT_LIMIT_RECLAIM_LOOPS` with the constant 2;
   any reclaimed pages terminate it. The Image uses an equivalent bounded
   counter branch.

The caller ordering is recorded in
`page-alloc-try-to-free-pages-image-source-review-20261212.md`; the adjacent
`shrink_node()`/memcg orchestration comparison is in
`page-alloc-shrink-node-image-source-review-20261212.md`. No confirmed source
discrepancy was found; no source patch was made.

## Limits and next edge

This closes the soft-limit reclaim wrapper and its inlined hierarchy walk at
bounded control/data-flow scope. It does not show that the Image runtime tree
was populated, that reclaim returned pages, or that all memcg iterator,
CSS-ref, red-black-tree and shrink callbacks have complete Image/source
parity. The allocator/GIC row remains Partial; remaining allocator slowpath,
accounting/trace callbacks and other boot-critical partial rows remain. No
build, test, generated config, device action, boot or flash was performed.
