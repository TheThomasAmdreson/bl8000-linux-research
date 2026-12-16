# Factory PSI time-accounting helper

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Factory evidence

Two saved function exports show the same state-time accounting pattern:

- `psi_task_change()` at `0xffffff8008298d40` calls exact KALLSYMS
  `sched_clock()` (`0xffffff80082e1ad4`) at call VA `0xffffff8008298e7c`,
  then reads and advances per-CPU `state_start` at `groupc+0x30` and accounts
  elapsed `u32` time according to the old state mask.
- `psi_memstall_tick()` at `0xffffff80082991fc` calls the same
  `sched_clock()` at `0xffffff80082992b0`, advances the same timestamp, and
  accounts the tick-specific memory-full sample. Its saved export SHA-256 is
  `6d94a99a2c1ced848cef0377a9778f41d0df7fd2a3834e3e98489dc6c1b4eca3`.

The tick Image uses a maximum sample of `4,000,000 ns`; the saved stock config
has `CONFIG_HZ=250`, so this is one jiffy. The non-tick task-change path adds
the complete elapsed interval to already active buckets.

## Donor divergence and active source recovery

The available BL8000 donor `kernel/sched/psi.c:629–673` implements
`record_times()` with `cpu_clock(cpu)`. The factory call paths above instead
use `sched_clock()`. This is a hardware-build-specific behavioral difference;
the donor implementation must not be copied verbatim for this helper.

Added active `record_times(groupc, memstall_tick)` to
`sources/linux-4.19.191-stock-reconstruction/kernel/sched/psi.c`. It uses
`sched_clock()`, updates `state_start`, applies the factory IO/memory/CPU/
non-idle bucket transitions, and caps the memstall-tick memory-full sample at
`jiffies_to_nsecs(1)`. With factory HZ 250 this yields the observed 4,000,000
ns. Active file SHA-256 after this addition:
`79fc8f2fdff0c94865de3492e69e80c32bc60775d8e09ba20e79d92c49b7d582`.

This helper is not yet called in active source because
`psi_group_change()`/`psi_memstall_tick()` and the core integration remain
unrecovered. Kbuild remains unwired. The reports establish static control
flow only; they do not prove a task transition or tick occurred on a device.
No build, test, config generation, device access, boot, or flash was performed.
