# Factory `fw_devlink_resume()` retry handoff — Image/source review

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Active source:
`sources/linux-4.19.191-stock-reconstruction/drivers/base/core.c`, SHA-256
`eb1ee88663ebe01a35ca9b14ba7ce3220a912e948e86aed64c683658eb822f71`.
KALLSYMS: `fw_devlink_pause` at `0xffffff800887eff4` and
`fw_devlink_resume` at `0xffffff800887f034`; the latter body ends at
`0xffffff800887f154`, before `device_link_add_missing_supplier_links()` at
`0xffffff800887f158`.

## Evidence facets

The saved raw listing `fw-devlink-pause-resume-stock-disassembly-20261201.s`
is SHA-256
`d18a6d18bdee6174fd71da49a4531de8d186a8c2309af2200dd38c02b6af0539` and
already contains both functions. Before this follow-up, no function-level
pseudocode or incoming-reference export was indexed for either address. A
single Ghidra 12.2 `-readOnly -noanalysis` batch query against the saved
project exported only those missing facets for both entries; no Image import,
analysis or raw-listing re-export was needed. Canonical JSON:
`fw-devlink-pause-resume-image-refs-pseudo-20261213.json`, SHA-256
`c2278a2ede8acd23c199bbcb74f220672e3b85d84d37157791bc77a76a9d8626`.

The decompiler produced both bodies without errors. `fw_devlink_pause()` has
two database incoming references (one call from
`0xffffff8009c81c44`, one data reference); `fw_devlink_resume()` likewise
has a call from `0xffffff8009c81c60` and one data reference. These call sites
are adjacent in the factory `of_platform_default_populate_init()` route; the
other references are retained but are not assigned further behavior here.
As usual, database xrefs cover recorded references, not arbitrary computed
addresses.

## Resume transition and retry ordering

The no-argument function uses `defer_fw_devlink_lock` at
`0xffffff8009e285d0`, `defer_fw_devlink_count` at
`0xffffff800a192b40`, and the global `deferred_fw_devlink` list at
`0xffffff8009e285f0`. The local `probe_list` is a stack `list_head`.

| Factory Image offsets / branch | Observed behavior | Active source correspondence |
|---|---|---|
| `0x7ff060–0x7ff078` | Lock; zero count enters the `WARN`/unmatched-resume path; otherwise decrement the nesting count | `core.c:1295–1302` |
| `0x7ff07c–0x7ff080` | If the decremented count remains nonzero, bypass link reconciliation and list drain | `core.c:1302–1303` |
| `0x7ff080` | On transition to zero, call `device_link_add_missing_supplier_links()` while holding the fw_devlink mutex | `core.c:1305` |
| `0x7ff084–0x7ff0bc` | If the global deferred list is nonempty, splice it to the tail of local `probe_list`, then reinitialize the global head. Empty list leaves the local list empty | `list_splice_tail_init(&deferred_fw_devlink, &probe_list)`, `core.c:1306` |
| `0x7ff0d0–0x7ff0d8` | Release the mutex before traversing devices | `core.c:1308` |
| `0x7ff0dc–0x7ff12c` | Safe forward walk of the local list, preserving the cached next entry; validate/unlink each `links.defer_sync` node, self-initialize it, recover `dev` by subtracting node offset `0xf0`, then call `bus_probe_device(dev)` | `core.c:1315–1318` |
| `0x7ff130–0x7ff150` | Continue with the saved next node until local-list head is reached | `list_for_each_entry_safe()` loop at `core.c:1315–1318` |
| `0x7ff0c0–0x7ff0d0` | Warn on an unmatched resume, then use the common unlock path | `WARN(true, ...)` / `goto out`, `core.c:1296–1299,1307–1308` |

The explicit Image list writes match `list_splice_tail_init()`: preserve the
global list order at the local list tail, then reset the global list to empty.
The per-device pass matches `list_del_init()` followed by `bus_probe_device()`
outside the mutex. The Image and active source agree in branch order, lock
scope, list order, `dev+0xf0` node recovery and retry call. No discrepancy or
source edit is indicated.

## Meaning and limits for the USB probe chain

This is the population-time fw_devlink resume queue. It is distinct from the
ordinary deferred-probe list used when `really_probe()` receives
`-EPROBE_DEFER`; that separate path releases probe devres and later retries
through `deferred_probe_work_func()`. It is also important that
`fw_devlink_resume()` is **not necessarily the first `bus_probe_device()`
dispatch** for a node: `device_add()` calls that function after its
fw_devlink hook even while parsing is paused. The paused hook adds the device
to `deferred_fw_devlink` and marks a mandatory supplier wait; the subsequent
`really_probe()` supplier gate can return `-EPROBE_DEFER` before entering the
driver's probe callback. After population, `fw_devlink_resume()` parses the
missing supplier links, drains the population-time queue and dispatches
`bus_probe_device()` again outside the mutex. Active source comments
`core.c:1242–1252` describe this deferral/retry contract, and the factory
`device_add()`/`really_probe()` edges are separately reviewed in
`device-add-fw-devlink-before-probe-image-source-review-20261212.md` and
`really-probe-image-source-review-20261212.md`.

Thus this review closes the population-time re-dispatch ordering, not the
first MTU3 driver callback or its first resource lookup. It does not establish
that MTU3 was present on the list, that a required provider was bound, or
which resource first returned `-EPROBE_DEFER` on any run.

The exact final LK FDT and runtime supplier-list/provider-slot state at the
first MTU3 attempt are still unknown. Those facts would be needed to identify
a historical boot's particular provider failure; they are not required to
compare this factory Image implementation to the reconstructed source. The
factory-source conclusion here uses no #103 result. Static only; no build,
test, config generation, device action, boot or flash was performed.
