# MTU3 system-PM callback registration cross-check (2026-12-11)

## Question and evidence

Does the factory Image actually wire the audited `mtu3_suspend()` and
`mtu3_resume()` functions into the MTU3 platform driver's system-PM table?

- Factory Image: `../vendor-4.19.Image`, SHA-256
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory symbol map: `../vendor-kallsyms-usb-20261130.txt`, SHA-256
  `176436b5b26632432e9a8c5c1be0a795a8bbbaa45820bb6ca22b121b4e803ab8`.
- Existing bounded callback listing and body comparison:
  `mtu3-system-pm-image-source-review-20261211.md` and
  `mtu3-pm-image-instructions-20261211.txt`.
- Captured stock config:
  `../../../../diagnostics/android-stock-boot-20261130/kernel-config.txt`,
  SHA-256
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.

## Factory Image observations

The authoritative KALLSYMS map identifies:

| Object/function | Runtime VA | Image file offset |
|---|---:|---:|
| `mtu3_driver` | `0xffffff8009e95898` | `0x1e15898` |
| `mtu3_pm_ops` | `0xffffff8009b145f0` | `0x1a945f0` |
| `mtu3_suspend` | `0xffffff8008ca3644` | `0x0c23644` |
| `mtu3_resume` | `0xffffff8008ca3764` | `0x0c23764` |
| suspend CFI thunk | `0xffffff8009272790` | `0x011f2790` |
| resume CFI thunk | `0xffffff800927286c` | `0x011f286c` |
| `mtu3_driver_init` | `0xffffff8009c796c8` | `0x01bf96c8` |
| level-6 initcall record | `0xffffff8009d393e0` | `0x01cb93e0` |

The Image's `mtu3_driver` data begins at `0xffffff8009e95898`. The pointer at
object offset `+0x50` is `0xffffff8009b14398`, the exact KALLSYMS address of
`mtu3_of_match`. At `+0x98` the object contains
`0xffffff8009b145f0`, the exact address of `mtu3_pm_ops`. These placements
match the active `struct platform_driver` layout: five platform callback
slots place embedded `struct device_driver` at `+0x28`; its `of_match_table`
is at relative `+0x28` (`+0x50` overall), and its `pm` pointer is at relative
`+0x70` (`+0x98` overall). This maps the observed pointer to the `.driver.pm`
field, not just to an arbitrary reference to the PM object.

The `mtu3_pm_ops` data at `0xffffff8009b145f0` has null `prepare` and
`complete` slots at `+0x00/+0x08`, then six function pointers:

| `dev_pm_ops` field | object offset | stored target | resolved callback |
|---|---:|---:|---|
| `suspend` | `+0x10` | `0xffffff8009272790` | `mtu3_suspend` CFI thunk |
| `resume` | `+0x18` | `0xffffff800927286c` | `mtu3_resume` CFI thunk |
| `freeze` | `+0x20` | suspend CFI thunk | `mtu3_suspend` |
| `thaw` | `+0x28` | resume CFI thunk | `mtu3_resume` |
| `poweroff` | `+0x30` | suspend CFI thunk | `mtu3_suspend` |
| `restore` | `+0x38` | resume CFI thunk | `mtu3_resume` |

The CFI thunk identities are directly named in the factory KALLSYMS table.
The level-6 initcall inventory independently identifies
`__initcall_88_685_mtu3_driver_init6` as registration of this built-in driver.
The captured stock config sets both `CONFIG_PM_SLEEP=y` and `CONFIG_PM=y`.

## Source cross-check and disposition

Active `mtu3_plat.c` declares `mtu3_pm_ops` with
`SET_SYSTEM_SLEEP_PM_OPS(mtu3_suspend, mtu3_resume)`, assigns
`DEV_PM_OPS` to `mtu3_driver.driver.pm`, and registers through
`module_platform_driver(mtu3_driver)`. Active `include/linux/pm.h` expands the
macro to the same six `suspend/resume`, `freeze/thaw`, and `poweroff/restore`
pairs. Active `device.h` and `platform_device.h` give the structure order used
to map the factory object's offsets above. The stock config selects the
non-null system-PM table path.

This closes the static factory registration question: the observed PM bodies
are reachable through the stock MTU3 driver's system sleep callbacks, and the
callback table layout matches active source semantics. It does not prove that
the reconstructed source has been compiled into an object, that a suspend or
resume event occurred in attempt #103, or runtime PM success. The broader
loading audit remains open. No build, test, config generation, phone operation,
boot, or flash was performed.

Source/header hashes used for the active cross-check:

- `drivers/usb/mtu3/mtu3_plat.c`:
  `956944f0b1b1b9f8b65ac09a9becb38cf69ceba2dbaa69498ccfd200dfce3953`
- `include/linux/pm.h`:
  `60e8fba6cdfb3398b5c78e0284b9ecf5e86ce116f4cdebf7f814c5e522d982ee`
- `include/linux/device.h`:
  `a582740d693b4992bd86ca6072573f9b91602e0c3d10e909b21644fbc96da4cb`
- `include/linux/platform_device.h`:
  `db7df302e41a241836b22ad5184c1ea3cc8c4e4a8a52ede31a6d101d46fcccaf`
