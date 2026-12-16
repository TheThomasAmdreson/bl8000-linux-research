# Factory `put_swap_page()` Image/source review — 2026-12-13

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact factory KALLSYMS: `put_swap_page` at
  `0xffffff80083e7878`. The two checked incoming callers are
  `get_swap_page()` at `0xffffff80083ebf20` (memcg charge failure) and
  `delete_from_swap_cache()` at `0xffffff80083e5e24` (cache deletion).
- Read-only Ghidra export:
  `put-swap-page-ghidra-evidence-20261213.json`; 83 instructions, pseudocode
  and six incoming references (five calls and one data ref). Other callers
  remain outside this selected chain. The direct targets' exact KALLSYMS names
  are in `put-swap-page-call-target-kallsyms-20261213.txt`.
- Active source: `mm/swapfile.c:1223–1271`; SHA-256
  `5d9a09a121ca95b5dec1dfc64dd80558555e05b5f99f3b07b6637f206511c534`.
  The ordinary-page branch also uses `mm/swap_slots.c:278–306`, SHA-256
  `aef679fbcd2fcd697d173078d3f6a38307de1f0c6f2d9c0118c08eec5ee7ee24`.

## Checked ordinary-entry path

The Image's ordinary-entry specialization matches active `put_swap_page()` at
bounded scope:

1. Return immediately for a zero entry. Decode the swap type and offset, check
   the type against the available swap-info table and resolve the swap-info
   pointer. The Image rejects a missing swap device, one without `SWP_WRITEOK`,
   an offset at/above `si->max`, or an empty swap-map byte, and emits the source
   error messages for invalid/unused entries.
2. Select the cluster lock when cluster info exists, otherwise the coarse
   swap-info lock. For this ordinary `SWAP_HAS_CACHE` release, remove the cache
   bit from the swap-map byte while preserving other usage/refcount bits. If
   no other use remains, retain the cache-only marker and queue the entry via
   exact `free_swap_slot()` at `0xffffff80083ebc0c`; otherwise unlock and
   return with the remaining references intact.
3. This matches the active `__swap_entry_free_locked(..., SWAP_HAS_CACHE)`
   result and `put_swap_page()` loop. The Image does not include the
   `size == SWAPFILE_CLUSTER` huge-page branch, consistent with the ordinary
   callers and compiled specialization observed above.

The per-CPU returned-slot cache and global `swapcache_free_entries()` behavior
are delegated to `free_swap_slot()` and remain the next boundary. Runtime swap
device lookup, map byte, lock choice and refcount outcome are unknown.

## Disposition and limits

No confirmed Image/source discrepancy was found; no source patch is justified.
Entry validation, lock choice, cache-bit/refcount update and returned-slot
handoff match. The exact free-slot cache implementation and deeper swap-map
release behavior remain open. Static audit only; no config generation, build,
test, device operation, boot or flash.
