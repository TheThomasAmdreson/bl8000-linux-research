# Factory `get_swap_pages()` Image/source review — 2026-12-13

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact factory KALLSYMS: `get_swap_pages` at
  `0xffffff80083e6d98`; caller body `get_swap_page()` at
  `0xffffff80083ebd24` calls it at `0xffffff80083ebeac` (cache refill) and
  `0xffffff80083ebf04` (single-entry fallback). The Image KALLSYMS lookup is
  `get-swap-pages-kallsyms-lookup-20261213.txt`.
- Read-only Ghidra body export:
  `get-swap-pages-ghidra-evidence-20261213.json`; 125 instructions across
  `0xffffff80083e6d98–0xffffff80083e6f97`, 2 incoming call refs plus one data
  ref, and pseudocode. No separate table export is required; the function
  walks the live swap-availability list. The export's exact-entry xrefs do not
  exclude computed or otherwise unrecorded refs.
- Active source: `mm/swapfile.c:952–1037`, with allocation delegated to
  `scan_swap_map_slots()` at `0xffffff80083e6f98` (exact factory KALLSYMS name;
  its internal body is not closed in this report). `SWAP_BATCH` is 64 and
  `SWAP_HAS_CACHE` is `0x40` in active `include/linux/swap.h`.
- Active source hashes: `mm/swapfile.c`
  `5d9a09a121ca95b5dec1dfc64dd80558555e05b5f99f3b07b6637f206511c534`;
  `include/linux/swap.h`
  `d9627e2682bbb33e37f2e06e05647bb0d70e04d9dca82b50a477a90d835a99c9`.

## Checked path

The factory body matches the ordinary, non-cluster `get_swap_pages()` path at
bounded scope:

1. If global `nr_swap_pages` is below one, return zero. Otherwise clamp the
   requested count first to `SWAP_BATCH` (`0x40` in the Image), then to the
   current free-page count. The callers checked here request 64 for cache
   refill or 1 for direct allocation.
2. Reserve the selected count from `nr_swap_pages` with the exact factory
   `__ll_sc_atomic64_sub` call at `0xffffff800864e5c8`, then take the global
   swap-availability lock. The corresponding active source is the
   `atomic_long_sub()` followed by `spin_lock(&swap_avail_lock)` sequence.
3. Walk the available swap-info list, requeue each candidate with exact
   `plist_requeue()` at `0xffffff800922f32c`, drop the availability lock and
   take that swap device's lock. Reject an entry with no `highest_bit` or no
   `SWP_WRITEOK`; when it remains on the list, the Image emits the matching
   warning and removes the invalid node with `plist_del()` at
   `0xffffff800922f278`. Otherwise it calls exact factory
   `scan_swap_map_slots()` with usage `0x40` (`SWAP_HAS_CACHE`), the clamped
   count and the caller's entry array.
4. If allocation returns zero, restore list-lock ownership and move to the
   next candidate; if the saved next node was concurrently removed, restart
   the walk. When no entry is allocated, or a candidate succeeds, the function
   releases the availability lock and returns the count.
5. Refund the unfilled portion `requested_count - allocated_count` to
   `nr_swap_pages` via exact factory `__ll_sc_atomic64_add` at
   `0xffffff800864e4a8`. This matches active `atomic_long_add()` at the
   `check_out` path.

The body uses the ordinary swap-map allocation path and does not contain the
cluster-size branch. That matches the Image's `get_swap_page()` specialization
and active `swap_entry_size()` behavior when `CONFIG_THP_SWAP` is disabled.
The separate live-stock config capture is consistent with that setting, but
has not been tied independently to this Image hash. The body also references a
single availability-list head directly; active source has the corresponding
single-node specialization. No runtime list contents or active swap device are
inferred.

## Disposition and limits

No confirmed Image/source discrepancy was found; no source patch is justified.
The count clamp/reservation, list/lock order, validity gate, candidate retry,
allocation delegation and unused-count refund match. The exact factory KALLSYMS
identity of `scan_swap_map_slots()` is established, but its allocation/search,
cluster and error internals remain open. Runtime swap availability, provider
membership, map allocation outcome and per-CPU cache contents remain unknown.
Row 845 remains Partial. Static audit only; no config generation, build, test,
device operation, boot or flash.

