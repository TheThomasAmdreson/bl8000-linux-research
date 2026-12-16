# Factory `mem_cgroup_uncharge_swap()` Image/source review — 2026-12-13

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact factory KALLSYMS: `mem_cgroup_uncharge_swap` at
  `0xffffff80083fa23c`; the checked caller in the batched swap-slot release
  path is `swapcache_free_entries()` at `0xffffff80083e7bb0`.
- Read-only Ghidra export:
  `mem-cgroup-uncharge-swap-ghidra-evidence-20261213.json`; 63 instructions,
  pseudocode and two incoming call refs plus one data ref. Only the swap-cache
  release caller is checked; the other caller is outside this scope. Exact
  nested KALLSYMS targets are in
  `mem-cgroup-uncharge-swap-kallsyms-lookup-20261213.txt`.
- Active source: `mm/memcontrol.c:6597–6620`; the body also uses
  `include/linux/memcontrol.h:595–610` and `mem_cgroup_id_put_many()` at
  `mm/memcontrol.c:4415–4424`. `page_counter_uncharge()` has a separate
  bounded Image/source review.

## Checked branch

Factory `mem_cgroup_uncharge_swap(entry, nr_pages)` matches active source at
bounded scope:

1. Return if swap accounting is disabled. Otherwise call exact
   `swap_cgroup_record(entry, 0, nr_pages)` at `0xffffff80084002d4` to clear
   the stored memcg ID and retrieve the prior ID.
2. Enter RCU read-side protection and resolve that ID through exact
   `idr_find()` at `0xffffff800922aa20`. If the ID no longer resolves, finish
   without charging a memcg.
3. If the result is not the root memcg, choose its `swap` page counter for the
   default hierarchy or `memsw` for legacy hierarchy, then call exact
   `page_counter_uncharge()` at `0xffffff80083f4c50` with `nr_pages`.
4. Update `MEMCG_SWAP` by `-nr_pages`: save/mask DAIF, update the per-CPU
   counter, flush its delta to the global atomic counter when the captured
   threshold is exceeded, reset the per-CPU delta, and restore DAIF. This
   matches active `mod_memcg_state()` / `__mod_memcg_state()`.
5. Release the memcg ID reference with exact `mem_cgroup_id_put_many()` at
   `0xffffff80083fb404`, then leave the RCU read section.

The exact `swap_cgroup_record()` body, runtime accounting enablement, ID
mapping, root/hierarchy choice, counter values, and reference-release outcome
are not inferred. The captured config shows memcg swap support, but its exact
equivalence to this Image hash is not independently established.

## Disposition and limits

No confirmed Image/source discrepancy was found; no source patch is justified.
The gate, ID removal/lookup, root and hierarchy branch, counter update and
reference-release sequence match at bounded scope. `swap_cgroup_record()` and
`mem_cgroup_id_put_many()` internals remain open. Static audit only; no config
generation, build, test, device operation, boot or flash.
