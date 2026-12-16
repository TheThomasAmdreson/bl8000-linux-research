# Factory `driver_bound()` deferred-probe trigger — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Function: KALLSYMS `driver_bound`, VA `0xffffff8008885c00`, Image offset
`0x805c00`.  
Active source: `drivers/base/dd.c`, SHA-256
`8947ab9fbc3c84e9816ef4c64cd6b827ba1873f949210be30320c5ff8f671134`.

## Saved Ghidra evidence

The saved Ghidra 12.2 project was queried once with
`-readOnly -noanalysis` for the one missing function at the success-bind call
target. No Image import or reanalysis was performed. The exported Ghidra
function object is named `FUN_ffffff8008885c00`; factory KALLSYMS independently
identifies that entry as `driver_bound`.

- Canonical JSON, raw instructions, entry xrefs and pseudocode:
  `driver-bound-function-image-evidence-20261213.json`, SHA-256
  `213e55c41dfd70e754e2264ee8cb0c91ada79d932f76c749554f12fbd51b2a49`.
- Searchable listing: `driver-bound-function-image-evidence-20261213.s`, SHA-256
  `6a916ef3225294375c77d10a0e8e61b07f5a5539e66164c409482abb82e0b451`.
- Pseudocode: `driver-bound-function-image-evidence-20261213.c`, SHA-256
  `fb5e103db6acd531da5dd0ed029cc5b28b9e6cf1b2fd432d0ef9358e3a18a19e`.
- Incoming refs: `driver-bound-function-image-evidence-20261213-xrefs.tsv`,
  SHA-256 `0a8f8d467518c731716e45a6e790f425532adb2a22d706b04bb3c13f230a8b18`.
- Exact target map: `driver-bound-kallsyms-targets-20261213.txt`, SHA-256
  `50a4dd93a42815b5ec64fd265a249c47e9c31700888bbd3537f0abb8176d932c`.

The function spans `0xffffff8008885c00..0xffffff8008885de7` (122
instructions). Ghidra records four entry references: three calls, including
the successful `really_probe()` call at `0xffffff8008886540`, and one data
reference. This is the ReferenceManager result; computed or unrecorded refs
are not excluded.

## Checked success-bind and retry branches

The factory body matches `driver_bound()` at active `drivers/base/dd.c:324–352`
and the inline `driver_deferred_probe_trigger()` at `dd.c:159–180`:

1. It checks `dev->p` and whether `dev->p->knode_driver` is already attached.
   An existing binding takes the warning-and-return path; otherwise execution
   continues. This matches `device_is_bound()` and the early return.
2. The optional bound-device debug record is followed by
   `klist_add_tail(&dev->p->knode_driver,
   &dev->driver->p->klist_devices)` at Image `0xffffff8008885c40`, then
   `device_links_driver_bound(dev)` at `0xffffff8008885c48` and
   `device_pm_check_callbacks(dev)` at `0xffffff8008885c50`.
3. It locks `deferred_probe_mutex` (`mutex_lock` at
   `0xffffff800923e594`), removes and reinitializes `dev->p->deferred_probe`
   only when attached, then unlocks through `mutex_unlock` at
   `0xffffff800923e5e0`. The list check, `__list_del_entry_valid()` call and
   pointer updates match `driver_deferred_probe_del()` at `dd.c:127–138`.
4. If `driver_deferred_probe_enable` is false, it skips the global trigger.
   Otherwise it locks the same mutex, increments `deferred_trigger_count`
   through `__ll_sc_atomic_add` at `0xffffff800864dfb8`, splices
   `deferred_probe_pending_list` onto `deferred_probe_active_list`, resets the
   pending head, and unlocks. This matches the trigger body at `dd.c:159–180`.
5. It queues `deferred_probe_work` by calling `queue_work_on` at
   `0xffffff800824e1b8` with CPU value `8`, `system_wq`, and the work item.
   Captured stock config has `CONFIG_NR_CPUS=8`; active
   `WORK_CPU_UNBOUND=NR_CPUS`, and `schedule_work()` expands through
   `queue_work(system_wq, work)` to that `queue_work_on()` route.
6. It then conditionally calls `blocking_notifier_call_chain()` with
   `BUS_NOTIFY_BOUND_DRIVER` (`5`) and the device, and sends `KOBJ_BIND` (`6`)
   through the `kobject_uevent.cfi_jt` entry. Both argument/order choices match
   `dd.c:347–351`.

The preceding `really_probe()` Image/source review shows this function is
called only after a successful probe callback; its success callsite at
`0xffffff8008886540` is also present in the new entry-xref export. The
independent `device_links_driver_bound()` review shows that managed incoming
consumer links with AUTOPROBE_CONSUMER can be queued before this global pending
list trigger.

## Finding and limits

The Image and active source agree at bounded semantic scope for successful
binding publication and the generic pending-to-active deferred-probe trigger.
Together with `really-probe-image-source-review-20261212.md`,
`device-links-driver-bound-image-source-review-20261212.md`, and
`deferred-probe-worker-image-source-review-20261213.md`, this closes the
static route: callback error `-EPROBE_DEFER` → `really_probe()` cleanup and
pending-list entry → a later successful bind triggers the work item →
`deferred_probe_work_func()` retries the device via `bus_probe_device()`.

This does not prove which successful supplier bind moved MTU3 to the active
list on any boot, whether a factory T-PHY provider was ready at a particular
lookup, or the runtime result of the retry. Those facts are not required for
the factory Image/source comparison. Population-time `fw_devlink_resume()` is
a distinct re-dispatch path and is not conflated with this error-triggered
deferred-probe worker. No Image/source discrepancy or source patch was found.
Static only; no build, test, config generation, device action, boot or flash.
