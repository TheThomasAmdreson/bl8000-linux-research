# Factory direct-reclaim TLB flush path — 2026-12-12

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory config capture SHA-256: `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
Derived exact `autoconf.h` SHA-256: `905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb`.
The saved Ghidra 12.2 project was read-only with analysis disabled. The
KALLSYMS symbol `ptep_clear_flush` resolves to `0xffffff80083dbc7c`; Ghidra
body is `0xffffff80083dbc7c..0xffffff80083dbd1f` (41 instructions). The
export, including pseudocode, raw instructions and exact entry references, is
`ptep-clear-flush-ghidra-export-20261212.json`; readable sidecars are the
adjacent `.s`, `.c` and `-xrefs-*.tsv` files. Five incoming references were
recorded (four code references and one data reference); computed references
are outside Ghidra's direct-reference evidence.

## Selected caller branch

The direct-reclaim `shrink_page_list()` caller supplies `TTU_BATCH_FLUSH`
(`0x40`) to `try_to_unmap()`. In the factory `try_to_unmap_one` callback, the
ordinary PTE-unmap branch tests `should_defer_flush(mm, flags)` and otherwise
calls `ptep_clear_flush(vma, address, pte)`. The caller and bounded branch
comparison are recorded in `page-alloc-try-to-unmap-one-image-source-review-20261212.md`.

In this ARM64 tree, `CONFIG_ARCH_WANT_BATCHED_UNMAP_TLB_FLUSH` is selected by
`arch/x86/Kconfig` only. It is absent from both ARM64 Kconfig selection and
the factory derived `autoconf.h`. Therefore the `#else` implementation in
`mm/rmap.c` is compiled: `should_defer_flush()` returns false and
`set_tlb_ubc_flush_pending()` is empty. The passed `TTU_BATCH_FLUSH` bit does
not create deferred batching in this factory ARM64 configuration; the
ordinary source branch calls `ptep_clear_flush()`.

## Image/source correspondence

| Factory Image observation | Active source | Result |
|---|---|---|
| `ptep_clear_flush` atomically clears the PTE using the exclusive monitor sequence, retains the old PTE value, and conditionally proceeds to the TLB operation based on the `mm` context and old PTE accessibility. | `mm/pgtable-generic.c:79–90`; ARM64 `pte_accessible` at `arch/arm64/include/asm/pgtable.h:121–122`; `ptep_get_and_clear` at `arch/arm64/include/asm/pgtable.h:651–656`. | Bounded flow matches: clear/get old entry, skip flush if no longer accessible, otherwise flush one page. The emitted exclusive sequence is consistent with the ARM64 atomic exchange; no object-level equivalence is claimed. |
| Address/ASID is formed for the user VA; Image executes the local-shareable last-level invalidation, conditionally performs the user-range counterpart, and completes with the matching barrier sequence. | `arch/arm64/include/asm/tlbflush.h:137–145` (`flush_tlb_page()` and its `__tlbi_user` condition/macros). | The observed target, ASID construction, TLBI family and completion ordering correspond to the ARM64 source path. Feature-dependent user-TLBI details are bounded to the captured config/Image branch. |
| Caller requested batch flush (`0x40`), but the selected callback reaches the immediate clear-and-flush branch under the factory ARM64 configuration. | `mm/rmap.c:574–681` (batch helpers under the config guard), `:1491–1507` (defer decision and immediate branch); `arch/x86/Kconfig:84` (the sole architecture select in this tree). | The source config guard makes `should_defer_flush()` false for factory ARM64. This is a static compile-time disposition, not a claim about a particular runtime page being accessible or about a flush occurring on a historical boot. |

## Conclusion and limits

The factory Image implements the direct ARM64 page invalidation used by the
immediate `try_to_unmap_one()` branch, and the active generic/ARM64 source
describes the same bounded behavior. The `TTU_BATCH_FLUSH` flag is present at
the reclaim caller, but batched TLB deferral is not selected by the captured
factory ARM64 config. No source correction is indicated. The flush remains
conditional on PTE accessibility; this review does not establish a runtime
PTE, remote-CPU state, execution result, all other flush call paths, or
compiled-object parity. It does not close full reclaim or allocator accounting.
No build, test, config generation, device operation, boot or flash was done.
