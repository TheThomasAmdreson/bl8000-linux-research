# Factory `driver_deferred_probe_del()` — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS: `driver_deferred_probe_del` at `0xffffff800888568c`, called
from `device_del()` at `0xffffff80088809bc`.  
Active source: `drivers/base/dd.c:133–142`, SHA-256
`8947ab9fbc3c84e9816ef4c64cd6b827ba1873f949210be30320c5ff8f671134`.

## Saved Ghidra export

The saved Ghidra 12.2 project was queried once at the exact KALLSYMS entry
with `-readOnly -noanalysis`; no Image import or reanalysis was requested.
`driver-deferred-probe-del-image-evidence-20261214.json`, SHA-256
`d53fb7fa7fa80dc6b64115a1e7ec9c9a3334b304877669305ab440b5fcbdf01e`, records
38 raw instructions, pseudocode, and two incoming entry references. Ghidra's
auto-name is `FUN_ffffff800888568c`; factory KALLSYMS supplies the symbol.

## Branch comparison

The Image loads `dev->p`, takes `deferred_probe_mutex`, and tests the list
head at `dev->p + 0x88`. An empty list skips deletion. A nonempty list checks
the factory debug flag and may emit `Removed from deferred list`; it then
validates/unlinks the list node and resets both pointers to the head before
unlocking. This is the `list_empty()` / `dev_dbg()` / `list_del_init()` /
`mutex_unlock()` sequence in active `driver_deferred_probe_del()`.

The field offset is consistent with the factory `device_del()` call sequence
and active `struct device_private::deferred_probe` in `drivers/base/base.h`;
the Image's `dev->p` pointer is at `dev+0x8`. The separate successful-bind
caller comparison in `driver-bound-deferred-reprobe-image-source-review-20261213.md`
also observes removal and pointer reset under the same mutex.

No source discrepancy or patch was found. This closes the helper's empty vs.
nonempty removal branches at bounded source-semantic scope. It does not
establish that `device_del()` ran for MTU3 or that any retry occurred on a
particular boot. Deferred retry outcomes and #103/pstore are not inferred. No
build, test, config generation, device access, boot, or flash was performed.
