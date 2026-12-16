# Factory allocator `__remove_mapping()` — Image/source review

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory function: `__remove_mapping`, VA `0xffffff80083aa9a4`, Image offset
`0x32a9a4`; selected caller `shrink_page_list()` at
`0xffffff80083ab810`.  
Active source: `mm/vmscan.c:878–967`, SHA-256
`00f1dbde5a98fbcb40c567f611ce40b28e678306af8872f9d892a06a20d4bb13`.

## Evidence and caller inputs

The existing saved Ghidra 12.2 project was queried once with
`analyzeHeadless -readOnly -noanalysis`; the Image was not re-imported or
reanalyzed and the project was not written. Export script:
`analysis/scripts/ExportGhidraFunction.java`. Raw instructions and pseudocode
are in `remove-mapping-ghidra-export-20261213.txt`, SHA-256
`ac1d12fa504db6a51bae3aeb06bd62a88cf1e23f35ca1bbdb6e3c92fcac9dc21`;
incoming references are in `remove-mapping-ghidra-xrefs-20261213.tsv`, SHA-256
`1e18dd3a1f9e0dc4705044ce75ab4ffc78694cbde95d4abfd00c98c63def3d1a`.
The reference manager records three incoming references: the allocator-path
call at `0xffffff80083ab810`, a second call at `0xffffff80083aa984`, and one
data reference without a containing function. The allocator-path caller is
covered below. The second call is `remove_mapping()` and is covered, along
with both of its callers, in
`remove-mapping-wrapper-and-callers-image-source-review-20261213.md`.

The remaining data reference is KALLSYMS metadata, not a behavioral caller.
Its source VA `0xffffff8009294e88` maps to Image offset `0x1214e88`, entry
9553 in the address table beginning at Image offset `0x1202400`. The adjacent
entry 9552 at `0xffffff8009294e80` contains `remove_mapping` at
`0xffffff80083aa970`; entry 9553 contains `__remove_mapping` at
`0xffffff80083aa9a4`. The saved extractor validates all 168,096 ordered
addresses against the compressed-name table and recomputes the KALLSYMS
marker offsets. Exact decoded identities and the local symbol neighborhood
are retained in `remove-mapping-kallsyms-address-table-check-20261213.txt`.
Thus all three recorded incoming references are accounted for as two direct
calls plus this symbol-address-table entry. This does not exclude computed or
unrecorded references.

At the selected caller, raw instructions set `x2=1` immediately before the
call, so `reclaimed=true`. Factory `shrink_page_list()` uses this result to
decide whether to put the page on its freed list or retain it. Exact Image
KALLSYMS identities for direct targets are retained in
`remove-mapping-kallsyms-lookup-20261213.txt`.

## Checked factory branches

| Factory Image behavior | Active source correspondence | Result |
|---|---|---|
| Assert the page is locked, call `page_mapping(page)`, and trap if it does not equal the supplied mapping. | `BUG_ON(!PageLocked(page))` and `BUG_ON(mapping != page_mapping(page))`, `mm/vmscan.c:884–885`. | Branch/order and exact `page_mapping` target match. |
| Lock `mapping->i_pages` with IRQ save; freeze the page refcount at 2 with the atomic cmpxchg helper. If it does not equal 2, unlock and return false. | `xa_lock_irqsave()` and `page_ref_freeze(page, refcount)` at `:887–918`. With the captured stock config's THP-disabled branch, `refcount=2`; the Image directly uses the 32-bit cmpxchg helper. | Match at bounded control-flow scope. |
| If `PageDirty` is set after freezing, release-store refcount 2, unlock and return false. | `PageDirty()` then `page_ref_unfreeze(page, refcount)` and `cannot_free`, `:920–923,964–966`. Factory MT6877 page-flag ordering puts `PG_dirty` at bit 3, matching the Image test. | Match. `CONFIG_DEBUG_PAGE_REF=n` in the captured stock config is consistent with the absence of page-ref trace calls; the config is not independently cryptographically bound to this Image. |
| For a swap-cache page, pass its private swap entry to `mem_cgroup_swapout()`, delete it from the swap cache, unlock the mapping, release the swap slot with `put_swap_page()`, and return true. | `PageSwapCache` and `PageSwapBacked` tests, then `mem_cgroup_swapout()`, `__delete_from_swap_cache()`, `xa_unlock_irqrestore()` and `put_swap_page()`, `:925–930`. The active flag definitions map the Image bit tests to `PageSwapBacked` bit 19 and `PG_swapcache`/`PageSwapCache` bit 10. | Exact helper targets and call order match. No swap-slot runtime state is inferred. |
| Otherwise load `mapping->a_ops->freepage`; when `reclaimed`, the page is file cache, and the mapping is not exiting, call `workingset_eviction()` to obtain a shadow. Remove the page from cache, unlock, then invoke a non-NULL freepage callback. | `page_is_file_cache`, `mapping_exiting`, `dax_mapping`, `workingset_eviction`, `__delete_from_page_cache` and optional `freepage(page)`, `:931–960`. The Image has `CONFIG_FS_DAX=n` in the captured config, so the active DAX guard compiles out; the remaining `mapping->flags` bit 4 is `AS_EXITING`. The mapping flag and a_ops offsets correspond to Image loads at mapping `+0x88` and `+0x80`, with `freepage` at a_ops `+0x50`. | Match for the captured configuration at bounded scope. Indirect callback target/result remain unknown. |

The Image's CFI slowpath precedes the optional indirect `freepage` call. The
factory callback is deliberately left unnamed because its pointer value is
mapping-specific.

## Result and limits

The selected allocator path through `__remove_mapping()` matches active
`mm/vmscan.c` in lock, reference-freeze, swap-cache deletion and file-cache
shadow/freepage ordering. The second direct call is reviewed separately as
the `remove_mapping()` wrapper, and the recorded data reference is resolved
to the factory KALLSYMS address table. Lower helper internals not covered by
their own reports, runtime page flags, refcount success, swap state,
freepage callback identity/result and compiler object-layout parity remain
outside these bounded reviews. The captured
config's matching kernel banner is useful provenance but is not a
cryptographic Image-to-config binding. Static only; no build, test, generated
config, device action, boot or flash.
