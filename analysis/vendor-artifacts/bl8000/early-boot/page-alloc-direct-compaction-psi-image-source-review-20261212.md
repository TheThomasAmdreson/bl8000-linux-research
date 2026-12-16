# Factory direct compaction and PSI memstall wrappers

Date: 2026-12-12  
Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`

## Direct-compaction edge and function

Factory KALLSYMS resolves call target `0xffffff800839e014` (Image offset
`0x31e014`) to `__alloc_pages_direct_compact`. The selected caller is
`__alloc_pages_nodemask()` at `0xffffff800839815c`; its direct-compaction call
at `0xffffff800839867c` passes `(gfp_mask, order, alloc_flags, &ac, 2,
&compact_result)`. The preceding Image branches require direct reclaim, either
costly order (`order > 3`) or nonzero order with a non-MOVABLE migratetype, and
the negated `gfp_pfmemalloc_allowed()` condition. This agrees with active
`mm/page_alloc.c:4141–4150` and `INIT_COMPACT_PRIORITY`.

The saved Ghidra 12.2 project was opened using `analyzeHeadless` with
`-readOnly -noanalysis`; one function was exported. Body is 127 instructions
(`0xffffff800839e014–0xffffff800839e20f`) with three incoming Ghidra refs (two
direct calls from `__alloc_pages_nodemask`, one data ref). Exports:

- `page-alloc-direct-compact-stock-export-20261212.txt` — combined decompiler
  output and raw listing.
- `page-alloc-direct-compact-stock-disassembly-20261212.s` and
  `page-alloc-direct-compact-stock-pseudocode-20261212.c` — readable companions.
- `page-alloc-direct-compact-stock-xrefs-20261212.tsv` — incoming refs.
- `page-alloc-slowpath-call-target-lookup-20261212.txt` — exact caller target.

The Image's order-zero return, `try_to_compact_pages()` call, result storage,
`COMPACT_INACTIVE` threshold, stall event, follow-up `get_page_from_freelist`,
success path (`compact_blockskip_flush = false`,
`compaction_defer_reset(zone, order, true)`, success accounting), failure
accounting, and reschedule path map to active `mm/page_alloc.c:3578–3622` at
bounded semantic scope. Factory KALLSYMS also resolves
`0xffffff80083c6b14` to `try_to_compact_pages`, `0xffffff8008399164` to
`get_page_from_freelist`, and `0xffffff80083c5340` to
`compaction_defer_reset`; lookups are in
`page-alloc-direct-compact-callee-lookup-20261212.txt`.

## Confirmed PSI source gap and correction

The factory body calls `psi_memstall_enter()` at `0xffffff800839e05c` and
`psi_memstall_leave()` at `0xffffff800839e0a0` around the compaction work. The
factories' exact KALLSYMS names resolve those helpers to `0xffffff8008299350`
and `0xffffff80082993dc`. Their bodies are exported together in
`page-alloc-psi-memstall-stock-exports-20261212.txt`; each has 12 incoming
references, recorded in `psi-memstall-enter-stock-xrefs-20261212.tsv` and
`psi-memstall-leave-stock-xrefs-20261212.tsv`.

The factory helpers condition on the PSI-disabled key and nested `PF_MEMSTALL`
state, then set/clear `PF_MEMSTALL` (`0x01000000`) while updating PSI task
accounting under the runqueue lock. The direct-compaction body separately
sets/restores `PF_MEMALLOC` (`0x00000800`) through the existing no-reclaim
scope. Thus the PSI calls add scheduler pressure accounting; they do not
replace `memalloc_noreclaim_save/restore`.

The active reconstruction had no `include/linux/psi.h`, no PSI implementation,
and no PSI call around this compaction operation, while the captured factory
autoconf header defines `CONFIG_PSI=1` (SHA-256
`905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb`). This is
a confirmed source omission, not an inference from the Xiaomi donor. The
factory call sites and helper bodies support the API and behavior. The donor
`sources/xiaomi-kernel-ruby` was consulted only to locate the matching PSI API
and general implementation structure; it is not the authority for BL8000.

Applied the smallest audited call-path correction in active
`sources/linux-4.19.191-stock-reconstruction/mm/page_alloc.c`: call
`psi_memstall_enter(&pflags)` before the existing no-reclaim scope and
`psi_memstall_leave(&pflags)` after restoring it. Added the minimal
factory-confirmed declarations in `include/linux/psi.h`. The code change is
recorded in the local source Git repository. The PSI implementation, Kconfig
and scheduler integration are still open, so this is not yet a build-complete
PSI subsystem. No build was run.

## Data-reference scope and limits

Ghidra reports a data ref from `0xffffff8009294958` to
`__alloc_pages_direct_compact`. Its surrounding 48-byte window is retained in
`page-alloc-direct-compact-data-ref-window-20261212.hex`; the six adjacent
function pointers resolve through factory KALLSYMS to
`__rmqueue_cma`, `get_populated_pcp_list`, `__alloc_pages_direct_compact`,
`unreserve_highatomic_pageblock`, `build_zonelists`, and `zone_batchsize`.
The pointer-window's owning table/section is not identified and no source
semantics are inferred from it.

The implementation bodies of `try_to_compact_pages()`, `psi_task_change()`,
runqueue lock helpers and PSI scheduler accounting remain open. The function
report does not prove that compaction or PSI accounting ran on a particular
boot. No config generation, build, test, device access, boot or flash was
performed.

## Addendum — factory `psi_task_change()` body (2026-12-12)

The next PSI body is now exported and reviewed separately in
`psi-task-change-image-source-review-20261212.md`. Factory KALLSYMS resolves
`psi_task_change` to `0xffffff8008298d40`; the saved Ghidra body covers
`0xffffff8008298d40..0xffffff8008299127`, with 11 incoming references. The
body's task-flag update, group traversal, per-CPU elapsed-time/counter/state
mask update, poll scheduling and average-work wake logic map to the available
4.19 comparison implementation at bounded semantic scope. Those comparison
sources are not factory authority; the Image body is the evidence. The active
reconstruction still lacks `kernel/sched/psi.c`; PSI subsystem restoration
and its remaining factory functions are open. Static only.

## Addendum — factory PSI period semantics

Factory `psi_init`, `group_init`, and `update_averages` are now exported and
reviewed in `psi-init-averaging-period-image-review-20261212.md`. In the
factory Image, `psi_period` is set to `1` when enabled and acts as a
zero/nonzero marker; aggregation uses fixed `0x77729d00` (2 seconds). The
available 4.19 comparison sources instead store and use
`jiffies_to_nsecs(PSI_FREQ)` in `psi_period`. That specific donor logic is not
factory-compatible and must not be copied as-is. The active tree still has no
PSI implementation, so this finding is recorded without adding an incomplete
PSI file.
