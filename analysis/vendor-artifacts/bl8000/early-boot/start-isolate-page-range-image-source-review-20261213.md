# Factory `start_isolate_page_range()` Image/source review — 2026-12-13

## Identity and evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS symbol: `start_isolate_page_range`, VA `0xffffff8008400758`.
- Function extent checked: `0xffffff8008400758..0xffffff80084009dc` (return), with alignment trap instructions at `0xffffff80084009e0` and `0xffffff80084009e4`.
- Raw AArch64 listing: `start-isolate-page-range-stock-disassembly-20261213.txt`, SHA-256 `0c86261a6b86309f27f4d6b3f32c83efb11cd40129c25f755381f06313508009`.
- KALLSYMS target lookup: `start-isolate-page-range-kallsyms-lookup-20261213.txt`.
- Active source: `sources/linux-4.19.191-stock-reconstruction/mm/page_isolation.c`, `set_migratetype_isolate()` and `start_isolate_page_range()` (lines 18–81 and 187–221 in the inspected tree).

## Compared control flow

The entry checks both PFN bounds against the pageblock mask and traps on either misalignment. It then walks `[start_pfn, end_pfn)` in `0x400`-PFN increments, asks `pfn_valid()`/online-page lookup for a page in each block, and skips blocks with no usable page. For a usable page, the factory body contains the isolation decision path corresponding to the active `set_migratetype_isolate()` helper: serialize with the zone lock, reject an already isolated pageblock, consult the memory-isolation notifier and immovable-page check, and only on success set `MIGRATE_ISOLATE`, increment isolate-pageblock accounting, move free pages and drain per-CPU pages after unlocking.

On success the range loop returns zero. On the first failed pageblock it records that PFN and rolls back only earlier pageblocks in the requested interval, stepping by the same `0x400`; offline/missing pages are skipped and the active `unset_migratetype_isolate()` helper restores the caller-provided migration type. The function then returns `-EBUSY`. This is consistent with the active source's `undo_pfn` boundary (the failed block itself is not included in rollback).

## Callee naming and limits

The KALLSYMS lookup resolves direct calls to `has_unmovable_pages()` (`0xffffff800839bbe0`), `move_freepages_block()` (`0xffffff8008396e94`), `__mod_zone_page_state()` (`0xffffff80083b816c`), and `pfn_valid()` (`0xffffff800822283c`). The isolation helper is inlined into this function, so there is no separate factory `set_migratetype_isolate()` symbol body to compare. Calls to `0xffffff8008396510` and `0xffffff80083965e8` resolve to pageblock flag accessors; the listing and active source together support the selected-pageblock-type checks and update, but do not by themselves establish every compiler-level field/lock invariant. No Ghidra pseudocode, complete xref export, or data-table export was needed for this bounded control-flow comparison; the raw listing and KALLSYMS identity were the missing evidence.

This verifies the ordinary function control flow against the active source, not compiled-object parity, all indirect references, all notifier implementations, runtime isolation success, or full allocator/reclaim closure. No source discrepancy was found and no source patch is indicated.
