# Factory UFS asynchronous device-parameter path — 2026-12-05

## Authority and evidence

Factory authority is `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Function and callee names below are resolved by
`ufs-completion-kallsyms-20261204.txt`; the retained Ghidra pseudocode is
`ufshcd-probe-hba-stock-pseudocode-20261204.c`.

A read-only aligned-word scan of the Image for AArch64 `BL` instructions
(`word & 0xfc000000 == 0x94000000`, sign-extended imm26 times four) found:

| Caller site (Image offset / VA) | Target (offset / VA) | Interpretation |
|---|---|---|
| `0xba6ff4` / `0xffffff8008c26ff4` | `ufshcd_probe_hba`, `0xbaebec` / `0xffffff8008c2ebec` | `ufshcd_host_reset_and_restore`; preceding instruction sets `w1=0` |
| `0xbad8cc` / `0xffffff8008c2d8cc` | `ufshcd_probe_hba`, `0xbaebec` / `0xffffff8008c2ebec` | `ufshcd_async_scan`; preceding instructions set `w1=1` and preserve HBA in `x0` |
| `0xbaf214` / `0xffffff8008c2f214` | `ufshcd_init_desc_sizes`, `0xbb0e50` / `0xffffff8008c30e50` | first descriptor-size query after device-init completion |
| `0xbaf22c` / `0xffffff8008c2f22c` | `ufshcd_init_desc_sizes`, `0xbb0e50` / `0xffffff8008c30e50` | second query under `param_2 & 1` |

The decompilation at the two latter calls explicitly has the first call after
`ufshcd_complete_dev_init()`. The second is guarded by `param_2 & 1`, clears
device-info state and repeats descriptor sizing before reading geometry and
device descriptors. Caller instructions independently establish that the
argument is the async boolean: host-reset path passes zero, async-scan path
passes one.

The factory async branch performs these additional operations:

1. Clears prior device-info fields, then repeats `ufshcd_init_desc_sizes`.
2. Reads geometry descriptor IDN 7 through `ufshcd_read_desc_param`
   (`0xffffff8008c256e4`); byte `+0x0c` selects `max_lu_supported` 8 or 32.
3. Reads device descriptor IDN 0; records manufacturer ID from `+0x10`,
   specification version from `+0x18`, and product-string index from `+0x15`.
4. Reads/converts the indexed string through `ufshcd_read_string_desc`
   (`0xffffff8008c25978`) into persistent `dev_info.model`.
5. For spec version `>= 0x0300`, reads attribute ID `0x17` through
   `ufshcd_query_attr_retry` (`0xffffff8008c31264`) and records the
   ref-clock-gating wait value, falling back to `0xff` if absent or zero.
6. Runs device fixups, reads the power-on write-protect flag, then probes the
   maximum power mode.

The factory pseudocode uses HBA field offsets `dev_info +0x970`,
`max_lu_supported +0x972`, `wmanufacturerid +0x974`, `model +0x978`,
`wspecversion +0x980`, and `clk_gating_wait_us +0x984`. These match the active
exact-config Clang layout for `struct ufs_hba`/`struct ufs_dev_info`.

## Reconstruction changes

Primary source
`sources/linux-4.19.191-stock-reconstruction/drivers/scsi/ufs/ufshcd.c` now
has `ufshcd_device_geo_params_init`, `ufshcd_device_params_init`, and
`ufshcd_get_ref_clk_gating_wait`. `ufs_get_device_desc` also fills persistent
`hba->dev_info` fields while retaining its small local descriptor for the
existing quirk table. `ufshcd_probe_hba()` now performs the second device-info
pass only when `async` is true; that pass repeats descriptor-size discovery,
reads geometry/device information and initializes write-protect and maximum
power state. The earlier unconditional pre-HBA descriptor-default helper was
removed; factory descriptor-size discovery is anchored in `probe_hba` after
device initialization, with a second async-only call. `ufshcd_hba_exit()` now
frees the allocated product model.

Same-device Xiaomi-derived source was used only to corroborate helper/API
shape and fallback handling. The factory pseudocode and direct callsite bytes
are the basis for the branch and field behavior.

## Function / parameter ledger

| Reconstructed routine | Inputs | Recovered behavior / output |
|---|---|---|
| `ufshcd_probe_hba(hba, async)` | AArch64 `x0=hba`, `w1=async` | Both paths link-start and size descriptors; async path additionally rebuilds device-info state |
| `ufshcd_init_desc_sizes(hba)` | `x0=hba` | Reads descriptor header lengths, factory entry `0xffffff8008c30e50` |
| `ufshcd_device_geo_params_init(hba)` | `x0=hba` | Reads geometry IDN 7; sets max-LU count from byte `+0x0c` |
| `ufs_get_device_desc(hba, dev_desc)` | primary helper API | Reads device IDN 0, stores manufacturer/spec/model to HBA and local quirk record |
| `ufshcd_get_ref_clk_gating_wait(hba)` | `x0=hba` | Reads attr `0x17` for UFS 3.0+; stores/defaults `clk_gating_wait_us` |
| `ufshcd_device_params_init(hba)` | `x0=hba` | Clears HBA device info, repeats descriptor sizing, initializes geometry/device/fixups/WPE/max-power state |

The Image's local helper source types are inferred where Ghidra emitted generic
types; addresses, direct branch conditions, descriptor IDs, offsets, and
callback names are Image-backed.

### Direct HBA-exit confirmation

The earlier model cleanup was initially added from the donor-source lifecycle
pattern. A direct raw Image slice now closes that inference: KALLSYMS places
`ufshcd_hba_exit` at `0xffffff8008c2afc0` (`Image+0xbaafc0`), ending at
`ufshcd_dealloc_host` (`Image+0xbab264`). The function exits early when
`is_powered +0x190` is clear; otherwise it runs variant exit, disables UFS
regulators and clocks, clears `is_powered`, frees the model at HBA `+0x978`,
and stores NULL at `+0x978`. This confirms active `ufs_put_device_desc(hba)`
placement and cleanup behavior. Durable raw listing:
`ufshcd-hba-exit-image-objdump-20261205.txt`.

## Remaining verification

This closes the missing async device-parameter reconstruction slice, not all
`ufshcd_probe_hba` control-flow parity. Remaining adjacent review includes
VCCQ rail handling, exact auto-Hibern8 predicate/update ordering, link-reset
and error paths, and subsequent feature/HPB init. No kernel build, test,
device operation, reboot, or flash was performed in this update.
