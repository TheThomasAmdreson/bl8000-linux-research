# Factory swap-slot release Image/source review — 2026-12-13

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact factory KALLSYMS: `free_swap_slot` at `0xffffff80083ebc0c` and
  `swapcache_free_entries` at `0xffffff80083e79c4`.
- Read-only exports: `free-swap-slot-ghidra-evidence-20261213.json` (70
  instructions, pseudocode, three incoming calls and one data ref) and
  `swapcache-free-entries-ghidra-evidence-20261213.json` (268 instructions,
  pseudocode, four incoming calls and one data ref). The selected calls from
  `free_swap_slot()` to `swapcache_free_entries()` are at
  `0xffffff80083ebcb0`, `0xffffff80083ebcec`, `0xffffff80083ebfb4` and
  `0xffffff80083ebff4`.
- Active source: `mm/swap_slots.c:278–306` and `mm/swapfile.c:1138–1218,
  1297–1327`. SHA-256: `mm/swap_slots.c`
  `aef679fbcd2fcd697d173078d3f6a38307de1f0c6f2d9c0118c08eec5ee7ee24`;
  `mm/swapfile.c`
  `5d9a09a121ca95b5dec1dfc64dd80558555e05b5f99f3b07b6637f206511c534`.

## Checked release flow

`free_swap_slot()` matches the active per-CPU returned-slot cache path:

1. If cache use and `slots_ret` are available, take the IRQ-safe free lock and
   recheck both conditions. If either changed, unlock and go to direct release.
2. When the returned list already has 64 entries, flush that batch through
   `swapcache_free_entries()` and reset its count. Store the new entry in the
   per-CPU return array and unlock. If caching is unavailable, release the
   single entry directly through the same function.

`swapcache_free_entries()` matches the active sorted/batched release flow at
bounded scope:

1. Return for a nonpositive count. Sort entries by swap type only when the
   factory `nr_swapfiles` value indicates more than one device.
2. Walk entries, skip zero slots, validate swap-info type/device/write state,
   offset bounds and nonzero map entries, and report invalid entries through
   the Image's printk path. Keep a swap-info lock across consecutive entries
   for the same device; otherwise release the previous lock and acquire the
   current device lock.
3. For each accepted entry, clear the map byte, decrement cluster-info usage,
   and perform the same empty-cluster metadata path as active
   `swap_entry_free()`. If the cluster becomes empty and the device flags have
   both `SWP_WRITEOK` and `SWP_PAGE_DISCARD` (`0x202`), the Image fills the
   cluster map with `SWAP_MAP_BAD`, links the cluster on the discard list and
   queues its work via exact `queue_work_on()` at `0xffffff800824e1b8`;
   otherwise it returns the cluster to the free list. This corresponds to
   `free_cluster()` → `swap_cluster_schedule_discard()` / `__free_cluster()`.
   The callback body `swap_discard_work()` is reviewed in
   `swap-do-scheduled-discard-image-source-review-20261213.md`; runtime work
   scheduling remains unknown. The Image calls `mem_cgroup_uncharge_swap(entry, 1)`
   (reviewed separately in `mem-cgroup-uncharge-swap-image-source-review-20261213.md`),
   increments global free swap pages, updates `lowest_bit`, `highest_bit` and
   `inuse_pages`, adds a previously full writable device back to the available
   list, and calls the block-device free-slot notification when its callback
   is present.
4. Release the final device lock after the loop. This is the active
   `swapcache_free_entries()`/`swap_entry_free()` contract; the device list,
   map values, callback presence and memcg outcome are runtime state and are
   not inferred.

The normal source and Image use `SWAP_HAS_CACHE` before this handoff. The
release code's batch threshold and direct fallback are statically checked; no
claim is made that any particular execution fills or flushes the per-CPU list.

## Disposition and limits

No confirmed Image/source discrepancy was found; no source patch is justified.
Per-CPU return-cache gating, batch/direct release, device grouping, entry
validation, swap-map/cluster/refcount updates, memcg uncharge, free-page
accounting, availability-list insertion and optional notification match at
bounded scope. Lower list/cluster internals and other callers remain open.
Static audit only; no config generation, build, test, device operation, boot
or flash.
