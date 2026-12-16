# Factory PSI cgroup structure cross-check

> **Field interpretation correction (2026-12-13):** the original offset
> summary below misidentified part of `psi_group`. In particular, `+0x60`
> is the start of `struct delayed_work avgs_work`; `+0x90` is the embedded
> timer component inside that delayed-work object. See the superseding review
> `psi-average-workqueue-image-source-correction-20261213.md`. Other Image
> offsets in this report remain as scoped below.

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Factory evidence for the PSI field and nested types

The lifecycle export for `psi_cgroup_alloc()` at `0xffffff800829945c`
passes `cgroup + 0x388` to factory `group_init()` and stores the per-CPU
allocation at `cgroup + 0x3a8`. Thus the Image places the PSI group object at
`+0x388` and its `pcpu` pointer at `psi_group + 0x20`.

Factory `group_init()` at `0xffffff8008298bf8` initializes these `psi_group`
offsets (raw/pseudocode SHA-256
`03a79004a4bc95164f3db37e72242775c9e35ddfa6e646430da16e1b5af2ed39`):

- `+0x20`: per-CPU pointer, independently confirmed by the cgroup allocator.
- `+0x50/+0x58`: average timestamps; `+0x60`: enabled/sentinel state;
  `+0x68..+0x88`: list and work callback state; `+0x90`: delayed average work.
- `+0x1b0`: poll scheduling state; `+0x1b8`: lazily created poll worker.
- `+0x220`: trigger mutex; `+0x240`: trigger list;
  `+0x250..+0x260`: per-state trigger counts;
  `+0x264`: poll-state mask; `+0x268`: minimum poll period;
  `+0x270..+0x2a0`: polling totals and deadlines.

The factory `psi_cgroup_free()` checks the group mask at `cgroup + 0x5ec`,
which is `psi_group + 0x264`, before warning about leaked triggers. This is
consistent with the group initialization and trigger-creation accesses.

Factory `psi_trigger_create()` at `0xffffff8008299bec` allocates a `0x78`
byte trigger and accesses its group pointer at trigger `+0x20`, wait queue at
`+0x28`, and list node at `+0x10`. It uses the group's trigger mutex/list,
per-state counters, poll-state mask and minimum-period fields above. Its raw
listing/pseudocode is in `psi-period-consumers-stock-export-20261212.txt`,
SHA-256 `160c5cb3fb7d96affb8b7ed76136ab1f858067d9a661dddfcd2744e5fc2d87ef`.
The per-CPU `psi_group_cpu` allocation requests size `0x80`, alignment
`0x40`, consistent with the cacheline-aligned comparison type. These
observations substantiate the PSI type definitions used for the restored
field, but do not claim that every PSI API or trigger runtime path is closed.

## Source restoration and field placement

The active cgroup definition and comparison definition have the same member
sequence through `release_agent_work`. The comparison places
`struct psi_group psi` immediately after that work item and before the BPF
member. This is the source placement restored in active
`include/linux/cgroup-defs.h:446-447`; the header includes
`linux/psi_types.h` at line 23. The factory Image's `cgroup + 0x388` use and
the nested offsets above independently support that PSI field placement.

Restored `include/linux/psi_types.h` to the active tree (source SHA-256
`5c66faa7e53c890172e1327340fcf623ab76dc232254639da86a77c1e497092e`) and
included it from `cgroup-defs.h` and `psi.h`. The header's task-state masks,
resource/state enumerations, per-CPU group, group and trigger types agree with
the reviewed Image offsets above. The factory-specific fixed two-second
averaging behavior remains an implementation detail and is not changed by
this type restoration.

With the field now present in source, restored the Image-confirmed cgroup
callsite order in `kernel/cgroup/cgroup.c`: allocate PSI after initializing
the cgroup parent/root/level fields and before BPF inheritance; on allocation
error jump directly to IDR cleanup; on BPF-inherit error free PSI before IDR
cleanup; during asynchronous child-cgroup release free PSI before rstat exit
and `kfree`. The exact branch and call addresses are in
`psi-cgroup-lifecycle-callsites-20261212.log` and the lifecycle report.
The corresponding active source is `kernel/cgroup/cgroup.c:4959-4965,
5006-5009` for creation/error unwind and `4699-4702` for asynchronous child
release; the API declaration/stub is in `include/linux/psi.h:20-35`.

## Scope and limitations

The Image proves the PSI field base, `pcpu` pointer offset, selected
`psi_group` offsets, trigger object size and selected trigger offsets. The
comparison member order supplies the source-level insertion point. No build
was run, so the active compiler's resulting `offsetof(struct cgroup, psi)` is
not asserted as measured object evidence. The active `struct cgroup` still
differs after the PSI member in freezer/KABI fields; those affect the tail
layout and remain a separate factory-structure audit item. PSI implementation
and `psi.o` Kbuild remain absent. No test, config generation, device access,
boot or flash was performed.
