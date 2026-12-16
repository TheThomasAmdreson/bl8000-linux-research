# Factory `page_vma_mapped_walk()` PTE lookup — 2026-12-12

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `page_vma_mapped_walk` at VA
`0xffffff80083db348` (Image offset `0x3db348`). The saved Ghidra 12.2 project
was opened read-only with analysis disabled. The function, its instructions
and pseudocode are in `page-vma-mapped-walk-ghidra-export-20261212.txt`;
incoming references are in `page-vma-mapped-walk-ghidra-xrefs-20261212.txt`.
The export contains 93 instructions over `0xffffff80083db348–0xffffff80083db4bb`.

The comparison uses the captured factory config
`diagnostics/android-stock-boot-20261130/kernel-config.txt`, SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
It selects 4 KiB pages, 39-bit VA and 3 page-table levels; Transparent
Hugepages and HUGETLBFS are disabled. The active source compared is
`mm/page_vma_mapped.c`, SHA-256
`918d91935eb1da217d1a12e5cddd7d21b108c589f7664d4d607f1a5a346811f1`.

## Checked path

| Factory Image evidence | Active-source correspondence | Result |
|---|---|---|
| Entry checks the saved `pmd`/`pte` fields and goes to cleanup when a prior mapping walk has state to release. | `mm/page_vma_mapped.c:147–152`, then `:218–221`. With THP and HugeTLB unavailable, a PTE already set reaches `not_found()`; no huge-page PTE iteration is selected. | Same termination behavior for this factory config. |
| Reads the page-table root through `vma->vm_mm`, indexes it from `address`, validates the PGD entry, then derives and validates the next-level table and stores the PTE-table pointer. | `:140–177`, `arch/arm64/include/asm/pgtable.h` page-table offsets, and 3-level folded `p4d`/`pud` definitions. | The raw shifts and address masks match the 4 KiB/39-bit path; absent/non-present entries return false. |
| Builds the PTE address from the table descriptor and address index. Depending on `PVMW_MIGRATION`, rejects a non-present ordinary PTE or requires a non-present swap/migration encoding before proceeding. | `:16–52` (`map_pte()`) and `:81–109` (`check_pte()`). | The normal and migration branches agree. `DEVICE_PRIVATE` is unavailable on this ARM64 configuration: `ARCH_HAS_HMM` in this tree is restricted to x86_64/PPC64, so the active source's device-private special case compiles to the false stub. |
| Derives the PTE lock pointer, calls `_raw_spin_lock`, validates the PTE PFN (or migration PFN) against the page PFN, returns true on a match, and unlocks through cleanup on a miss. | `:49–52`, `:81–111`, `not_found()` at `:10–14`, and `page_vma_mapped_walk_done()` in `include/linux/rmap.h:215–222`. `hpage_nr_pages()` is 1 with THP disabled. | Matches the ordinary single-page PTE lookup and lock lifetime. |

The saved Ghidra pseudocode has generic names and inferred types; decisions
above use the raw instruction branches and factory config. KALLSYMS identity is
corroborated by `try-to-unmap-one-stock-kallsyms-targets-20261212.txt`, which
resolves this entry and the two callback callsites. No source discrepancy or
patch was indicated.

## Limits and next step

This closes only the selected ordinary PTE lookup path used by the direct
reclaim callback. It does not cover unsupported THP/HugeTLB paths, every
`PVMW_SYNC`/migration caller combination, the reverse-map VMA iteration in
`rmap_walk()`, TLB flush behavior, runtime page-table state, or compiled-object
parity. Continue with the factory `rmap_walk()` edge used by
`try_to_unmap()`; keep the allocator/reclaim checklist Partial. Static audit
only: no build, test, config generation, device operation, boot or flash.

## Follow-up — dispatcher closure (2026-12-12)

The previously open unlocked `rmap_walk()` page-type dispatch is now reviewed
in `rmap-walk-dispatch-image-source-review-20261212.md`. For captured
`CONFIG_KSM=n`, its Image compound-page normalization and anon/file dispatch
match active source at bounded scope. This supersedes only the dispatcher gap
above; locked traversal, other reverse-map branches and allocator closure
remain open.

## Follow-up — ordinary anon/file iteration (2026-12-12)

The saved anon/file walker bodies have now also been compared through their
ordinary NULL-target loops. Anon-vma and mapping locks, interval-tree bounds
and iteration, callback filtering/stop rules, and unlock paths match active
source under the captured config. See
`rmap-walk-anon-file-ordinary-iteration-image-source-review-20261212.md`.
All-VMA traversal remains bounded to these two helper bodies and the reviewed
config; other callers and overall allocator/reclaim parity remain open.
