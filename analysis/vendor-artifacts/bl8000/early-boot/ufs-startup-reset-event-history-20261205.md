# Factory UFS startup and reset event history — 2026-12-05

## Factory evidence

Factory authority: `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved Ghidra pseudocode is:

- `ufshcd_probe_hba`: `ufshcd-probe-hba-stock-pseudocode-20261204.c`, body
  `0xffffff8008c2ebec..0xffffff8008c3030f`.
- `ufshcd_host_reset_and_restore`: `ufshcd-probe-hba-callers-stock-pseudocode-20261204.c`,
  body `0xffffff8008c26eac..0xffffff8008c270fb`.
- KALLSYMS names the called `ufshcd_hba_enable` at
  `0xffffff8008c27e6c`; `ufshcd_send_uic_cmd` at `0xffffff8008c24024`;
  host-state and register diagnostics at `0xffffff8008c233a0` and
  `0xffffff8008c234a4`.

### Link startup

The inlined factory link-startup path in `ufshcd_probe_hba` implements:

1. Pre-change variant callback (`x0=hba`, `w1=PRE_CHANGE`), then UIC DME link
   startup command `0x16`.
2. On command error, calls `ufshcd_hba_enable`; retry continues unless HBA
   enable fails. The pseudocode counter starts at `-4`, yielding four command
   attempts. If the device was not active at entry, a second four-attempt
   startup round follows the first success.
3. If controller-status DEVICE_PRESENT is clear after success, reports
   `-ENXIO` (`-6`). After successful startup it sets the power defaults,
   disables peer TX LCC when the host quirk bit requires it, runs the
   post-change variant callback, then makes the HBA operational.
4. On any failure through that path, logs the failure, writes the error into
   `UFS_EVT_LINK_STARTUP_FAIL` history, calls variant `event_notify` with event
   id 7 and the error value, then prints host state, power info, and host regs
   in that order.

The active `ufshcd_link_startup()` already matches the retry count, optional
second round, HBA re-enable between failures, `-ENXIO`, LCC handling, and
diagnostic order. It was missing the event history/update callback.

### Host reset

The factory caller performs HBA stop/request completion, clock scaling, HBA
enable, then `ufshcd_probe_hba(hba, false)`. A zero probe result with a
non-operational HBA state is converted to `-EIO`. On every exit after the HBA
enable attempt, including HBA-enable failure, it records the result in
`UFS_EVT_HOST_RESET` history and calls variant `event_notify` with event id 11
and the result. Error logging precedes that event update.

The Image's event-history accesses independently identify the ring fields:

| Event | ring index | values[8] | timestamps[8] | callback event id |
|---|---:|---:|---:|---:|
| `UFS_EVT_LINK_STARTUP_FAIL` | HBA `+0x538` | `+0x53c` | `+0x560` | 7 |
| `UFS_EVT_HOST_RESET` | HBA `+0x6d8` | `+0x6dc` | `+0x700` | 11 |

The `struct ufs_event_hist` layout and enum order in active `ufshcd.h` match
these Image accesses. `ufshcd_update_evt_hist(hba, id, value)` writes the
value and timestamp, advances the 8-entry ring, and calls the variant event
callback, so the reconstruction uses this shared helper rather than writing
the fields directly.

## Reconstruction changes

In active `drivers/scsi/ufs/ufshcd.c`, failure exit from
`ufshcd_link_startup()` now records `UFS_EVT_LINK_STARTUP_FAIL` before host
diagnostics. `ufshcd_host_reset_and_restore()` now records
`UFS_EVT_HOST_RESET` after any error log and before return. This follows the
factory callback ordering and event values.

## State and limits

The link-startup retry/error branch and host-reset event recording are now
represented in source. This does not close later error-handler recovery,
runtime suspend/resume, or the overall boot audit. No build, test, flash,
reboot, or device operation was performed.
