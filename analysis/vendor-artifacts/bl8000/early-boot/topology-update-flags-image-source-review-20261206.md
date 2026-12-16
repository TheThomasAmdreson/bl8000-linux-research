# Factory CPU-capacity changes and scheduler-domain rebuild flag — 2026-12-06

## Evidence identity

- Authority: `vendor-4.19.Image`, SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS entries: `topology_update_cpu_topology` `0xffffff80088b1cd4`; `cpu_capacity_store` `0xffffff80088b1e90`; `update_topology_flags_workfn` `0xffffff80088b1fb8`; `init_cpu_capacity_callback` `0xffffff80088b2008`; `parsing_done_workfn` `0xffffff80088b21a0`.
- Exact symbol names/addresses were decoded from the embedded 168,096-entry KALLSYMS table. The focused lookup transcript is `sched-init-domains-kallsyms-20261206.txt` (SHA-256 `545630ff0efe51a57e6fae80557ce6bc76e642680be13d2523bc5c621a91732f`).
- Focused topology symbols and worker/allocator names are in `topology-update-flags-kallsyms-20261206.txt` (SHA-256 `e8956770daffc7a8197425dd6f8b4d2b63163e8cae3c6b7d4661627e171546b0`).
- The saved Ghidra project was read with `-readOnly -noanalysis`; direct xrefs to `update_topology` show its only three observed references: one READ in `topology_update_cpu_topology` and two WRITEs in `update_topology_flags_workfn`. Xrefs to the workfn and their coverage limits are preserved in `topology-update-flags-xrefs-20261206.txt`.

## Function ABI and behavior

| Function | Factory ABI / observations | Source mapping |
|---|---|---|
| `topology_update_cpu_topology` (`0xffffff80088b1cd4`) | `int (void)`. Exact 12-byte body loads one byte from `update_topology` at `0xffffff800a192dc0` into `w0`, then returns. | New active declaration/definition in `include/linux/arch_topology.h` and `drivers/base/arch_topology.c`. |
| `cpu_capacity_store` (`0xffffff80088b1e90`) | Device-attribute store ABI: `x0=dev`, `x1=attr`, `x2=buf`, `x3=count`. Empty input returns 0; parses unsigned long; rejects values above `0x400`; under `cpu_scale_mutex` writes the value to every CPU in the current CPU's core-sibling mask; unlocks and queues topology work; returns count or parse/range error. | Active `arch_topology.c` already had the parse/range/mask/store body; it was missing the Image-observed work queue after unlock. |
| `update_topology_flags_workfn` (`0xffffff80088b1fb8`) | `void (struct work_struct *)`; argument is unused. Stores `1` to `update_topology`, calls `rebuild_sched_domains()`, conditionally emits the exact `sched_domain hierarchy rebuilt, flags updated` diagnostic, then stores `0`. | Added to active `arch_topology.c` with a statically declared work item. |
| `init_cpu_capacity_callback` (`0xffffff80088b2008`) | Notifier ABI: `x0=notifier_block *`, `x1=event`, `x2=cpufreq_policy *`. It proceeds only while raw capacities exist and event is `CPUFREQ_NOTIFY`; removes `policy->related_cpus` from `cpus_to_visit`; updates per-CPU raw capacity from CPU scale × policy max frequency / 1000 and tracks the maximum. When the mask empties, it normalizes CPU scales, queues the same topology work, frees raw capacities, emits the parsed-complete diagnostic, and queues `parsing_done_workfn`. | Active callback already had the parsing, mask, scale, normalization and cleanup path; the topology-work queue was added immediately after normalization, matching the Image order. |
| `parsing_done_workfn` (`0xffffff80088b21a0`) | Factory KALLSYMS identity; it unregisters the CPU-frequency policy notifier and frees `cpus_to_visit` in the matching comparison source. | Existing active source; not changed in this slice. |

The worker's direct CFI thunk at `0xffffff8009268510` branches to
`update_topology_flags_workfn` at `0xffffff80088b1fb8`. `queue_work_on` at
`0xffffff800824e1b8` receives CPU argument `8`; active 4.19 defines
`WORK_CPU_UNBOUND` as `NR_CPUS`, and the factory target has eight CPUs. This is
consistent with the existing `schedule_work()` calls added at the two source
sites. The callback's queue operation uses the observed workqueue pointer and
the statically declared work-item address.

## Scheduler caller correction

The factory `sched_init_domains` listing and the factory
`partition_sched_domains` listing both call
`topology_update_cpu_topology` at `0xffffff80088b1cd4`. The current active
generic source instead called the weak `arch_update_cpu_topology()` stub,
which always returned 0. I changed both active scheduler call sites to the
factory-named function and removed that now-unused weak stub from
`kernel/sched/topology.c`.

The return value deliberately reports that the queued topology rebuild is in
progress. Thus the later `partition_sched_domains` invocation sees the flag
set while `rebuild_sched_domains()` is running and takes its topology-update
path. It is not a permanent “topology changed” result: the worker clears it
after the rebuild returns.

## Source changes and limits

Added the exact flag getter, rebuild worker, and missing work scheduling to
the active reconstruction. Added the getter declaration and changed the two
scheduler call sites to use it. Existing CPU-capacity parsing/store logic was
otherwise preserved. The bounded instructions and pseudocode used for this
comparison are:

- `topology-update-cpu-topology-image-disassembly-20261206.s`, SHA-256 `24179062ed1f39f8fb4a1f3c005510889ffc7de1c97acd6bd9bfd2fce95072c5`.
- `topology-cpu-capacity-update-pseudocode-20261206.c`, SHA-256 `6625a85f6bc849c27543f62b20ae3c8c79cf3873c3f24d9775db23241b10fc1f`.
- `update-topology-flags-workfn-pseudocode-20261206.c`, SHA-256 `9e593ae7285e9d65186f6975870cb8fc19984e461b0b7f80b96b7a9c2e5b08b5`.
- `init-cpu-capacity-callback-image-disassembly-20261206.s`, SHA-256 `acc13615f305432d9c97c22884d84a2a3d79323f3efa9ba55173b4bfea1f992a`.
- `update-topology-flags-cfi-thunk-20261206.s`, SHA-256 `1c4dcf5304ae132c8f1b892a409fcf1b3d8a80b3e85b7d0b335f76f08f1941d6`.

Active reconstruction file hashes after this source update:

- `drivers/base/arch_topology.c`: `7f2ea9cb2b874f7fea7d093dda5457a9ed878c2874f83393610b3bc547bfbc6f`.
- `kernel/sched/topology.c`: `f431e8291b781bdb8dd5d39b089ddec6f1bd439b8ee9f82c43eb9cd0dd2f1d0c`.
- `include/linux/arch_topology.h`: `f413d17be3bb80257520bab2f540f24009301e7f580a514d52f487714bf12eff`.

This closes one scheduler-topology update slice only. The notifier registration
and initial capacity path, full scheduler-domain/EAS source parity, generated
object/layout parity, compiler validation, and the overall boot audit remain
open. No build, test, device, boot, reboot, or flash was performed.
