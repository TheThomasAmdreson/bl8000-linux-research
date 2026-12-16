# Deferred-probe worker — factory Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/base/dd.c`, SHA-256 `8947ab9fbc3c84e9816ef4c64cd6b827ba1873f949210be30320c5ff8f671134`.  
Scope: one retry edge, active deferred-list entry → `bus_probe_device()`.

## Evidence and retained facets

Factory KALLSYMS resolves `deferred_probe_work_func` to VA
`0xffffff80088870a0`, ending at `0xffffff8008887198`; the exact symbol and
adjacent entries are retained in
`device-attach-driver-stock-kallsyms-lookup-20261212.txt` (SHA-256
`ed75b0ecd30bb6661baeb7c154a0d0203f06d7c0d9b6be6ba454d81dacdd6d47`). The
raw AArch64 listing is
`deferred-probe-worker-stock-disassembly-20261203.s` (SHA-256
`fe0770195a54b48db48a06b3b0e55dc56c4183b09ba175487b27bf6941ab12cf`).
It covers the bounded body `0xffffff80088870a0..0xffffff8008887198`.

No standalone xref table or pseudocode export is retained for this address;
neither is needed to compare this function's bounded retry body. The exact
KALLSYMS entry establishes the function identity, and the raw listing exposes
the tested loop and direct call. Callers, computed references and all uses of
the worker object are outside this review.

## Checked Image control flow vs active source

At entry the Image locks `deferred_probe_mutex` and tests the active-list head.
For each entry it obtains the `device_private` object, reads its `device` at
`private + 0x10`, unlinks and self-initializes the deferred-list node, then
takes a device reference. It drops the mutex before calling
`device_pm_move_to_tail(dev)`, emits the retry debug message, and calls
`bus_probe_device(dev)`. It then reacquires the mutex, drops the temporary
device reference, and repeats until the active list is empty; it unlocks on
exit. The `CONFIG_DEBUG_LIST` validation branch around unlinking is present in
the Image listing and does not change the list transition.

This matches active `drivers/base/dd.c:71–117`: lock/list loop, recovery of
`private->device`, `list_del_init`, `get_device`, unlock around the probe path,
PM-list reorder, retry log, `bus_probe_device`, relock, `put_device`, and final
unlock occur in the same order. No confirmed Image/source discrepancy or
source patch was found. The direct-callee addresses are consistent with the
saved Image symbol/target mappings in
`android-sync-state-driver-core-source-gap-20261201.md`.

## Meaning and limits for MTU3

The earlier MTU3/Image review shows a PHY lookup error can reach the driver
core's deferred-probe queue, and this worker retries devices already on its
active list through `bus_probe_device()`. This closes the static worker-body
edge only. It does not identify which supplier success triggered the move
from pending to active, prove that a particular T-PHY provider was ready, or
attribute the historical #103 retry to a particular final FDT. Those runtime
facts are not required for source reconstruction. No build, test, config
generation, device action, boot, or flash was performed.
