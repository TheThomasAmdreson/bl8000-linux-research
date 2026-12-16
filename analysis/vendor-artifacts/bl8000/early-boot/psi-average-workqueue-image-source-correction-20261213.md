# Factory PSI average-work field and scheduling correction

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Corrected `psi_group` interpretation

Two saved factory exports establish the delayed-average-work field location:

- `group_init` at `0xffffff8008298bf8` writes `WORK_STRUCT_NO_POOL`-shaped
  value `0xffffffe0` at `group+0x60`, self-links the work list at `+0x68`,
  stores the work callback at `+0x78`, and calls timer initialization with
  `group+0x90`. Export: `psi-group-init-stock-export-20261212.txt`.
- `psi_task_change` at `0xffffff8008298d40` reads the pending bit from the
  work data at `group+0x60` and passes that address as its delayed-work
  argument at `0xffffff8008299084..0xffffff80082990a0`.

Together, these accesses identify `struct delayed_work avgs_work` at
`psi_group+0x60`; the timer initialized at `+0x90` is an internal member of
that object, not a separate delayed-average work item. The previous
`psi-cgroup-structure-image-review-20261212.md` description of `+0x60` as an
enabled marker and `+0x90` as the work-item base was wrong and is superseded
by this correction. The actual factory `psi_period` global is separately
identified at `0xffffff8009d73240` in the PSI init reports.

## Factory average-work scheduling branch

The saved `psi_task_change` instructions check `wake_clock` and whether the
pending bit at `group+0x60` is clear. If so they call factory
`queue_delayed_work_on` at `0xffffff800824e814` with arguments:

- CPU argument `8`;
- workqueue global loaded from `0xffffff8009d731d0`;
- delayed-work pointer `group+0x60`;
- delay `0x1f5` jiffies (`501`).

The global at `0xffffff8009d731d0` is independently identified as `system_wq`
by the saved `usb_gadget_set_state` Image/source review. In this kernel,
`WORK_CPU_UNBOUND == NR_CPUS`; the Image's `NR_CPUS=8` argument is therefore
the unbound-CPU selector. Under the provenance-backed stock `CONFIG_HZ=250`,
501 jiffies equals `2*HZ+1`, matching `PSI_FREQ` in the 4.19 comparison
implementation. Active `workqueue.h` expresses `schedule_delayed_work()` as
`queue_delayed_work(system_wq, dwork, delay)`, which resolves to the same
system workqueue/unbound semantics at this bounded call site.

The branch is statically established; whether `wake_clock` is true, the
delayed work was pending, or work was queued on a particular boot is unknown.
No source change is needed for this scheduling branch. This does not resolve
the distinct factory `psi_period` marker/fixed-two-second behavior in
`group_init` and `update_averages`, nor the PSI core as a whole.

## Evidence and limits

- Factory Image: `vendor-4.19.Image`, SHA-256 above.
- `psi-task-change-stock-export-20261212.txt`, SHA-256
  `89648c67edbbfb5beeefac4cc483df37ea8f30b4f32ba43c54790390a107f537`.
- `psi-group-init-stock-export-20261212.txt`, SHA-256
  `03a79004a4bc95164f3db37e72242775c9e35ddfa6e646430da16e1b5af2ed39`.
- `psi-task-change-call-targets-20261212.txt` identifies
  `queue_delayed_work_on` at the target VA.
- Active source: `include/linux/psi_types.h` places `avgs_work` after the
  average timestamps; `include/linux/workqueue.h` defines pending-bit,
  unbound CPU and `schedule_delayed_work` semantics.

This verifies the selected member and scheduling edge, not every
`psi_group` member or its complete compiled ABI. Static only; no build, test,
config generation, device access, boot, or flash.
