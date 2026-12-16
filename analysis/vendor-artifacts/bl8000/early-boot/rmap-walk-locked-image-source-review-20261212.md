# Factory `rmap_walk_locked()` Image/source review — 2026-12-12

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `rmap_walk_locked` to `0xffffff80083dd8e0`; its
16-instruction body spans `0xffffff80083dd8e0..0xffffff80083dd91f`. A single
Ghidra 12.2 read-only/no-analysis export from the saved project produced
`rmap-walk-locked-ghidra-export-20261212.{json,s,c}` and
`rmap-walk-locked-ghidra-xrefs-20261212.tsv` (one code ref, one data ref).
The code caller is at `0xffffff80083f2b6c`. Active `mm/rmap.c` SHA-256 is
`f2c28d35b7b1ff48ff9e85a863f558e90521dbef7ff3c82def02445fcf98e993`;
`include/linux/page-flags.h` SHA-256 is
`47faf46ed24ee90765327f8f5612a5b4ad2cc1e539bc47ee3d1a32fb4f378485`.
Captured factory config has `CONFIG_KSM` unset.

## Checked branch

The Image canonicalizes a compound-tail page, tests its anon mapping flag,
then calls `rmap_walk_file(page, rwc, true)` when clear or
`rmap_walk_anon(page, rwc, true)` when set. This matches active
`mm/rmap.c:1928–1936`. `PageKsm` is false with captured `CONFIG_KSM=n`, so the
source `VM_BUG_ON_PAGE(PageKsm(page), page)` does not add a runtime branch in
this factory configuration. The final `true` argument confirms that this
wrapper assumes the caller already holds the appropriate rmap lock and passes
that fact through to either walker.

No confirmed source discrepancy was found; no source patch was made.

## Limits

This closes only the locked dispatcher. It does not establish lock ownership
at the caller, runtime page type, KSM-enabled behavior, all callers, or complete
anon/file walker parity. The reverse-map and allocator/reclaim audit remain
open. No build, test, generated config, device action, boot or flash was
performed.
