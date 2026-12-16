# Factory Auto-Hibern8 updater reconstruction — 2026-12-05

## Evidence source

Factory authority: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`,
SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Function addresses and the exported-symbol record are in
`ufs-completion-kallsyms-20261204.txt`.

| Factory item | Image offset | VA / evidence |
|---|---:|---|
| `ufshcd_auto_hibern8_update` | `0xba791c` | `0xffffff8008c2791c` |
| `ufshcd_auto_hibern8_enable` | `0xba7a28` | `0xffffff8008c27a28` |
| exported updater `__ksymtab` | `0x1b46e78` | listed in `ufs-completion-kallsyms-20261204.txt` |
| exported updater string | `0x1b7b47b` | listed in the same symbol inventory |

The saved raw-Image disassembly was taken from the range beginning at
`0xba791c`. The durable objdump listings are
`ufshcd-auto-hibern8-update-image-objdump-20261205.txt` (Image slice
`0xba791c..0xba7a28`) and `ufshcd-auto-hibern8-enable-image-objdump-20261205.txt`
(slice `0xba7a28..0xba7e6c`). Direct AArch64 control flow establishes this
updater sequence:

1. `x0=hba`, `w1=ahit`. Return if capability bit 23 is clear (byte
   `hba+0xca`, bit 7).
2. Lock `host->host_lock`; compare `hba->ahit` at `+0xa4` with `w1`; return
   without PM activity if unchanged. Otherwise store the new value and unlock.
3. Read `hba->dev` at `+0x40`. If the word at device `+0x21c` is 2 and the
   low three bits of byte `+0x210` are zero, return after the cached update.
   In Linux 4.19 `dev_pm_info`, this bitfield pattern corresponds to
   `runtime_status == RPM_SUSPENDED` and `disable_depth == 0`. Before the
   source correction below, the active exact-config layout placed
   `device.power` at `+0x108`, `disable_depth` at `device+0x1f0`, and
   `runtime_status` at `device+0x1fc`, exactly 0x20 earlier than the Image.
4. Otherwise call the runtime-PM resume path with flags `4` (`RPM_GET_PUT`),
   call `ufshcd_hold(hba, false)`, write the nonzero cached AHIT to MMIO
   `hba->mmio + 0x18` under `host_lock`, release the HBA, then call runtime-PM
   idle with flags `5` (`RPM_ASYNC | RPM_GET_PUT`).

The update helper and enable helper share the factory support test. In the
exact active HBA layout, capabilities is `+0xc8`, so its bit 23 corresponds to
byte `+0xca`, bit 7. AHIT is `+0xa4`. Factory enable also checks AHIT nonzero,
then writes the register at MMIO offset `0x18` under the host lock.

## Reconstruction changes

In `sources/linux-4.19.191-stock-reconstruction/drivers/scsi/ufs/`:

- `ufshcd_auto_hibern8_update()` moved from a file-local helper in
  `ufs-sysfs.c` to the core `ufshcd.c` and is exported, matching the factory
  symbol table and the Mediatek caller.
- `ufshcd.h` now declares the shared helper, fixing the previous
  cross-translation-unit static/undeclared-call mismatch.
- Restored four Android KABI reserve slots at the end of active `struct
  kobject` in `include/linux/kobject.h` (present in the Xiaomi comparison
  tree but missing from the primary reconstruction). They add 0x20 bytes
  before subsequent `struct device` fields: the prior offsets
  `device.power +0x108`, `disable_depth +0x1f0`, and `runtime_status +0x1fc`
  therefore become `+0x128`, `+0x210`, and `+0x21c`, matching the Image
  accesses. This is a direct arithmetic/layout reconciliation; no compiler
  record-layout probe was run in this update.
- The updater uses `pm_runtime_get_sync()`, `ufshcd_hold()`, the existing
  core register writer, `ufshcd_release()`, and `pm_runtime_put()` in the
  order supported by the observed factory control flow.
- The suspended-device condition is represented as
  `pm_runtime_suspended(dev) && !dev->power.disable_depth`; after restoring
  the four `kobject` reserve slots, its expected field offsets match the
  Image's `+0x21c` status and `+0x210` three-bit mask.

The donor Xiaomi implementation corroborates the API and PM/hold/write/release
shape only. Factory instruction flow and symbol export are primary evidence.
The helpers reached by direct branches in the raw slice have not all been
resolved to named Image symbols; argument values and their placement in the
control flow are clear, but helper identity should be confirmed against the
saved Ghidra listing if exact call-target names are needed.

## State

This closes the updater's cross-file linkage and source-level control-flow
reconstruction. The device PM field offset is reconciled by the 0x20
`kobject` reserve restoration; its exact-config compiler layout should still
be rechecked when layout probes are next authorized. The overall boot audit
remains open. No build, test, flash, reboot, or device operation was
performed.
