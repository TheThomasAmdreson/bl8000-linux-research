# Factory `__alloc_pages_nodemask()` entry and first-attempt branch

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Symbol/address: `__alloc_pages_nodemask`, `0xffffff800839815c` (Image offset `0x31715c`)  
Image VA base: `0xffffff8008080000`  
Active source: `mm/page_alloc.c:4374–4415`; `include/linux/mmzone.h:25`; `include/linux/gfp.h:540–542`.

## Evidence and checked branch

The saved Ghidra 12.2 project was queried read-only/no-analysis for this previously unexported function. Its full export is retained in `page-alloc-nodemask-image-export-20261212.json`, with 1,021 instructions in five body ranges, 99 incoming references, raw listing, pseudocode and xrefs. JSON SHA-256: `f17b5934ce24bdb2c60652ba9c7cbd0593ee65e07d5b0f8acbbb5aa1052efe78`. Factory KALLSYMS resolves the first direct helper at `0xffffff8008399164` as `get_page_from_freelist` (`page-alloc-nodemask-target-lookup-20261212.txt`).

The SLUB `new_slab()` body calls this function for preferred-order allocation at `0xffffff80083f0f90` and minimum-order retry at `0xffffff80083f0ff4`; see `radix-slab-allocator-image-source-review-20261212.md`.

Tracing the caller's saved Image pseudocode/listing gives the request arguments: the primary call passes the preferred cache order and a flag expression equivalent to `(flags | __GFP_NOWARN | __GFP_NORETRY) & ~__GFP_NOFAIL`; for higher-order direct-reclaim allocations, the Image also adds `__GFP_NOMEMALLOC` and clears reclaim/nofail bits. On failure it retries at the cache minimum order with the original allowed/cache flags. The nodemask argument is null. The Image normalizes `NUMA_NO_NODE` to preferred node 0; this is the observed binary argument, not proof of the factory `CONFIG_NUMA` setting or a runtime CPU/node outcome. Active `mm/slub.c:1578–1614,1663–1674` expresses the same primary/retry policy.

The checked entry branch at `0xffffff8008398188–0xffffff80083981b4` compares `order` to `0xb` and branches to the invalid-order path when `order >= 11`; that path returns null and reaches the warning trap unless `__GFP_NOWARN` is set. Active `mmzone.h` defines `MAX_ORDER 11`, and `page_alloc.c` has the same early `order >= MAX_ORDER` warning/NULL guard at lines 4384–4387. The following Image instructions load `gfp_allowed_mask` and mask the requested GFP bits, matching `gfp_mask &= gfp_allowed_mask` at line 4389.

After context construction, the Image makes its first `get_page_from_freelist()` call at `0xffffff8008398268`. A null result branches at `0xffffff8008398270` into the remaining fallback body rather than returning immediately; this corresponds to active source's post-first-attempt fallback block at lines 4400–4414. `new_slab()` itself supplies the higher-order and minimum-order requests before reaching this API.

## First-attempt context construction (`prepare_alloc_pages()` / `finalise_ac()` slice)

The saved listing and pseudocode establish the input setup before that first call. Image instructions at `0xffffff80083981b4–0xffffff80083981e4` mask GFP flags, derive the high-zone index using the packed zone lookup, derive migration type from the reclaimable/movable flag bits, and force the latter to unmovable when the global mobility-disable flag is set. This matches active `gfp_zone()` in `include/linux/gfp.h:441–449` and `gfpflags_to_migratetype()` at `include/linux/gfp.h:308–323`.

At `0xffffff80083981e8–0xffffff8008398240`, the Image conditionally adds `__GFP_HARDWALL` when cpuset memory constraints are enabled; with a null nodemask it selects the current task's allowed-memory mask, while an explicit nodemask adds `ALLOC_CPUSET` (`0x40`) to the initial `ALLOC_WMARK_LOW` (`1`). If migration type is `MIGRATE_MOVABLE` (`1` in this source), it adds `ALLOC_CMA` (`0x80`). These branches match `prepare_alloc_pages()` at `mm/page_alloc.c:4333–4351`; the branch outcome for any boot remains runtime state.

The Image prepares the zonelist/high-zone/migration fields in the stack allocation context, chooses the preferred zoneref, then calls the KALLSYMS-resolved `get_page_from_freelist()` at `0xffffff8008398268` with `(alloc_mask, order, alloc_flags, &ac)`. This is the active source sequence `prepare_alloc_pages()` → `finalise_ac()` → first freelist attempt at `mm/page_alloc.c:4390–4400`. The surrounding Image includes vendor-specific and compiler-inlined control flow; this comparison closes only the input setup and first call boundary, not the internals of the zoneref helper or freelist traversal. No runtime cpuset/mobility/CMA state is claimed.

## First miss into the slowpath retry

The first call's null edge (`0xffffff8008398270`) enters the slowpath body. Image call `0xffffff8008398618` again targets KALLSYMS `get_page_from_freelist`, now using the adjusted GFP/alloc-flag values and the same order/allocation context. A successful result joins the common return path; on failure, the next branch tests bit 21 of the allocation GFP mask (`__GFP_DIRECT_RECLAIM`, `0x200000`). This is structurally consistent with the active source: `__alloc_pages_nodemask()` applies `current_gfp_context()` and calls `__alloc_pages_slowpath()` after the initial miss (`mm/page_alloc.c:4400–4414`); the slowpath computes adjusted alloc flags, retries `get_page_from_freelist()` at line 4128, and then gates reclaim/compaction by `can_direct_reclaim` (`mm/page_alloc.c:4077,4141–4203`). The Image has additional intermediate policy checks and inlined/vendor control flow, so this does not close the direct-compaction, reclaim, retry, OOM or no-page branches. It proves neither that the initial attempt missed nor that a later path ran at runtime.

## Direct-compaction eligibility and call edge

Factory KALLSYMS was decoded from the same hashed Image with the retained `analysis/scripts/extract_bl8000_kallsyms.py`; the exact-address lookup is saved as `page-alloc-slowpath-call-target-lookup-20261212.txt`. It resolves Image call target `0xffffff800839e014` to `__alloc_pages_direct_compact`.

After the adjusted-flags freelist call fails, the Image's direct-compaction gate at `0xffffff8008398620–0xffffff800839867c` is consistent with `mm/page_alloc.c:4141–4150`: `__GFP_DIRECT_RECLAIM` must be set; the request is costly (`order > 3`) or is a nonzero order with non-`MIGRATE_MOVABLE` type; and `gfp_pfmemalloc_allowed(gfp_mask)` must be false. The saved instructions then pass `(gfp_mask, order, alloc_flags, &ac, 2, &compact_result)` at `0xffffff800839867c`, matching the active `__alloc_pages_direct_compact(..., INIT_COMPACT_PRIORITY, &compact_result)` call shape. The helper's static body, its returned `compact_result` interpretation, and subsequent retry/reclaim policy have not yet been compared. This closes only the eligibility and call-argument edge; no runtime branch is inferred.

## Limits

This verifies the maximum-order guard, GFP allowed-mask application, the initial `prepare_alloc_pages()`/`finalise_ac()` setup through the first freelist call, its null-to-fallback edge, the next adjusted-flags freelist call/direct-reclaim gate, and direct-compaction eligibility/call arguments. The GIC radix-root allocation feeding this request is statically initialized with `GFP_KERNEL` by factory `__irq_domain_add()` at `0xffffff80082b5010`; this selects the blocking radix-node-cache branch in `__radix_tree_create()`, not its generic nonblocking `GFP_NOWARN`/preload branch. See the corrected interpretation in `radix-slab-allocator-image-source-review-20261212.md`. It does not close the zonelist helper internals, `get_page_from_freelist()`, `__alloc_pages_direct_compact()` body/result interpretation, reclaim, watermark/slowpath retry/OOM logic, final memory-cgroup handling, or all 1,021 instructions against `mm/page_alloc.c`. The function remains partial in the boot-critical checklist. No discrepancy or source patch was found. No runtime cpuset/mobility/CMA state, allocation outcome, successful boot, or virq is inferred. No build, test, config generation, device access, boot, or flash was performed.

## Addendum — direct-compaction body and PSI finding (2026-12-12)

The paragraph above records the state at the time of the first entry review and is superseded for the direct-compaction-body item by `page-alloc-direct-compaction-psi-image-source-review-20261212.md`. The factory `__alloc_pages_direct_compact()` body was subsequently exported and compared with active `mm/page_alloc.c:3578–3622`; bounded body flow matches. That later review found a separate confirmed omission: the active source lacked factory `psi_memstall_enter()`/`psi_memstall_leave()` around the PF_MEMALLOC no-reclaim section despite provenance-backed `CONFIG_PSI=1`. The calls and declaration-only `include/linux/psi.h` were added. PSI implementation/Kconfig/scheduler integration and other allocator paths remain open; the full allocator checklist row remains partial. No runtime outcome is inferred.

## Addendum — initial zoneref fast path for the GIC reverse-map allocation

The earlier limit that left zoneref selection open is narrowed by composing
the retained `__alloc_pages_nodemask()` listing with the already reviewed
`__next_zones_zonelist()` body. At Image VA `0xffffff8008398244`, the
inlined `first_zones_zonelist()` path checks the nodemask pointer; when it is
NULL, it compares the first zoneref's zone index (`+8`) with the high-zone
limit. If no nodemask is supplied and the index is in range, the Image keeps
the first cursor. Otherwise it calls factory `__next_zones_zonelist()` at
`0xffffff80083b7bf8` from the slow branch at `0xffffff80083983bc`, then
continues with the returned cursor. This matches the active inline
`first_zones_zonelist()` → `next_zones_zonelist()` gate in
`include/linux/mmzone.h:986–1029`.

The saved factory IKCONFIG has `CONFIG_NUMA` unset (config SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`). The
separate Image/source review of `__next_zones_zonelist()` establishes that
under this config the helper scans by zone index and its node-filter
predicate compiles to true. Thus both the NULL- and non-NULL-nodemask helper
paths match active source; this does not establish which path or zoneref was
used by the allocator at runtime. Active `mmzone.h` SHA-256:
`c163949562161345056cae63509fe8677eb95c4ad16ef5de3588fb6b5f0de940`;
active `mm/mmzone.c` SHA-256:
`d13e1895e201d6a3c1a3ceea1dca610d98f8f9b272a9e13d2b824e79b9c9a50b`.
Evidence facets were already retained (caller raw/pseudocode and helper
raw/pseudocode/xrefs); no new Ghidra export or source patch was needed.

This closes the initial zoneref selection wrapper only. The selected zone,
zonelist contents, allocator success, Linux virq and compiled-object parity
remain unproven. Static only; no build, test, generated config, device access,
boot, or flash.

