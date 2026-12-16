# Factory page-migration helpers — Image/source review (2026-12-13)

> **Correction:** the original comparison below missed the factory page-flag
> numbering and bit-6 state transfer. Its statement that all three helpers
> had no discrepancy is superseded for `migrate_page_states()` by
> `factory-pageflags-migration-image-source-review-20261213.md`. The active
> source now contains the corresponding MT6877 flag-layout and workingset
> restoration; compiled layout remains unverified.

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved Ghidra 12.2 project was opened with `-readOnly -noanalysis`; one
pass exported three known function entries and each entry's direct incoming
references. No project analysis or persistent project edits were performed.

| Factory KALLSYMS symbol | VA | Image offset | Function body | Evidence |
|---|---:|---:|---|---|
| `migrate_page_move_mapping` | `0xffffff80083f2f40` | `0x372f40` | `0xffffff80083f2f40..0xffffff80083f338b` | export and xrefs below |
| `migrate_page_states` | `0xffffff80083f34cc` | `0x3734cc` | `0xffffff80083f34cc..0xffffff80083f3723` | export and xrefs below |
| `migrate_page_copy` | `0xffffff80083f3724` | `0x373724` | `0xffffff80083f3724..0xffffff80083f37f7` | export and xrefs below |

Combined pseudocode/raw export:
`migrate-page-helpers-stock-export-20261213.txt`, SHA-256
`77a56bf8a288b1fceecf6e5538d26ee100fb0d4dd11851bffc616875a6aee3e9`.
Direct-reference exports:

* `migrate-page-move-mapping-stock-xrefs-20261213.tsv`, SHA-256
  `191a218d5a9b43c22bda7785c80e35967a7cbb55e2d342c0c6abba433b5168f1`
  (10 references; includes `move_to_new_page()` at `0xffffff80083f4674`).
* `migrate-page-states-stock-xrefs-20261213.tsv`, SHA-256
  `18d9b128628766540a5b99b53c6da26b6d70b0cdc5bb453ca66899ac83b95357`
  (9 references; includes `migrate_page_copy()` at `0xffffff80083f37d4`).
* `migrate-page-copy-stock-xrefs-20261213.tsv`, SHA-256
  `80e25202e65150f138bcc8875d425626fb0978c53cf4447d3ae61c8a9e891e51`
  (9 references; includes `move_to_new_page()` at `0xffffff80083f4780`).

The active source ranges compared are `mm/migrate.c:437–579`
(`migrate_page_move_mapping()`), `671–728` (`migrate_page_states()`), and
`730–740` (`migrate_page_copy()`).

## Compared factory branches

* `migrate_page_move_mapping()` first adds the caller's extra reference count.
  Its no-mapping branch checks the expected page count, copies index and
  mapping, propagates SwapBacked, and returns success or `-EAGAIN`. Its mapped
  branch locks the address-space tree, looks up the page slot, checks the
  expected references and slot identity, freezes the old page refcount, and
  returns `-EAGAIN` after unlocking on failed gates. The async buffer path
  attempts the buffer locks before changing the mapping and unwinds the
  acquired locks/refcount on failure. The success path transfers index,
  mapping, cache reference, swap-backed/swap-cache/private data and dirty
  state, replaces mapping slots, unfreezes the old page, updates cross-zone
  counters, and reenables local IRQs. These branches correspond to the active
  helper's ordinary no-mapping and address-space paths.
* `migrate_page_states()` transfers the observed page-state flags, young/idle
  state and NUMA metadata operations; clears old-page swap-cache/private
  state and private index; closes writeback for the new page when indicated;
  then calls the ownership/memcg tail. This ordering matches the active
  function. The captured config has `CONFIG_KSM=n`, so the active source's KSM
  hook is a disabled branch for this comparison.
* `migrate_page_copy()` calls one page-copy routine with the old/new page
  descriptors and then calls `migrate_page_states()`. With captured
  `CONFIG_TRANSPARENT_HUGEPAGE=n` and `CONFIG_HUGETLBFS` unset, the active
  `copy_huge_page()` selection is not applicable; the remaining source branch
  is the ordinary high-page copy. The Image call target at
  `0xffffff800808bd88` is recorded as an address only here; this pass did not
  independently resolve that callee's KALLSYMS name.

The active source includes `ZONE_DEVICE` refcount terms behind its config
guard. The captured config text has no `CONFIG_ZONE_DEVICE` assignment; the
factory function's observed expected-count sequence is the non-device page
path. No runtime page type is inferred.

## Disposition and limits

No control-flow or state-transfer discrepancy was found in these three
factory helper bodies for the compared branches, so no source edit is
warranted. This closes only the reviewed helper bodies and the
`move_to_new_page()` direct edges into them. Other callers in the xref lists,
the enclosing `__unmap_and_move()` state machine, anon-vma/rmap/PTE handling,
and the larger allocator/reclaim chain remain separate scopes. Ghidra's
direct xrefs do not exclude computed references. Static only; no config
generation, build, test, or device operation.
