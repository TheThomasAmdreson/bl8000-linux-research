# Factory `isolate_freepages_range()` strict isolation — Image/source review

## Identity and evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
KALLSYMS identifies `isolate_freepages_range` at `0xffffff80083c5638`
(Image offset `0x345638`) and `isolate_freepages_block` at
`0xffffff80083c57d8`. The callsite listing is
`isolate-freepages-range-stock-callsite-20261213.txt`, SHA-256
`22a9c34ab583926970ca29dbe3a37f23f33b1d8d303eed7e737e61dbb1c37270`.
It was decoded from the authenticated Image bytes with the AArch64 LLVM
disassembler and rebased to the KALLSYMS Image address. The callee's saved
Ghidra 12.2 raw/pseudocode export is
`isolate-freepages-block-stock-export-20261212.txt`, SHA-256
`7800005048822d1dbdfc80aaf4b515bedbd2887ee1ee23d03752d96ffea8951c`;
its entry-xref export is
`isolate-freepages-block-stock-xrefs-20261212.tsv`, SHA-256
`bc7020c83c0162de87415dbdbfa9695a03efd29db7659d2066633aebb925ab2d`.

## Checked branch

At factory call `0xffffff80083c5714`, `isolate_freepages_range()` passes the
compact-control pointer, a local start-PFN cursor, the pageblock-limited end
PFN, its temporary freelist, and `strict = 1` (`w4 = 1`) to
`isolate_freepages_block()`. This is the strict range/CMA caller, distinct from
`compaction_alloc()`'s previously reviewed `strict = 0` path.

The caller first validates the PFN-to-page range, invokes the strict helper,
and breaks if it returns zero. It then maps any pages on its temporary list.
If the outer scan did not reach `end_pfn`, it releases that list and returns
zero; otherwise it returns the first PFN after the isolated range. In the
callee, strict mode stops at invalid PFNs, compound/non-buddy pages, a failed
lock/recheck, or another incomplete block; if the cursor is short of the
requested end, the helper reports zero even if it isolated pages earlier in
the block. The caller's zero-result path therefore performs the cleanup and
failure return expected by active `mm/compaction.c::isolate_freepages_range()`
and `isolate_freepages_block()` (source lines 433–660). The compared loop,
strict argument, short-range test, map, release, and return ordering match.

## Disposition and limits

No Image/source discrepancy was confirmed; no source patch is indicated. This
closes the selected strict caller/helper result and rollback path at bounded
semantic scope. It does not establish runtime PFN validity, buddy state, lock
success, CMA availability, or allocation success, and it does not close the
allocator/reclaim chain. The saved Ghidra project was not re-exported: the
installed local Ghidra is 12.1.4 and rejected the saved project as created by a
newer version. The previously saved Ghidra callee export was reused; only the
missing caller instructions were decoded from the Image. No build, test,
configuration generation, device operation, boot, or flash was performed.
