# Factory UFS VCC rail suspend/resume reconstruction — 2026-12-05

## Factory Image evidence

Authority: `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
KALLSYMS inventory `ufs-completion-kallsyms-20261204.txt` locates:

| Function | Image offset | VA |
|---|---:|---|
| `ufshcd_vreg_set_lpm` | `0xbb1b04` | `0xffffff8008c31b04` |
| `ufshcd_vreg_set_hpm` | `0xbb2238` | `0xffffff8008c32238` |
| next named function after LPM | `0xbb1d6c` | `__ufshcd_setup_clocks` |
| next named function after HPM | `0xbb25d8` | `ufshcd_setup_vreg` |

Raw AArch64 slices show the following behavior. Durable objdump listings are
`ufshcd-vreg-lpm-image-objdump-20261205.txt` (Image slice
`0xbb1b04..0xbb1d6c`) and `ufshcd-vreg-hpm-image-objdump-20261205.txt` (slice
`0xbb2238..0xbb25d8`). Their disassembly addresses are relative to each
extracted slice start; add the listed Image offset to obtain the stock address.

1. Both LPM and HPM call the optional variant `has_vcc_always_on(hba)`
   callback. If it returns true and `dev_quirks` bit 29 is set, LPM returns
   immediately and HPM returns success without changing rails. The Image
   tests byte `hba+0x10b`, bit 5, which is `dev_quirks +0x108`, bit 29.
2. LPM waits 2,000–2,100 microseconds whenever the link state is not active
   (`hba+0x54 != 1`). This wait follows the optional early return and does not
   test `UFS_DEVICE_QUIRK_DELAY_BEFORE_LPM`.
3. If the device is power-off (`hba+0x50 == 3`), the link is off
   (`hba+0x54 == 0`), and LU power-on write protect at `hba+0x971` is clear,
   LPM turns all UFS rails off. Otherwise, when the device is not active, it
   turns VCC off and puts VCCQ/VCCQ2 in LPM when the link is not active.
4. On the rail-off paths, LPM waits 5,000–5,100 microseconds when the VCC
   regulator pointer at `hba+0x990` exists and `dev_quirks` bit 11 is set.
   The bit is `UFS_DEVICE_QUIRK_DELAY_AFTER_LPM`. HPM restores the rails for
   the full power-off/link-off case; otherwise it raises VCCQ then VCCQ2 to
   HPM before enabling VCC, with rollback on regulator errors.

Factory member accesses also anchor the regulator pointers: VCC `+0x990`,
VCCQ `+0x998`, VCCQ2 `+0x9a0`; device quirks `+0x108`; dev-info
`is_lu_power_on_wp +0x971`. The exact-config HBA layout matches these
locations.

## Reconstruction changes

Primary source `sources/linux-4.19.191-stock-reconstruction/drivers/scsi/ufs/`:

- Added `UFS_DEVICE_QUIRK_VCC_OFF_DELAY` bit 29 and
  `UFS_DEVICE_QUIRK_DELAY_AFTER_LPM` bit 11 to `ufs_quirks.h`.
- Added the null-safe `ufshcd_vops_has_vcc_always_on()` wrapper in
  `ufshcd.h`.
- Added the early always-on VCC/bit-29 check to both LPM and HPM.
- Changed the pre-LPM 2 ms delay to depend on inactive link only, matching the
  Image branch (removed the source-only bit-6 gate).
- Added the post-rail-off 5 ms delay for VCC-present devices carrying bit 11.
  This source uses an explicit `vcc_off` boolean, corroborated by the donor;
  Image control flow reaches the delay block only along its rail-off paths.

The donor Xiaomi implementation corroborates variant callback and quirk names
plus rollback shape. Factory addresses, branch predicates and HBA offsets are
the basis for this reconstruction. The 2 ms delay caller resolves by arguments
and semantics to `usleep_range(2000, 2100)`; helper target names for all other
raw-slice calls have not been independently symbol-mapped here.

## State and limits

This closes the identified VCC LPM/HPM condition mismatch in the primary
source. It does not close `ufshcd_probe_hba` error/recovery parity or the full
boot audit. No build, test, flash, reboot, or device operation was performed.
