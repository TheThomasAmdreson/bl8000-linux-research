# Factory direct-reclaim entry and reclaim-priority loop

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS symbols: `try_to_free_pages` VA `0xffffff80083ac1e8`, Image
offset `0x32c1e8`; `do_try_to_free_pages` VA `0xffffff80083ac704`, offset
`0x32c704`.  
Active source: `mm/vmscan.c` SHA-256
`8941df3077aed8ecefd43fc4ccbab29d7a1aa30fa1f3a24f0bea9f51ef51d3c2`.

## Evidence

Used the retained Ghidra 12.2 read-only/no-analysis export; no new Ghidra
operation was needed. `try-to-free-pages-ghidra-export-20261212.txt` contains
pseudocode and raw instructions for both bodies. The entry-xref export is
`try-to-free-pages-ghidra-xrefs-20261212.txt`. The factory Image's KALLSYMS
lookup resolves the in-body calls used below: `vmpressure_prio`
(`0xffffff80083ffd98`), `shrink_node` (`0xffffff80083af724`),
`mem_cgroup_soft_limit_reclaim` (`0xffffff80083f83bc`),
`mem_cgroup_iter` (`0xffffff80083f50ac`), `__next_zones_zonelist`
(`0xffffff80083b7bf8`), `__cpuset_node_allowed` (`0xffffff80083094e0`),
`compaction_suitable` (`0xffffff80083c67a4`), and `zone_watermark_ok_safe`
(`0xffffff8008397e70`). These identities are also captured in
`try-to-free-pages-stock-kallsyms-lookup-20261212.txt`.

Incoming references confirm the allocator edge: Image call
`0xffffff80083988c8` from `__alloc_pages_nodemask()` enters
`try_to_free_pages()`. `do_try_to_free_pages()` is called from that wrapper at
`0xffffff80083ac554`; another call at `0xffffff80083ad898` is outside the
allocator path reviewed here. The data references at `0xffffff8009294ec0` and
`0xffffff8009294ec8` are retained in the xref export. The allocator caller's
active-source context is `mm/page_alloc.c:3862–3876` (`__perform_reclaim()`);
the corresponding `try_to_free_pages()` call is at line 3870.

The captured factory config used for branch interpretation is
`diagnostics/android-stock-boot-20261130/kernel-config.txt`, SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
It selects `CONFIG_MEMCG=y`, `CONFIG_COMPACTION=y`, `CONFIG_SWAP=y`, and
`CONFIG_NUMA` unset. This is config evidence, not proof of compiler/object
identity.

## Checked Image branches and source correspondence

| Factory Image range / evidence | Verified behavior | Active source correspondence |
|---|---|---|
| `try_to_free_pages`, `0x32c1e8..0x32c703`; setup at `0x32c1e8..0x32c2d4` | Builds the reclaim state with a 32-page target (`SWAP_CLUSTER_MAX`), request order, GFP-derived reclaim zone, nodemask, initial priority, and write/unmap/swap permissions. Per-task NOIO/NOFS context bits clear the corresponding IO/FS flags. | `mm/vmscan.c:3214–3228`; `include/linux/sched/mm.h:182–192`. `local_e8=0x20` and the zone lookup table implement these initial values. |
| `0x32c228..0x32c454` | The inlined throttle gate bypasses throttling for a kernel thread or already-pending fatal signal. Otherwise it walks to the first usable zone at or below NORMAL, checks direct-reclaim allowance, and follows the wait path; a fatal signal after waiting returns sentinel `1` before entering reclaim. | `throttle_direct_reclaim()` / `allow_direct_reclaim()`, `mm/vmscan.c:3081–3212`, and the early-return sentinel at `:3238–3244`. The separate cpuset/compaction gates occur in the `do_try_to_free_pages()` zone-scan body below, not in this throttle slice. No runtime wait or signal outcome is claimed. |
| `0x32c454..0x32c554` | Emits the direct-reclaim begin trace callback when its static key is enabled, invokes `do_try_to_free_pages(zonelist, &sc)`, then emits the end callback with the returned count. | `mm/vmscan.c:3243–3255`. Callback execution depends on runtime static-key/registered-probe state. |
| `do_try_to_free_pages`, `0x32c704..0x32cb03`; main loop `0x32c704..0x32c934` | Starts free-page delay accounting; counts global allocation stalls only for global reclaim; invokes `vmpressure_prio`, clears `nr_scanned`, then scans zones. It stops priority descent when the reclaim target is reached or compaction is ready; below `DEF_PRIORITY - 2`, it enables writepage. The per-zone body calls soft-limit reclaim for global reclaim, evaluates cpuset and compaction/watermark gates, and calls `shrink_node` once per node. | `mm/vmscan.c:3018–3049`, with `shrink_zones()` at `:2902–2985`. Image helper identities are KALLSYMS-confirmed above. The full internal bodies of `shrink_node()` and soft-limit reclaim are not closed by this report. |
| `0x32c934..0x32cabc` | After the priority loop, walks eligible zones once per node, snapshots refault state and clears memcg congestion for the target. | `mm/vmscan.c:3051–3061`; zone iteration uses `__next_zones_zonelist`. |
| `0x32cabc..0x32cb03` | Returns reclaimed pages if nonzero; returns `1` if reclaim stopped for compaction; otherwise, when memcg-low pages were skipped, restores the initial priority, enables low reclaim, clears the skipped flag, and retries; else returns zero. | `mm/vmscan.c:3063–3078`. |

## Result and limits

The exported bodies' setup, throttle result, trace/call ordering, reclaim
priority loop, helper-call order, node post-pass, and three result/retry exits
match the active Linux 4.19.191 source at bounded control-flow scope. No
confirmed discrepancy was found and no source patch was made. This does not
close the allocator item: reclaim internals (`shrink_node()` and its callees),
accounting/trace callback registration, other allocator slowpath branches,
compiler layout/object parity, and runtime allocation results remain open.
The #103 run is not used as a gate. Static audit only; no build, test, config
generation, device operation, boot, or flash was performed.
