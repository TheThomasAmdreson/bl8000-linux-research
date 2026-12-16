# Factory USB boost provider source recovery — 2026-12-05

## Evidence and extraction

- Authority: exact factory Image
  `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`,
  base `0xffffff8008080000`.
- The embedded KALLSYMS table has 168096 symbols. The existing
  `analysis/scripts/extract_bl8000_kallsyms.py` recomputed and validated the
  marker offsets; selected USB boost symbols are in
  `usb-boost-kallsyms-20261205.txt`.
- The saved Ghidra 12.2 project was opened with `-noanalysis -readOnly`.
  Missing function entries were defined only in that disposable read-only
  session, using KALLSYMS-confirmed addresses. The database reported its
  changes discarded on close. Reusable helper:
  `analysis/scripts/DefineEntryAndExportFunctions.java`.
- Pseudocode exports: generic core
  `usb-boost-core-pseudocode-20261205.c`, platform initializer
  `usb-boost-platform-init-pseudocode-20261205.c`.
- SHA-256: core pseudocode
  `7c93757a4347399115f668bbee9e6f5d9bee19ca997875b74893b80a1d6ab412`;
  platform initializer
  `65b53a9b016a30b074ca5be3edfb7d3a57ebfe411390a255d59dd32cce5056e4`;
  selected KALLSYMS
  `e97c9be321498342c5aecfdee1491b7848d86acd4e9777e208140f90436e412d`.

## Factory observations

KALLSYMS gives the generic provider entry points:

| Function | VA | Observed role |
|---|---:|---|
| `usb_boost_set_para_and_arg` | `0xffffff8008ba5b88` | Copies up to four parameters and three action arguments into the per-type record; selects either no-op or boost callback based on parameter 0. |
| `usb_boost` | `0xffffff8008ba5d68` | Calls the installed all-types boost callback. |
| `usb_boost_by_id` | `0xffffff8008ba5dc8` | Calls the per-type function pointer after the Image's indirect-call/CFI guard. |
| `register_usb_boost_act` | `0xffffff8008ba5e38` | Stores the action callback by type and hold/release index. |
| `usb_boost_init` | `0xffffff8008ba5e50` | Initializes three per-type workqueue/control records, USB boost sysfs class/devices, and defaults. |
| `__usb_boost` | `0xffffff8008ba6574` | Dispatches IDs 0, 1, 2. |
| `__usb_boost_cnt` | `0xffffff8008ba6fdc` | Increments the disabled-trigger counter. |

The per-type stride observed in the Image is `0x218`. Type IDs 0/1/2 map to
`cpu_freq`, `cpu_core`, and `dram_vcore`. Each type has its own single-threaded
workqueue. The platform initializer at `0xffffff8009c75150` calls the generic
initializer, supplies three parameter/argument records, registers six hold
and release callbacks, initializes CPU DMA-latency and DDR OPP QoS requests,
reads the architecture cluster count, allocates a cluster-sized CPU-control
array, and returns success/failure from that allocation. Its KALLSYMS initcall
record is `__initcall_76_218_usbboost6`.

The local candidate
`sources/bl8000-linux-4.19/drivers/misc/mediatek/usb_boost/usb_boost.c` has
matching public API shape, IDs, `0x218`-compatible structure fields, workqueue
names, sysfs setup and init flow in the reviewed spans. Its `v1/usb_boost_plat.c`
also uses the same three categories and registers the six action callbacks.
These are bounded source comparisons, not full function parity. Exact
platform constants, helper bodies, sysfs error unwinds, work timing and
provider-wide call coverage remain to be checked against the Image.

## Reconstruction boundary

The factory Image confirms that MTP's optional `usb_boost()` call has a real
provider and a platform initcall; this dependency is not hypothetical. The
active tree currently has only `usb_boost.h`. The donor platform source also
requires `mt-plat/cpu_ctrl.h`/CPU user-limit APIs. Those declarations and the
corresponding target CPU-control implementation are absent from the active
tree; therefore adding just the donor provider would leave incomplete source
and Kbuild closure. Do not mask this with a stub: continue recovering the
MT6877 CPU-control/QoS dependency from factory Image evidence, then wire the
provider and platform actions together. The existing active PPM/QoS files do
not by themselves prove that dependency closed.

No kernel source provider implementation was imported in this pass. No build,
test, boot, flash or device operation was performed.

## Exact MT6877 platform parameters recovered from Image data

The initializer's pointer arguments were checked against raw bytes in the same
Image, using its linked base `0xffffff8008080000` (file offset = VA minus
base). At `0xffffff8009e84c04`, the three four-word parameter arrays are each
`{1, 5, 500, 0}`. Their corresponding three-word action arguments are at
`0xffffff8009e84be0`, `...4bec`, and `...4bf8`:

| Type ID | Parameter VA / words | Action argument VA / words | Interpreted hold value |
|---:|---|---|---|
| 0 (`cpu_freq`) | `0xffffff8009e84c04`: `{1,5,500,0}` | `0xffffff8009e84be0`: `{2500000,-1,-1}` | minimum set to 2,500,000; no maximum override |
| 1 (`cpu_core`) | `0xffffff8009e84c14`: `{1,5,500,0}` | `0xffffff8009e84bec`: `{4,-1,-1}` | request four CPUs; remaining arguments unused |
| 2 (`dram_vcore`) | `0xffffff8009e84c24`: `{1,5,500,0}` | `0xffffff8009e84bf8`: `{0,-1,-1}` | DDR OPP value 0; remaining arguments unused |

This confirms the constants in the donor's MT6877 `usb_boost_plat.c` against
the factory binary, rather than relying on the donor's `CONFIG_MACH_MT6877`
branch. The raw Image words are retained by offset in this note; these values
close only the platform-parameter table. The six callback bodies and QoS
request setup were audited separately below.

## Factory callback-body parity pass (2026-12-06)

Extracted the six callback bodies from exact Image source-byte ranges using
`analysis/scripts/export_usb_boost_callbacks.py`; retained listing:
`usb-boost-callbacks-stock-disassembly-20261206.s`, SHA-256
`e2427aae7b41651f588570478030ac06a25daaa860301beeb667905877cca219`.
The utility verifies the Image SHA-256 before decoding. Function boundaries
come from adjacent factory KALLSYMS entries, and all six instruction streams
were decoded as little-endian AArch64.

The platform initcall stores CFI jump-table addresses, not direct callback
body addresses. Factory KALLSYMS labels those entries with `.cfi_jt`; raw
branch instructions resolve each to the corresponding body:

| Installed CFI entry | Callback body | Exact Image behavior |
|---:|---:|---|
| `0xffffff800925e5e4` | `freq_hold` `0xffffff8008ba6ff0` | For each cluster, writes `{arg->arg1,-1}` into an 8-byte `cpu_ctrl_data`; calls `update_userlimit_cpu_freq(6, cluster_num, freq_to_set)`; returns 0. |
| `0xffffff800925e5ec` | `freq_release` `0xffffff8008ba7054` | Fills `cluster_num * 8` bytes with `0xff` using `memset`; calls the same CPU-limit API with kicker 6; returns 0. |
| `0xffffff800925e5f0` | `core_hold` `0xffffff8008ba70a8` | Calls `pm_qos_update_request(&pm_qos_req, 50)`; returns 0. |
| `0xffffff800925e5f8` | `core_release` `0xffffff8008ba70cc` | Calls `pm_qos_update_request(&pm_qos_req, -1)`; returns 0. |
| `0xffffff800925e5f4` | `vcorefs_hold` `0xffffff8008ba70f0` | Calls `mtk_pm_qos_update_request(&pm_qos_emi_req, 0)`; returns 0. |
| `0xffffff800925e5e8` | `vcorefs_release` `0xffffff8008ba7114` | Calls `mtk_pm_qos_update_request(&pm_qos_emi_req, 16)`; returns 0. |

Direct-call targets resolve in the factory KALLSYMS inventory to
`update_userlimit_cpu_freq` (`0xffffff8008a74334`), `memset`
(`0xffffff800808c580`), `pm_qos_update_request` (`0xffffff80082a1de0`), and
`mtk_pm_qos_update_request` (`0xffffff80086cfb70`). The update-userlimit
kicker value 6 is `CPU_KIR_USB` in the donor enum. Its `cpu_ctrl_data` size is
confirmed independently by the Image's `cluster_num << 3` allocation and
memset lengths. The local donor callback source matches the observed
field-write/clear loops, QoS request pointer use, argument values, call order,
and return values in these six bounded functions.

The factory platform initcall also directly calls `pm_qos_add_request`
(`0xffffff80082a1bcc`) with request class 1 and default `-1`, and
`mtk_pm_qos_add_request` (`0xffffff80086cf500`) with request class 4 and
default 16. This matches the MT6877 candidate's `PM_QOS_API_V1` branch for
CPU DMA latency plus its MTK DDR OPP request. These are exact Image matches
for the audited callbacks and request setup, not full parity for the generic
USB boost engine, QoS providers, or CPU-control subsystem. The platform source
`sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/usb_boost/v1/usb_boost_plat.c`
is now staged in the active tree. It remains byte-identical to the local donor
(SHA-256 `8d52412de94e233dfdc41921a1cf2893413928a2f8ca4408cbe6a5b4a3b80bb1`);
the six callbacks and audited initializer behavior are bounded matches, while
remaining compiler-selected/module-exit details and transitive providers are
not full source parity. It is intentionally not wired into Kbuild yet. The
active dependency gap remains open.

## Generic provider neighbor functions (2026-12-06)

The saved factory Ghidra project was reopened with `-noanalysis -readOnly`;
the existing analysis was used to export the bounded VA range
`0xffffff8008ba5b80..0xffffff8008ba7140`. Retained decompiler output:
`usb-boost-core-neighbor-functions-pseudocode-20261206.c`, SHA-256
`4c70e9fff977ba52e5244c5577a4cef1f6f78c2fe78e844062474a85ec66bbf1`.
It contains helper functions alongside the public USB-boost API and the
already-extracted callback bodies. The anonymous helpers include
parameter/argument storage (stride `0x218`, at most four parameters), global
boost dispatch, generic initializer state for `cpu_freq` and `cpu_core`,
sysfs attribute handling over the per-type record, and a 100,000-iteration
timing loop. `0xffffff8008ba6664` is the large attribute handler: it maps
three device state pointers to type IDs and handles record parameter/action
fields and controls. Its exact source name and full `struct usb_boost` field
mapping remain open; do not infer them solely from decompiler local names.
This adds function-level evidence but does not close generic provider parity,
error unwinds, or Kbuild closure.

## Sysfs attribute handler and record index map (2026-12-06)

The saved Listing resolves both callback pointers written by the initializer:
the `0xffffff80092674b8` branch target is
`attr_store` at `0xffffff8008ba6904`; the
`0xffffff8009273cc0` branch target is `attr_show` at
`0xffffff8008ba6664`. The CFI entry Listing is retained in
`usb-boost-attr-cfi-entry-instructions-20261206.txt` (SHA-256
`72936a31ef1bc144d36e3a880df4e23acdea59a44df0cfa81c55eb78c33c59c8`).
The store body was defined only in the disposable read-only Ghidra session and
exported as `usb-boost-attr-store-pseudocode-20261206.c` (SHA-256
`d0c67e40fc6d03910953dc8b1eab98f0007afc7d4c1112bbad38db09f7cf44b5`).

Factory `usb_boost_init` writes 12 attribute records per device at `0x20`
stride, mode `0x0100` (octal `0400`), with the above show/store handlers.
`attr_show` and `attr_store` compare an attribute pointer against those
12 per-device slots. The `0x218` per-type record stride and attribute array
base at `para_base - 0x180` match the donor's `control_ops` followed by
12 `device_attribute` records; the 12 slots map in order to `enable`,
`timeout`, `poll_intval`, `raw`, `para_rx_maxid`, `cmd`, `ro_ref_time`,
`ro_is_running`, `ro_work_cnt`, `arg1`, `arg2`, `arg3`.

The exact factory store behavior matches the donor at the audited function
boundary: enable toggles the per-ID dispatch pointer and stores parameter 0;
timeout, polling interval, raw, and three action args are stored; the
`para_rx_maxid` and RO attributes have no effective store action; `cmd`
implements the seven observed commands (boost, overhead tests, info dump, and
normal/empty/counter global hooks). Parsed numeric conversion's return value
is not checked before the switch, matching the donor's ignored `kstrtol`
status. The `cmd` and show format strings/branches are consistent with the
candidate. This is strong bounded function parity, not a proof of every
generic provider function, complete source provenance, or full module parity.

## Worker path and provider source staging (2026-12-06)

`usb_boost_init` stores the work callback CFI entry `0xffffff8009268170`,
whose Listing branch resolves to factory body `0xffffff8008ba632c`. The
body was defined only in the disposable read-only session and exported as
`usb-boost-work-pseudocode-20261206.c`. It confirms: set `is_running`, set
`request_func` to no-op, increment work count, run HOLD, loop while enabled
and before timeout, repeat HOLD only when raw mode is nonzero, sleep for
poll interval (milliseconds), then RELEASE, restore the queue request
callback, and clear running. Exact per-record field evidence is consistent
with the donor struct and retained Image record stride `0x218`: parameters
at record `+0x190` (`enable`, `timeout`, poll, raw), work at `+0x1a0`, ID at
`+0x1d8`, device at `+0x1e0`, running at `+0x1ec`, work count at `+0x200`,
action args at `+0x204`, and request function at `+0x210`. Lockdep-enabled
`work_struct` size explains the observed 0x30-byte work field. Timeout is
compared in whole seconds; elapsed `>= timeout` exits the loop. These offsets
also agree with the sysfs store/show accesses and `0x218` cluster stride.

With the generic initializer, store/show, worker, dispatch, and platform
callback boundaries now checked against the factory Image, the donor generic
provider has enough bounded behavior parity to stage as a reconstruction
candidate. Added
`sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/usb_boost/usb_boost.c`;
it is byte-identical to the local donor source (SHA-256
`8dc2bad2dd4da15c122719b11a7fa6a435934a7e2ffb0534adb762cac7d23520`). This
is staged source, not a claim of independent source provenance: generic
helpers, compiler/config parity, all error paths and module metadata still
need audit. It remains unwired in Kbuild pending CPU-control/QoS dependency
closure and full boot-path static audit. No build/test/device operation.
