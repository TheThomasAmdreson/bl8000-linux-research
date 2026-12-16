# Factory `swap_cgroup_record()` Image/source review — 2026-12-13

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact factory KALLSYMS: `swap_cgroup_record` at
  `0xffffff80084002d4`; the checked uncharge caller is
  `mem_cgroup_uncharge_swap()` at `0xffffff80083fa260`.
- Read-only Ghidra export:
  `swap-cgroup-record-ghidra-evidence-20261213.json`; 57 instructions,
  pseudocode and three incoming call refs plus one data ref. Only the
  `mem_cgroup_uncharge_swap()` caller is checked here. The exact call target
  and symbol identity are recorded in
  `mem-cgroup-uncharge-swap-kallsyms-lookup-20261213.txt`; exact
  `_raw_spin_lock_irqsave()` and `_raw_spin_unlock_irqrestore()` call targets
  are in `swap-cgroup-record-call-target-kallsyms-20261213.txt`.
- Active source: `mm/swap_cgroup.c:126–157`; SHA-256 recorded below.

## Checked update

The factory body matches `swap_cgroup_record(entry, id, nr_ents)` at bounded
scope:

1. Split swap type from offset, select the per-type swap-cgroup control record,
   and resolve the first 16-bit ID slot from its map-page array.
2. Take the control record's IRQ-safe spinlock, read and retain the prior ID,
   then store the requested ID in each slot.
3. For a multi-entry update, advance across the current map page and resolve a
   new map page whenever the slot index crosses the 2,048-entry page boundary
   (`SC_PER_PAGE`).
4. Restore the saved IRQ/lock state and return the prior ID. This is the
   behavior needed by the caller when it clears an ID with `id=0` and uses the
   returned ID to find and uncharge its memcg.

The function's control/map arrays are runtime-populated; their contents and
the actual ID stored for any swap entry are not inferred. The source assertion
that IDs remain uniform across a multi-entry run is not present in the Image
body; the captured running-stock config has `CONFIG_DEBUG_VM` unset but is not
independently tied to this Image hash.

## Disposition and limits

No confirmed Image/source discrepancy was found; no source patch is justified.
Type/offset decoding, map-page selection, IRQ-safe lock, old-ID capture,
single- or multi-entry write and return match. The caller's runtime ID,
control-array population and `mem_cgroup_id_put_many()` final-release outcome
remain unknown. Static audit only; no config generation, build, test, device
operation, boot or flash.

Active-source snapshot hash for `mm/swap_cgroup.c`:
`aa0e58e55f3307d5c9d0a00a7ee712034c2e127bb9ba33031be54213c826a24f`.
