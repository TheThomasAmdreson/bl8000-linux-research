# Factory kswapd worker startup and PSI reclaim bracket — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Evidence and identities

The saved corrected Ghidra project was queried once with
`-readOnly -noanalysis` using the batch-capable
`ExportSelectedFunctionEvidence.java` script. No Image import, reanalysis, or
Ghidra project write occurred. The JSON batch is
`kswapd-worker-image-evidence-20261214.json` (SHA-256
`0356fda2f978f6347d6ae0c8a92b9d0388f92635a435fed5a547c1b4d2d32ab3`). It
contains raw instructions, pseudocode and exact-entry references for:

- KALLSYMS `kswapd$e6dcd863c222d3f80a025083c560a51d`, VA
  `0xffffff80083adcc4`, body through `0xffffff80083ae713`, 660 instructions,
  two entry references.
- KALLSYMS `kswapd_run`, VA `0xffffff80083adc18`, body through
  `0xffffff80083adcc3`, 43 instructions, two entry references.

The per-function `.s`, `.c`, and `-xrefs.tsv` companions are indexed. The
`kswapd` CFI callback slot is `0xffffff80092664a8`; `kswapd_run` xrefs include
the call from `kswapd_init` at `0xffffff8009c424a4`. The static node data base
is `contig_page_data` at `0xffffff8009f50ec0`; the observed kswapd task pointer
slot is base `+0x1418`, consistent with the adjacent `kswapd_order` and
`kswapd_classzone_idx` fields at `+0x1420/+0x1424` in the worker.
The focused symbol/call-target mapping is retained in
`kswapd-worker-kallsyms-lookup-20261214.txt` (SHA-256
`c660c53dff681c36ceadbe91e452f2d7a60bdebf6a44151478573d2d6a8359ec`).

KALLSYMS resolves the `kswapd_run` direct targets:

- `0xffffff8008257930`: `kthread_create_on_node`.
- `0xffffff800925d6ac`: `wake_up_process.cfi_jt`.
- `0xffffff80082a7870`: `printk`.
- CFI callback `0xffffff80092664a8`: `kswapd`.
- `0xffffff8009d7315c`: `system_state`.

In `kswapd`, the memstall calls resolve to exact factory symbols
`psi_memstall_enter` (`0xffffff8008299350`) and `psi_memstall_leave`
(`0xffffff80082993dc`). The existing bounded helper-body review is
`psi-memstall-bracket-helper-image-source-review-20261213.md`.

## Checked source behavior

Factory `kswapd_run()` returns success if the node already has a kswapd task.
Otherwise it creates the named node thread with the `kswapd` callback. On a
valid task pointer it invokes `wake_up_process()` and returns zero. On an
error pointer it enforces the pre-`SYSTEM_RUNNING` fatal gate, logs the
failure, returns the pointer error, and clears the node's kswapd slot. The
active `mm/vmscan.c::kswapd_run()` at lines 3936–3955 expresses the same
`kthread_run()` create-and-wake behavior, error gate, `PTR_ERR`, and NULL
cleanup.

The factory `kswapd()` worker sets the node CPU mask, installs its
`reclaim_state`, sets `PF_MEMALLOC | PF_SWAPWRITE | PF_KSWAPD` (observed flag
mask `0x820800`), initializes order/classzone state, then loops through the
sleep/wake and freezer/stop gates. The active source maps these steps to
`mm/vmscan.c::kswapd()` at lines 3738–3816 and its bounded helper
`kswapd_try_to_sleep()` at lines 3641–3723. The worker's expanded factory body
also contains the balancing implementation associated with active
`balance_pgdat()` at lines 3501–3624; the exact boundaries are not separately
named in KALLSYMS, so this report does not claim complete parity for every
inlined reclaim sub-branch.

### Confirmed source omission and correction

The factory worker calls `psi_memstall_enter(&local_flags)` before the
`balance_pgdat` reclaim work and calls `psi_memstall_leave(&local_flags)` once
that work and its trailing snapshot handling finish. The exact calls are in
the saved `kswapd` raw body and pseudocode. Before this review, active
`mm/vmscan.c::kswapd()` had no matching bracket. Existing active PSI helper
declarations and implementations were already restored and independently
checked; the captured factory config has `CONFIG_PSI=y`.

Added the missing include and bracket to active `mm/vmscan.c`: a local
`unsigned long pflags`, `psi_memstall_enter(&pflags)` immediately before
`balance_pgdat()`, and `psi_memstall_leave(&pflags)` immediately after its
return. This preserves the factory ordering around the reclaim worker. No
other pre-existing changes in `mm/vmscan.c` were altered.

## Additional checked branch — worker wait/sleep cycle

The same factory `kswapd` export contains the inlined
`kswapd_try_to_sleep()`/`prepare_kswapd_sleep()` flow. The checked branch
prepares the kswapd wait entry, wakes any queued `pfmemalloc_wait` tasks, and
then either proceeds when failures reached the retry cap or scans managed
zones through the requested classzone using `zone_watermark_ok_safe()`. A
balanced/no-eligible-zone result clears the pgdat congested/dirty/writeback
bits. The prepare result controls isolation-cache reset, `wakeup_kcompactd()`
with the original allocation order, and `schedule_timeout(0x19)`. On early
wake, the worker restores classzone/order from the pending request; after a
completed short wait it repeats the sleep predicate, emits the kswapd sleep
trace, changes the per-cpu vmstat threshold around `schedule()`, or increments
the corresponding quick-watermark-hit event. The checked control flow maps to
active `prepare_kswapd_sleep()` at `mm/vmscan.c:3416–3444` and
`kswapd_try_to_sleep()` at `:3642–3723`; the watermark predicate and
kcompactd wake helper have their own bounded Image/source reports. No
discrepancy was found in this wait/sleep slice. The `0x19` timeout is retained
as an Image constant; no config-to-Image HZ binding is inferred here.

## Additional checked branch — kswapd reclaim budget and order reduction

Factory `kswapd` calls exact KALLSYMS `shrink_node` at
`0xffffff80083af724` from callsite `0xffffff80083ae500`, passing the node
pointer and the inlined scan-control object. Before the call, the expanded
body walks managed zones through the active classzone and accumulates each
zone's high watermark with a minimum contribution of `0x20` pages. This
matches `kswapd_shrink_node()`'s
`nr_to_reclaim += max(high_wmark_pages(zone), SWAP_CLUSTER_MAX)` at
`mm/vmscan.c:3454–3468` (`SWAP_CLUSTER_MAX=32`). The following order gate
compares reclaimed pages against `2 << order`; the active source expresses the
same threshold as `compact_gap(order)` and resets `sc.order` to zero when met
(`mm/vmscan.c:3476–3485`, `include/linux/compaction.h:68–87`). The later
pfmemalloc-waiter wake, freezer/stop gate, and priority reduction on
insufficient scanning or no progress map to `balance_pgdat()` at
`mm/vmscan.c:3583–3609`. No discrepancy was found in this bounded worker
slice. The scan-control object's complete compiled layout is not claimed.

## Hashes

- Factory evidence JSON: `0356fda2f978f6347d6ae0c8a92b9d0388f92635a435fed5a547c1b4d2d32ab3`.
- `kswapd` raw: `36930df90fe2e4ecda4455311389ad0c65f52c62e112dc81c2788a4618d23767`.
- `kswapd` pseudocode: `444bcdf1a38360002bec5c73116a6fb5d901d8c1f3f0a51d76a4d90116484d27`.
- `kswapd` xrefs: `9a41a308414339d4ed4e86e1c9f5356731f6749ef39db27df6cf22661d1ed472`.
- `kswapd_run` raw: `f70c58423e16b48d37cd482bfe471878b797b87fcc1eade7462aba56023fea8e`.
- `kswapd_run` pseudocode: `a82be99cbfbc5d03985ba0b3fb6f7def04c075f04e2cf7233bd3b31f71112b95`.
- `kswapd_run` xrefs: `4be7a50b6faa4ec4e9a6ac210a6946868f66f488832d8f15f09cf480c9d9c58e`.
- Active `mm/vmscan.c` after correction:
  `8345fa4f0523af655124e52645c0a71d816f8e57f9abf63cc9fa97b3f63b1f96`.
- Active PSI helper `kernel/sched/psi.c`:
  `3343832a48dae00c0b8308a4a71f02bc5fde5e7a7716d3324c71d4b00def483c`.
- Active declarations `include/linux/psi.h`:
  `7cfbbc18224319e82323b5ba2c45269a06f77a136ff07707621de974051fc6da`.

## Limits

This verifies static function bodies and the source correction only. It does
not establish that `kswapd_init` ran successfully, a waitqueue was woken, a
worker executed, reclaim freed memory, or PSI was enabled at runtime. The
expanded `balance_pgdat`/reclaim internals, compiled ABI/object equivalence,
and the wider allocator/GIC closure remain open. No build, test, config
generation, device access, boot, or flash was performed.
