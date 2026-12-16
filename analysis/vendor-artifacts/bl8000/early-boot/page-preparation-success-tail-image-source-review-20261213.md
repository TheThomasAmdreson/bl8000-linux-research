# Factory page-preparation success tail — Image/source review (2026-12-13)

## Identity and retained evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS identifies `get_page_from_freelist()` at
`0xffffff8008399164`. Its retained Ghidra 12.2 read-only/no-analysis export
`get-page-from-freelist-stock-export-20261212.txt` contains pseudocode and the
complete raw listing (SHA-256
`ffa26bb171ea2c01b1c6e46be2c0db9e1554225c8e460ec8b9254b34c154fa83`). Its
incoming xrefs are in `get-page-from-freelist-stock-xrefs-20261212.tsv` (SHA-256
`8fcc31a49f7dec1145b45bcad756a1d1c3fd6763fd51f3f8a22ca17df28d2010`). The
export index records raw instructions, pseudocode, xrefs and target/table
lookup as present; no new Ghidra export was needed.

Active source `mm/page_alloc.c` SHA-256 at this review:
`e3a3ded1194df628380408709771276855b15f1937ef8ae05b402dc373a5d0e3`.
Captured factory config SHA-256:
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
The relationship of that archive config to every factory boot remains
unproven; this comparison is bounded to the captured config variant.

## Checked factory branch

The zone scan reaches `rmqueue()` and, for a non-NULL page, enters the success
tail at `0xffffff800839a114..0xffffff800839a194`; the tail returns the page at
`0xffffff800839a0f0..0xffffff800839a110`. The Image's inlined preparation
sequence resets page-private state and establishes the head refcount. Its
compound-page branch is selected only for nonzero order with the compound GFP
bit set; it initializes head/tail metadata and tail-page state before
continuing. The final index sentinel is selected from the allocator's
no-watermark allocation flag, otherwise the index is cleared.

The initialization gate reads factory static-key cells
`init_on_free` (`0xffffff800a1721e8`) and `init_on_alloc`
(`0xffffff800a1721e4`). The `free_pages_prezeroed()` condition suppresses
redundant allocation-time clearing; otherwise `__GFP_ZERO` or enabled
`init_on_alloc` reaches the per-page `clear_page()` call at
`0xffffff800839a2a8` → `0xffffff800808b71c`. The gate and page loop occupy the
branch around `0xffffff800839a120..0xffffff800839a2d4`. Static-key values at
runtime are not known.

## Active-source comparison

This is the compiler-expanded successful `prep_new_page()` path in active
`mm/page_alloc.c:1986–2020`, called from `get_page_from_freelist()` at
`mm/page_alloc.c:3438–3448`. The private reset/refcount initialization map to
`post_alloc_hook()` (`set_page_private`, `set_page_refcounted`). The captured
config disables `DEBUG_PAGEALLOC`, KASAN, page poisoning and page owner; those
hook paths are therefore absent in this config variant, while generic
`arch_alloc_page()` is an empty inline. `kernel_map_pages()` is a no-op without
`DEBUG_PAGEALLOC` (`include/linux/mm.h:2661–2681`), `kasan_alloc_pages()` is a
no-op without KASAN (`include/linux/kasan.h:43,94`), and the poison/owner
wrappers likewise compile to no-ops for the captured settings.

The factory zeroing gate matches `free_pages_prezeroed()` and
`want_init_on_alloc()` plus `kernel_init_free_pages()` at
`mm/page_alloc.c:1946–1950,1055–1064,1999–2005`; those static-key and clear-page
branches were separately reviewed in
`page-init-on-alloc-free-image-source-review-20261212.md`. Factory inlined
compound metadata matches `prep_compound_page()` at `mm/page_alloc.c:644–659`.
The final page-index sentinel matches `set_page_pfmemalloc()` /
`clear_page_pfmemalloc()` in `include/linux/mm.h:1259–1267`, with the
`ALLOC_NO_WATERMARKS` condition documented by active `prep_new_page()`.

No confirmed discrepancy was found and no source patch was made. This closes
the success-tail preparation sub-edge only. Captured-config provenance,
runtime static-key/allocator state, other configs, complete function/object
parity, and the broader allocator/reclaim/GIC row remain open. No build, test,
config generation, device access, boot or flash was performed.
