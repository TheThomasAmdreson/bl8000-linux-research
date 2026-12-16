# Factory allocator slowpath initial retry setup

Date: 2026-12-16  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`  
Factory caller: `__alloc_pages_nodemask`, VA `0xffffff800839815c`; checked Image path `0xffffff80083984cc–0xffffff800839861c`.  
Active source: `mm/page_alloc.c:4168–4201`, `include/linux/cpuset.h:127–139`, `include/linux/gfp.h`, `mm/internal.h`, and `include/linux/mmzone.h:998–1020`.

## Evidence reused

Used the saved raw listing and Ghidra pseudocode for the exact factory Image:
`page-alloc-nodemask-stock-disassembly-20261212.s`,
`page-alloc-nodemask-stock-pseudocode-20261212.c`, and
`page-alloc-nodemask-image-export-20261212.json` (JSON SHA-256
`f17b5934ce24bdb2c60652ba9c7cbd0593ee65e07d5b0f8acbbb5aa1052efe78`). No
Ghidra request was needed. The adjacent `wakeup_kswapd()` caller/helper path
at `0xffffff8008398580` is already compared in
`wakeup-kswapd-image-source-review-20261214.md`; the retry reserve-flag path
later at `0xffffff80083987f4` is in
`page-alloc-retry-reserve-flags-and-direct-reclaim-gate-image-source-review-20261216.md`.

Active source hashes checked:

- `mm/page_alloc.c`: `e3a3ded1194df628380408709771276855b15f1937ef8ae05b402dc373a5d0e3`
- `include/linux/cpuset.h`: `5dc908e5157a3834c643c01b2836f018f3ae53c1e8f0ae67a85e3367c1fd6320`
- `include/linux/gfp.h`: `2ecd03d575e90a89a5c9781fd250be7a38b2a98c63cbd343b0cf46a9df4c2108`
- `include/linux/mmzone.h`: `c163949562161345056cae63509fe8677eb95c4ad16ef5de3588fb6b5f0de940`

Factory Image-embedded IKCONFIG `factory-image-ikconfig-embedded-20261215.config`
has SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`
and sets `CONFIG_CMA=y`, selecting the active source's CMA-enabled
`gfp_to_alloc_flags()` branch for this source comparison.

## Factory path and comparison

| Factory Image addresses | Reconstructed behavior | Active source correspondence |
|---|---|---|
| `0x83984cc–0x83984dc`, with read loop `0x83985d4–0x83985ec` | If the factory key at `0xffffff800a16d898` is inactive, the cookie is zero. Otherwise the Image reads the current task's `mems_allowed_seq`; while the sequence is odd it executes `yield`, rereads, then applies a read barrier before continuing. | Factory KALLSYMS identifies `0xffffff800a16d898` as `cpusets_pre_enable_key` (`cpu-prefer-cpuset-kallsyms-20261206.txt`). `read_mems_allowed_begin()` in `include/linux/cpuset.h:133–139` returns zero when this key is false and otherwise uses `read_seqcount_begin(&current->mems_allowed_seq)`. The arm64 sequence-reader retry/CPU-relax loop accounts for the observed `yield`. This is the sequence-cookie acquisition at `mm/page_alloc.c:4172`. No runtime key or sequence value is inferred. |
| `0x83984e0–0x83984f8`, conditional slowpath block `0x8398714–0x8398728`, and CMA selection `0x83984fc–0x8398518` | Builds initial allocation flags from `__GFP_HIGH`, `__GFP_ATOMIC`, and `__GFP_NOMEMALLOC`; the non-atomic path tests current priority against 100 and interrupt/preempt state before adding `ALLOC_HARDER`; the atomic path removes `ALLOC_CPUSET`, and `__GFP_NOMEMALLOC` suppresses the harder-reserve bit. The final CMA bit is conditioned on movable migratetype and the mobility-disable state. | `gfp_to_alloc_flags()` in `mm/page_alloc.c:3930–3965`: start with `ALLOC_WMARK_MIN | ALLOC_CPUSET`, merge `__GFP_HIGH`, for atomic requests conditionally set `ALLOC_HARDER` and clear `ALLOC_CPUSET`, otherwise add `ALLOC_HARDER` for `rt_task(current) && !in_interrupt()`, then add `ALLOC_CMA` for movable migratetype when CMA is enabled. Constants match active `mm/internal.h:473–496` and GFP bits in `include/linux/gfp.h`. The priority threshold `100` is the Image's `MAX_RT_PRIO` boundary. This is a bounded semantic comparison of compiler-inlined logic; no task priority, interrupt state, or migration type is asserted for runtime. |
| `0x839851c–0x8398538` | Selects the first eligible zoneref from the existing allocation context using high-zone and nodemask bounds. If the returned zoneref has a NULL zone, the allocator skips the first slowpath freelist attempt and enters the later no-page/OOM handling. | `first_zones_zonelist(ac->zonelist, ac->high_zoneidx, ac->nodemask)` and `!ac->preferred_zoneref->zone` at `mm/page_alloc.c:4187–4190`; inline wrapper in `include/linux/mmzone.h:1014–1020`. The initial fast-path zoneref helper itself was separately reviewed in the entry report; this is the slowpath retry cursor reset. |
| `0x839853c–0x8398608` | If `__GFP_KSWAPD_RECLAIM` is set, walks eligible zones, suppresses duplicate calls for zones sharing a `zone_pgdat`, and calls `wakeup_kswapd()` with zone, mask, order and high-zone arguments. | `wake_all_kswapds()` at `mm/page_alloc.c:3914–3927`; caller/helper parity is already bounded in `wakeup-kswapd-image-source-review-20261214.md`. |
| `0x8398608–0x839861c` | Calls factory `get_page_from_freelist(gfp_mask, order, alloc_flags, &ac)`; success returns, miss enters direct-compaction/reclaim eligibility checks. | First adjusted-flag slowpath attempt at `mm/page_alloc.c:4195–4201`; direct-compaction gate is separately compared at `0x8398620–0x839867c` in `page-alloc-nodemask-entry-image-source-review-20261212.md`. |

The checked setup is consistent with the active source at bounded
control/data-flow scope. No source discrepancy or patch was found.

## Limits

This does not prove that the slowpath is entered, that the first allocation
misses, that kswapd is woken, or that a zone/page exists. It does not close
all 1,021 instructions of the caller, helper internals not cited above,
compiled layout/object parity, or the GIC allocation's runtime result. The
allocator/GIC checklist row remains Partial. No build, test, generated
configuration, device access, boot, or flash was performed.
