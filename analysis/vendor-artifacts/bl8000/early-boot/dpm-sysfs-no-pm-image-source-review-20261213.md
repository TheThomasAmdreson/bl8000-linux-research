# Factory PM “no PM required” gate — Image/source review (2026-12-13)

## Scope and evidence

Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`,
SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

Read-only exports from the saved Ghidra project:

| Factory function | Image VA | Saved evidence |
|---|---:|---|
| `dpm_sysfs_add` | `0xffffff8008890930` | `dpm-sysfs-add-image-export-20261213.txt` (SHA-256 `61769fb720bbe1ef8791f79cf8ddd11eb9251643e77deb5f8b9d0d722014592e`); xrefs `dpm-sysfs-add-image-xrefs-20261213.tsv` |
| `device_pm_add` | `0xffffff8008896ad4` | `device-pm-add-image-export-20261213.txt` (SHA-256 `2880541f0bc0ce7eddcb192761d92a1611e62bbf02645190f88be29b288b3913`); xrefs `device-pm-add-image-xrefs-20261213.tsv` |
| `device_pm_remove` | `0xffffff8008896dd0` | `device-pm-remove-image-export-20261213.txt` (SHA-256 `1ec713688ee2a0123ecf3a9bc6d355840868963af5acf0024a888f00a33e76b6`); xrefs `device-pm-remove-image-xrefs-20261213.tsv` |
| auto-named wakeup-source sysfs wrapper | `0xffffff800889e480` | `pm-wakeup-source-sysfs-wrapper-image-export-20261213.json`; raw `.s`, pseudocode `.c`, and entry-xrefs `.tsv` with the same `pm-wakeup-source-sysfs-wrapper` stem |
| auto-named wakeup-source device creator | `0xffffff800889e394` | `pm-wakeup-source-device-create-image-export-20261213.json`; raw `.s`, pseudocode `.c`, and entry-xrefs `.tsv` with the same `pm-wakeup-source-device-create` stem |
| `cpu_device_create` | `0xffffff800888a530` | `cpu-device-create-image-export-20261213.json`; raw `.s`, pseudocode `.c`, and entry-xrefs `.tsv` with the same `cpu-device-create` stem |
| `wakeup_sources_sysfs_init` | `0xffffff8009c5fddc` | `wakeup-sysfs-init-image-export-20261213.json`; raw `.s`, pseudocode `.c`, and entry-xrefs `.tsv` with the same `wakeup-sysfs-init` stem |

The saved exports contain raw instructions and decompiler pseudocode. Each
function was checked at entry and through its early-return branch; the xref TSVs
are retained for caller context. Relevant active source is
`drivers/base/power/sysfs.c::dpm_sysfs_add()` and
`drivers/base/power/main.c::{device_pm_add,device_pm_remove}()`.

## Factory branch

All three factory functions load a byte at `dev + 0x12c` and test bit 7:

- `dpm_sysfs_add`: `0xffffff8008890940` `ldrb w8,[x0,#0x12c]`, then
  `0xffffff8008890944` `tbnz w8,#7,0xffffff8008890a20`; the target returns
  zero without creating PM sysfs groups.
- `device_pm_add`: `0xffffff8008896ae4` loads the same byte, then
  `0xffffff8008896ae8` returns before callback checks/list insertion when bit 7
  is set.
- `device_pm_remove`: `0xffffff8008896ddc` loads the same byte, then
  `0xffffff8008896de0` returns before PM list, wakeup, runtime-PM and callback
  cleanup when bit 7 is set.

The corrected candidate layout places `struct device::power` at `dev + 0x128`,
so this is byte 4 of `struct dev_pm_info`. Existing bitfields occupy bits 0–6
(`can_wakeup`, `async_suspend`, `in_dpm_list`, `is_prepared`, `is_suspended`,
`is_noirq_suspended`, `is_late_suspended`). The factory bit 7 therefore
requires a field before `early_init`. The nearby Xiaomi comparison tree labels
that field `no_pm` and supplies the same helper and three gates; this
corroborates the name/API, while the BL8000 Image is authoritative for the bit
and behavior.

The additional `dpm_sysfs_add()` tail at `0xffffff80088909cc` calls
`0xffffff800889e480`. That wrapper returns success if `dev->power.wakeup` is
NULL or its `wakeup_source->dev` is already set; otherwise it calls
`0xffffff800889e394`. The latter allocates a `0x3b8`-byte device, calls
`device_initialize()`, fills the class/parent/group/release/driver-data fields,
sets bit 7 at the new device's `+0x12c`, names it with the factory string
`"wakeup%d"` and the wakeup-source ID, and calls `device_add()`. On error it
calls `put_device()`; on success the wrapper stores the created device in the
wakeup-source object at `+0xc0`. These branches map to
`pm_wakeup_source_sysfs_add()` and `wakeup_source_device_create()` in the
comparison source. The raw Image confirms the behavior and data; the stripped
Image KALLSYMS independently resolves the entries as
`pm_wakeup_source_sysfs_add` and `wakeup_source_sysfs_add` respectively.

## `device_add()` caller error edge and PM-list routines

Factory `device_add()` starts at Image offset `0x7ffad0` (VA
`0xffffff800887fad0`). Its saved raw listing calls factory
`dpm_sysfs_add` (`0xffffff8008890930`) at offset `0x7fff2c`; the immediately
following `cbz w0` at `0x7fff34` sends success to `device_pm_add` at
`0x8000c0`. A nonzero result falls through to the `bus_remove_device` unwind
at `0x7fff3c`, then removes earlier sysfs attributes/links and deletes the
kobject. This matches active `drivers/base/core.c` `device_add()` around
`bus_add_device()` / `dpm_sysfs_add()` and labels `DPMError` through
`AttrsError` (source lines 2587–2593 and 2643–2650). Thus the factory no-PM
branch returns success and proceeds to `device_pm_add()`; its matching bit-7
gate leaves the device out of the PM list.

The full saved `device_pm_add()` body (`0xffffff8008896ad4..0xffffff8008896bcf`)
also matches active `drivers/base/power/main.c`: optional debug message,
`device_pm_check_callbacks()`, PM-list mutex, prepared-parent warning, list
insertion, `in_dpm_list` bit set, and unlock. The full
`device_pm_remove()` body (`0xffffff8008896dd0..0xffffff8008896ea3`) matches
completion signaling, list removal/bit clear under the same mutex, wakeup
disable, runtime-PM removal, and callback check, after its no-PM gate. The
factory raw/pseudocode/xrefs for both full functions are in the exports listed
above. This closes their PM-list routine semantics at bounded scope.

The factory caller then removes the latency-tolerance group and unwinds the
earlier wakeup/runtime/main groups if this helper fails. The active reconstruction
had omitted this tail, its error label, the `power.h` declarations/stub, the
`wakeup_stats.c` source file and its `CONFIG_PM_SLEEP` Makefile object. Restored
those pieces using the nearby 4.19 tree's source after matching the two helper
bodies and caller/error ordering to BL8000 Image. This restores the reviewed
static route. The factory wakeup attribute-group and attribute-pointer tables
have since been exported and compared with the active source. Individual
callback bodies and full class-object internals remain open.

Follow-up verified both of those remaining path facts. Factory KALLSYMS names
`wakeup_sources_sysfs_init` at `0xffffff8009c5fddc`; its Image body calls the
class-creation helper with a NULL built-in owner and the factory string
`"wakeup"`, stores the returned class pointer and returns the encoded error
only for an error pointer. Initcall descriptor `0x01cb8208` places its CFI
thunk at level 2/order 64/214. This matches the copied source's
`class_create(THIS_MODULE, "wakeup")` and `postcore_initcall` for the built-in
kernel.

The other factory flag producer is exact KALLSYMS `cpu_device_create` at
`0xffffff800888a530`. It allocates a `0x3b8`-byte device, initializes it,
assigns parent, class-group argument, release and driver-data fields, sets bit
7 at `dev+0x12c`, formats the name through `kobject_set_name_vargs()`, and
calls `device_add()` with `put_device()` error cleanup. This maps to active
`drivers/base/cpu.c::__cpu_device_create()` plus the public varargs wrapper;
the missing `device_set_pm_not_required(dev)` call is now restored. Together
with the wakeup-source producer, these are the two `device_set_pm_not_required`
call sites in the close comparison tree. This closes the producer finding at
these reviewed call sites, without asserting that no other computed flag
writes exist in the Image.

## Active-tree correction

The active reconstruction lacked bit 7 and all three early exits. Restored the
`no_pm` bitfield and `device_pm_not_required()` /
`device_set_pm_not_required()` helpers, then added the verified early exits to
`dpm_sysfs_add()`, `device_pm_add()`, and `device_pm_remove()`. Also restored
the Image-matched wakeup-source helper call/unwind, the helper declarations,
`wakeup_stats.c`, and its `CONFIG_PM_SLEEP` Kbuild entry. The changed paths are
`include/linux/pm.h`, `include/linux/device.h`, `drivers/base/power/sysfs.c`,
`drivers/base/power/main.c`, `drivers/base/power/power.h`,
`drivers/base/power/Makefile`, and the restored
`drivers/base/power/wakeup_stats.c`, plus `drivers/base/cpu.c` for the verified
CPU-device flag producer.

No build, generated config, test, or device operation was performed. The field
name is supported by the close-tree API convention, not recoverable as a
string from this stripped Image. Both producer paths found in the comparison
tree (`wakeup_source_device_create()` and `cpu_device_create()`) now have
factory-checked behavior and active-source parity. This does not rule out
other computed flag writes or close the entire `device_add()` error path.

## Active source hashes after the minimal correction

- `include/linux/pm.h`: `da4f57b8558a566e2c13b810b3ea00245099e1dd04a2ffabd25b42ccd209658c`
- `include/linux/device.h`: `8d2513a1ee3e516a0702077a31104027ab92bb6f209f0d5a90a9a9071ba0efe9`
- `drivers/base/power/main.c`: `3938fdf07312bdc5739400878abf0764ef5db77df6bc48fc350572f86fa6f6fa`
- `drivers/base/power/power.h`: `42f016b43248140afb5f1c700ef95e81e43b427c46d967232da86a3b668e058f`
- `drivers/base/power/Makefile`: `db3eee8bd58215afaae6aa14e037be6e002afe0cb3054eaa4e0e215c2961dc42`
- `drivers/base/power/sysfs.c`: `5b9c979ed33939a6905ace55aee3a9c7a64603232764552e9ac514f308977974`
- `drivers/base/power/wakeup_stats.c`: `288fedcc6cefbc51ad22f65ae2f136f8143d3e0f2e46f5f7ae98241c88d99811`
- `drivers/base/cpu.c`: `71b3d25c239da4d1f36ef2c9053dea4cc99056708667a5491f6f00bcd49fc8d3`

Static review only. No runtime behavior or #103 attribution is inferred.

## Factory wakeup attribute tables — 2026-12-13

The saved Ghidra 12.2 project was queried once with `-readOnly -noanalysis`;
the only missing facet was initialized data for the group and attribute-pointer
tables. Export: `wakeup-sysfs-tables-image-20261213.tsv`, SHA-256
`7df029e2aac78d99043ac0254a9380df1d3fdc37f92a6af98c3738e39cc91427`. The
factory Image SHA-256 remains
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

Factory data at `wakeup_source_groups` VA `0xffffff8009e29c90` is a one-element
NULL-terminated array pointing to `wakeup_source_group` at
`0xffffff8009a9b680`. Reading the `struct attribute_group` according to the
active `include/linux/sysfs.h` layout shows NULL `name`, `is_visible`, and
`is_bin_visible`, `attrs = 0xffffff8009e29ca0`, and NULL `bin_attrs`. The
attribute array at that address has ten non-NULL pointers followed by NULL,
in this order: `name`, `active_count`, `event_count`, `wakeup_count`,
`expire_count`, `active_time_ms`, `total_time_ms`, `max_time_ms`,
`last_change_ms`, `prevent_suspend_time_ms`. Every pointed `struct device_attribute`
has mode `0x0124` (octal `0444`) and a NULL store callback. The Image pointer
values for the show callbacks are retained in the TSV.

This matches active `drivers/base/power/wakeup_stats.c`: the `DEVICE_ATTR_RO`
declarations and `wakeup_source_attrs[]` / `ATTRIBUTE_GROUPS(wakeup_source)`
produce the same names, order, read-only permissions, and group shape. No
table-level discrepancy or source edit is indicated. This comparison does not
prove callback semantics from names alone; those bodies are handled in the
following subsection. The PM checklist row stays Partial because broader
class and `device_add()` error paths remain open.

## Factory wakeup show callbacks — 2026-12-13

The table's ten callback pointers were resolved in one further read-only Ghidra
batch. The CFI entry stubs at `0xffffff80092747e8`, `0xffffff8009273e8c`,
`0xffffff8009274370`, `0xffffff8009273c58`, `0xffffff8009274510`,
`0xffffff8009273f20`, `0xffffff8009274030`, `0xffffff8009274b18`,
`0xffffff8009274964`, and `0xffffff80092748fc` each contain a direct
unconditional branch to its corresponding handler. The resolved KALLSYMS names
and handler VAs are retained in `wakeup-show-kallsyms-lookup-20261213.txt`;
the thunk instructions and incoming data references are in
`wakeup-show-thunks-image-20261213.txt`. Ghidra's batched full function export
with raw instructions, entry xrefs, and pseudocode is
`wakeup-show-functions-image-evidence-20261213.json`.

Factory KALLSYMS resolves the handlers as `name_show` at
`0xffffff800889e4dc`, `active_count_show` at `0xffffff800889e50c`,
`event_count_show` at `0xffffff800889e53c`, `wakeup_count_show` at
`0xffffff800889e56c`, `expire_count_show` at `0xffffff800889e59c`,
`active_time_ms_show` at `0xffffff800889e5cc`, `total_time_ms_show` at
`0xffffff800889e638`, `max_time_ms_show` at `0xffffff800889e6ac`,
`last_change_ms_show` at `0xffffff800889e724`, and
`prevent_suspend_time_ms_show` at `0xffffff800889e770`. Each handler obtains
the wakeup-source pointer from `dev->driver_data` (`dev+0xb8`) and calls exact
KALLSYMS `sprintf` at `0xffffff8009237e48`; the time callbacks call exact
KALLSYMS `ktime_get` at `0xffffff80082d1468` on their active branches.

The reviewed counter callback offsets in `struct wakeup_source` are
`active_count +0xa0`, `event_count +0x98`, `wakeup_count +0xb8`, and
`expire_count +0xb0`, formatted as `%lu\n`. Time handlers read
`total_time +0x70`, `max_time +0x78`, `last_time +0x80`,
`start_prevent_time +0x88`, and `prevent_sleep_time +0x90`; the Image divides
nanoseconds by 1,000,000 before `%lld\n` output. `active_time_ms_show` returns
zero unless the active bit at `ws+0xc8` is set, then computes `now-last_time`.
`total_time_ms_show` adds that active interval to total time when active.
`max_time_ms_show` takes the greater of stored maximum and current active
interval. `last_change_ms_show` converts `last_time`. The prevent-suspend path
adds `now-start_prevent_time` only when both low state bits (active and
autosleep-enabled) are set. `name_show` prints `ws->name` with `%s\n`.

These branches and fields match the active source callbacks in
`drivers/base/power/wakeup_stats.c` (lines 23–111); the candidate
`struct wakeup_source` declaration in `include/linux/pm_wakeup.h` orders the
fields consistently with the factory offsets. No callback-level source
discrepancy or patch was found. This is source-level semantic comparison; no
compiled object parity is claimed. The PM checklist row remains Partial because
full class internals and broader `device_add()` error/unwind coverage remain
open. No runtime/pstore or #103 inference is used.
