# Factory `scan_swap_map_slots()` Image/source review — 2026-12-13

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact factory KALLSYMS: `scan_swap_map_slots` at
  `0xffffff80083e6f98`; its caller in `get_swap_pages()` is
  `0xffffff80083e6ea0`. A second incoming call is at `0xffffff80083e7674`
  within `get_swap_page_of_type()` and is outside this caller-specific review.
- The saved Ghidra export
  `scan-swap-map-slots-ghidra-evidence-20261213.json` contains 407 instructions,
  pseudocode and three incoming references. The function also has a data
  reference to factory `swapper_spaces` at `0xffffff8009d739c0`; the referenced
  runtime-initialized mapping array's contents are not required to compare the
  control flow. Direct helper identities are in
  `scan-swap-map-slots-call-target-kallsyms-20261213.txt` and
  `scan-swap-map-slots-inner-symbol-lookups-20261213.txt`.
- Active source: `mm/swapfile.c:693–903`; active file SHA-256
  `5d9a09a121ca95b5dec1dfc64dd80558555e05b5f99f3b07b6637f206511c534`.
  The caller passes `SWAP_HAS_CACHE` (`0x40`), request count up to 64 and
  ordinary page entry size. The factory body omits the huge-cluster allocation
  path, consistent with the body specialization seen in `get_swap_pages()`.

## Compared allocation flow

The checked caller path matches active `scan_swap_map_slots()` at bounded
control-flow scope:

1. Mark the swap-info record as scanning, cap the requested slots at 64, set
   the scan start from `cluster_next`, and choose between the ordinary
   non-SSD cluster path (`cluster_info == NULL`) and SSD per-CPU cluster path.
2. The non-SSD branch continues an existing cluster when possible. When a
   cluster is exhausted, it either resets the cluster count if the remaining
   swap extent is too small, or releases `si->lock` and searches for a free
   256-entry cluster. It reacquires the lock, resets scan bounds/count and
   proceeds through the common checks. This corresponds to active
   `swapfile.c:710–759`.
3. The SSD branch calls exact factory `scan_swap_map_try_ssd_cluster()` at
   `0xffffff80083eada8`. Its separate 79-instruction export matches active
   `swapfile.c:560–609`: reuse the per-CPU cluster if it has an unused slot;
   otherwise take the first free cluster, schedule discard and retry when only
   discard clusters exist, or return false when no cluster is available. It
   scans the chosen cluster under the cluster lock, resets an exhausted
   per-CPU cluster and retries, then advances the per-CPU cursor and returns
   the selected offset.
4. The common allocation path checks `SWP_WRITEOK`, `highest_bit` and scan
   bounds, then takes the cluster lock. For a full swap area and a
   cache-only (`0x40`) swap-map entry, the Image follows the source reclaim
   path: resolve the page through `swapper_spaces`, trylock it, call exact
   `try_to_free_swap()` at `0xffffff80083e83c8`, unlock and drop the page
   reference. A successful reclaim restarts the common checks; otherwise
   scanning continues. This is the inlined `__try_to_reclaim_swap()` path in
   active `swapfile.c:117–139,780–800`.
5. A free map slot is marked with the requested usage, cluster accounting and
   range bounds are updated, `cluster_next` advances, and an entry combining
   offset and swap type is written to the caller's array. The Image returns
   when it fills the request or reaches the high bound; it also observes the
   latency budget, rescheduling only after dropping `si->lock` when no slot
   has yet been obtained.
6. If the current cluster cannot supply another slot, the function scans
   forward to `highest_bit`, then wraps from `lowest_bit` toward the original
   scan base. It accepts a free map entry or, when swap is full, a
   cache-only entry eligible for reclaim. It reacquires `si->lock` before
   returning to the common checks. Exhaustion clears the scanning flag and
   returns the count already allocated.

## Disposition and limits

No confirmed Image/source discrepancy was found; no source patch is justified.
The ordinary swap allocation, cluster choice, cache-only reclaim, map/range
accounting, retry and exhaustion branches match. The exact factory SSD helper
was separately exported and compared; discard scheduling, page-cache lookup,
cluster locks and deeper reclaim/allocation helpers are not all independently
closed. The second caller `get_swap_page_of_type()`, runtime swap-device list,
SSD-vs-non-SSD state, free-slot contents and allocation result remain outside
this review. The Image's compiled specialization, not the unlinked live-stock
config dump, is the basis for the compile-time branch statements. Row 845
remains Partial. Static audit only; no config generation, build, test, device
operation, boot or flash.
