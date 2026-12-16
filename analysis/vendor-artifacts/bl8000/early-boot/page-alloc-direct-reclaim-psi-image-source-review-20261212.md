# Factory direct-reclaim PSI bracketing

## Artifact identity and evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory caller: `__alloc_pages_nodemask`, `0xffffff800839815c`  
Focused saved export: `page-alloc-nodemask-stock-disassembly-20261212.s` and
`page-alloc-nodemask-stock-pseudocode-20261212.c` (the complete selected
function export and hash are recorded in
`page-alloc-nodemask-entry-image-source-review-20261212.md`).  
Factory config SHA-256:
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`;
`CONFIG_PSI=y`, with `CONFIG_LOCKDEP` unset.

## Factory call sequence checked

After the adjusted-flags and direct-compaction attempts fail, the saved Image
shows this direct-reclaim sequence:

| Factory call/instruction VA | Factory identity | Observed operation |
|---|---|---|
| `0xffffff8008398898` | `__cpuset_memory_pressure_bump` | Optional cpuset pressure accounting. |
| `0xffffff80083988a0` | `psi_memstall_enter` (`0xffffff8008299350`) | Begins PSI memstall accounting before setting `PF_MEMALLOC`. |
| `0xffffff80083988a4–0xffffff80083988c0` | inlined task/reclaim-state setup | Saves task flags, sets `PF_MEMALLOC`, clears local `reclaimed_slab`, and publishes `current->reclaim_state`. |
| `0xffffff80083988c8` | `try_to_free_pages` (`0xffffff80083ac1e8`) | Receives zonelist, order, GFP mask, and nodemask from the allocation context. |
| `0xffffff80083988d8–0xffffff80083988e4` | inlined cleanup | Restores prior `PF_MEMALLOC` state and clears `current->reclaim_state`. |
| `0xffffff80083988e8` | `psi_memstall_leave` (`0xffffff80082993dc`) | Ends PSI memstall accounting after reclaim cleanup. |

The saved body does not show the lockdep-only `fs_reclaim_acquire/release`
calls selected out by the captured config. The PSI helper bodies and factory
call patterns are separately retained in
`page-alloc-psi-memstall-stock-exports-20261212.txt` and described in
`page-alloc-direct-compaction-psi-image-source-review-20261212.md`.

## Confirmed source discrepancy and correction

Active `mm/page_alloc.c::__perform_reclaim()` already has the corresponding
cpuset bump, `memalloc_noreclaim_save/restore`, reclaim-state publication and
`try_to_free_pages()` call. It lacked the factory PSI enter/leave calls around
that reclaim scope. Added a local `pflags` save area, `psi_memstall_enter()`
before the no-reclaim/reclaim section, and `psi_memstall_leave()` after
restoring `PF_MEMALLOC`, matching the factory ordering. Source SHA-256 after
the change: `e3a3ded1194df628380408709771276855b15f1937ef8ae05b402dc373a5d0e3`.

This is an Image-confirmed source correction; it does not supply the missing
`kernel/sched/psi.c` implementation. The active PSI API calls remain
unresolved until that implementation and Kbuild closure are reconstructed.

## Limits and next step

This closes only the direct-reclaim PSI bracket and the listed call/cleanup
sequence at bounded static scope. It does not compare the full
`try_to_free_pages()` implementation, direct-reclaim result policy,
`should_reclaim_retry()`, cpuset races, OOM/no-fail paths, or all instructions
of the inlined slowpath. No runtime reclaim or PSI event is inferred; attempt
#103 is not used as a gate. No build, test, config generation, device access,
boot, or flash was performed.

The progress gate, immediate freelist/unreserve/drain retry, counter threshold,
and per-zone watermark/congestion decision are now recorded in
`page-alloc-direct-reclaim-progress-retry-image-source-review-20261212.md` and
`page-alloc-reclaim-watermark-retry-image-source-review-20261212.md`. Next
follow the all-zones watermark-failure edge into the factory cpuset-race and
OOM decision.
