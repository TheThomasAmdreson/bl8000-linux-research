# Factory `move_freepages_block()` / pageblock cmpxchg review — 2026-12-12

## Evidence identity

- Factory Image: `vendor-4.19.Image`
- SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Ghidra VA base: `0xffffff8008080000`
- Reviewed body: VA `0xffffff8008396e94..0xffffff8008397077`, Image offset `0x316e94..0x317077`.
- Related atomic helper: KALLSYMS `__ll_sc___cmpxchg_case_mb_8`, VA `0xffffff800864eba8`, Image offset `0x5ceba8`.
- Saved evidence: `allocator-pageblock-helper-stock-export-20261212.txt`, `move-freepages-block-stock-xrefs-20261212.tsv`, `pageblock-cmpxchg-stock-xrefs-20261212.tsv`, and `allocator-list-and-pageblock-atomic-kallsyms-lookup-20261212.txt`.

## Function identification and checked path

The Ghidra export labels the first body `FUN_ffffff8008396e94`; no independent
KALLSYMS name was found for that entry. Its incoming references include the
factory allocator fallback and PCP paths already attributed to
`move_freepages_block()`. The body combines the pageblock wrapper and an
inlined page scan, so the address-to-name association is strong from its
callers and behavior but is not a direct symbol-table match.

The checked path begins with the zone's start PFN and span, rounds the input
page down to a pageblock boundary (`0x400` pages for this captured body),
clips the first page when the block starts before the zone, and returns zero
when the block end exceeds the zone. If the optional movable counter exists,
it is zeroed before scanning. The loop checks page validity; non-buddy pages
advance one page and contribute to the movable count when the encoded LRU or
movable-page condition is true. Buddy heads are moved between the order's
free lists, the cursor advances by `1 << order`, and the return count grows by
the same number of pages.

These branches match the active `move_freepages_block()` wrapper and its
inlined/composed `move_freepages()` body in `mm/page_alloc.c:2030-2106`:
pageblock alignment, zone-boundary clipping, optional count initialization,
valid-page stepping, buddy-order stepping, `list_move()`, and moved-page
accounting. The factory uses list validation helpers before unlink/link;
the active `list_move()` expansion supplies those operations. The source's
zone/node `VM_BUG_ON` checks are not present in the selected binary path; this
review does not infer a source mismatch from checks that may be compiled out
under the exact stock build configuration.

## Pageblock flag atomic

The helper at `0xffffff800864eba8` is identified by the BL8000 KALLSYMS lookup
as `__ll_sc___cmpxchg_case_mb_8`. Its raw instructions perform a 64-bit
`ldxr`, compare expected and observed values, retry `stlxr` on reservation
failure, execute `dmb ish` after a successful store, and return the observed
old value. This matches the 64-bit full-barrier LL/SC implementation generated
by `arch/arm64/include/asm/atomic_ll_sc.h:251-298`.

The active `set_pfnblock_flags_mask()` loop in `mm/page_alloc.c:442-470`
loads the bitmap word, uses `cmpxchg()` to replace only the requested mask,
and retries with the returned value on interference. The atomic primitive and
the caller's retry/update semantics agree. This closes the selected
pageblock-flag compare/exchange edge; it does not close all pageblock bitmap
addressing, allocator validation, or memory-ordering variants in the Image.

## Disposition and limits

No source change is indicated. This is a bounded static comparison of the
factory body and the active 4.19.191 source. It does not prove which pageblocks
were actually stolen at runtime, resolve all `struct page` field meanings
from this function alone, establish the exact config responsible for omitted
debug checks, or close the allocator slowpath/reclaim/OOM path. No build,
test, config generation, or device operation was performed.
