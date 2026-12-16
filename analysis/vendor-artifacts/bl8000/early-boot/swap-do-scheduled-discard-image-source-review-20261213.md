# Factory `swap_do_scheduled_discard()` Image/source review — 2026-12-13

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact factory KALLSYMS: `swap_do_scheduled_discard` at
  `0xffffff80083eaee4`; the checked call is from
  `scan_swap_map_try_ssd_cluster()` at `0xffffff80083eae60`. A second call
  from the discard worker is not covered by this caller-specific review.
- Read-only Ghidra export:
  `swap-do-scheduled-discard-ghidra-evidence-20261213.json`; 126 instructions,
  pseudocode, two incoming calls and one data ref. Exact nested block API
  `blkdev_issue_discard()` is at `0xffffff800862f764`, in
  `swap-do-scheduled-discard-kallsyms-lookup-20261213.txt`.
- Companion exact factory KALLSYMS `swap_discard_work` at
  `0xffffff80083eb8f4` is recorded with its CFI thunk in
  `swap-discard-worker-symbol-search-20261213.txt`. Its read-only export is
  `swap-discard-work-ghidra-evidence-20261213.json` (14 instructions,
  pseudocode, one work-function data ref and one CFI-thunk entry ref).
- Active source: `mm/swapfile.c:430–449` and inlined
  `discard_swap_cluster()` at `swapfile.c:182–212`. Active `mm/swapfile.c`
  SHA-256 is
  `5d9a09a121ca95b5dec1dfc64dd80558555e05b5f99f3b07b6637f206511c534`.

## Checked discard path

The factory body matches `swap_do_scheduled_discard(si)` at bounded scope:

1. While the discard-cluster list is nonempty, unlink its first cluster and
   release `si->lock` before issuing device I/O.
2. Walk the swap extents covering the selected cluster and issue
   `blkdev_issue_discard()` for each contiguous range. The Image stops the
   extent walk on the first nonzero discard result, matching the source helper;
   completion status is not otherwise used to skip cluster reclamation.
3. Reacquire `si->lock`, lock the cluster metadata, return that cluster to the
   free-cluster list, clear its swap-map bytes, and release the cluster lock.
4. Repeat for remaining discard entries, then return with `si->lock` held as
   required by the caller.

This matches the synchronous drain path used when the SSD per-CPU cluster
selector finds no free cluster but finds pending discard clusters. It does not
establish that this branch ran, that a swap device supports discard, or that a
discard request succeeded at runtime.

The factory `swap_discard_work()` wrapper also matches active source
`swapfile.c:453–460`: container-adjust the `work_struct` back to its
`swap_info_struct`, take `si->lock`, call `swap_do_scheduled_discard(si)`, then
release the lock. The static body does not prove which workqueue execution or
discard result occurred.

## Disposition and limits

No confirmed Image/source discrepancy was found; no source patch is justified.
List removal, lock handoff around I/O, extent traversal, cluster return/map
clear and caller lock contract match. The separate workqueue scheduling path,
the other caller, extent contents and block-device response remain open or
runtime-only. Static audit only; no config generation, build, test, device
operation, boot or flash.
