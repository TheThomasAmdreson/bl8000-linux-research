# Factory `try_to_unmap_one()` page-table callback in direct reclaim

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS symbol:
`try_to_unmap_one$9160d612746f3d9b532093a874d92601` at VA
`0xffffff80083dd35c`, Image offset `0x35d35c`. Ghidra transient function
body ranges: `0xffffff80083dd35c..0xffffff80083dd87f` and
`0xffffff80083dd884..0xffffff80083dd88b`.  
Active source before the target-VMA restoration below: `mm/rmap.c`, SHA-256
`45b4166870b9835ccbc5075d7df1877f03539805572af7a4b7a3a0b6e3bb4941`.

## Evidence and route

The saved Ghidra 12.2 project was opened read-only/no-analysis. It had no
stored function at the KALLSYMS entry. In a bounded transient script pass,
the KALLSYMS-confirmed entry was defined in memory solely to decompile it;
Ghidra reported discarding changes to the read-only program. The saved
project was not modified. The pseudocode is
`try-to-unmap-one-entry-pseudocode-20261212.txt`; the 331 raw instructions
within the transient function body are in
`try-to-unmap-one-ghidra-raw-20261212.txt`. Exact refs to the callback thunk
and body are in `try-to-unmap-one-ghidra-xrefs-20261212.txt`; KALLSYMS-resolved
helpers are in `try-to-unmap-one-stock-kallsyms-targets-20261212.txt`.

Factory `try_to_unmap()` at `0xffffff80083dd244` stores the callback thunk
`0xffffff800925a430` into `rmap_walk_control.rmap_one`; the thunk jumps to
this exact KALLSYMS body. The allocator caller is factory `shrink_page_list()`
at `0xffffff80083ab218`. Its `ttu_flags=0` is augmented with
`TTU_BATCH_FLUSH=0x40`. The second `migrate_pages()` caller is outside this
allocator-specific result.

## Bounded source comparison for flags `0x40`

| Factory Image branch/data flow | Active source correspondence | Result for the direct-reclaim caller |
|---|---|---|
| Builds the mapped-page walk state from page, VMA and address; tests munlock, migration/device-page and split-PMD flags before proceeding. | `try_to_unmap_one()`, `mm/rmap.c:1336–1369`. | The allocator flags `0x40` select none of `TTU_MUNLOCK`, `TTU_MIGRATION`, or `TTU_SPLIT_HUGE_PMD`; source and Image continue to the ordinary walk. Other callers may select these branches. |
| Starts/ends the MMU-notifier invalidation range; loops over `page_vma_mapped_walk()`. A locked VMA is mlocked and reports failure unless ignored; a young PTE is cleared/notified and reports failure unless access is ignored. | `mm/rmap.c:1372–1417`, `:1482–1488`. | Matches branch order. For flags `0x40`, mlock and young-page checks are enabled. Their runtime outcomes depend on VMA/PTE state. |
| Handles huge-PMD sharing, deferred versus immediate TLB flush (`should_defer_flush` / `ptep_clear_flush`), transfers PTE dirty state to the page and updates RSS high-watermark. | `mm/rmap.c:1422–1514`. | The selected flag `0x40` reaches the decision, but factory ARM64 does not select `CONFIG_ARCH_WANT_BATCHED_UNMAP_TLB_FLUSH`; its compiled source implementation returns false, so this caller takes the immediate `ptep_clear_flush()` branch. The Image/source TLB primitive comparison is in `page-alloc-tlb-flush-image-source-review-20261212.md`. PTE accessibility and runtime execution remain unknown. |
| Prioritizes hardware-poison replacement, then unused-PTE discard, then migration-PTE handling; for ordinary anonymous pages checks swap-backed/cache consistency, discards clean lazyfree pages, restores/reclassifies dirty lazyfree pages, duplicates swap entries, checks architecture unmap, updates `mmlist` and anon/swap counters, and installs a soft-dirty-preserving swap PTE. | `mm/rmap.c:1516–1638`. | The factory pseudocode/raw branch order and accounting correspond at bounded scope. For flags `0x40`, migration-PTE handling is not selected. Exact page subtype and callback results remain runtime-dependent. |
| Ordinary file-backed pages decrement file RSS; discard removes reverse mapping and drops the page ref. The callback returns `ret` after notifier end. | `mm/rmap.c:1640–1663`. | Matches at bounded source-semantic scope. The decompiler output preserves the callback flow; Ghidra's inferred prototypes/types are not treated as source ABI facts. |

The factory pseudocode for its parent `try_to_unmap()` inferred a `void`
return, but its raw instructions and the `shrink_page_list()` callsite prove
the boolean result. The callback return here is used by `rmap_walk()` through
its control structure; no mismatch is inferred from that decompiler type.

## Result and limits

The factory callback's selected ordinary reclaim path matches active
`mm/rmap.c` at bounded static control-flow and accounting scope. No source
patch was indicated. This review does not close `page_vma_mapped_walk()`, the
full reverse-map traversal bodies, `try_to_unmap_flush()` execution, other
flag combinations, every compile-time branch, runtime PTE/page state, or
compiler/object parity. No build, test, generated config, device operation,
boot or flash was performed.
