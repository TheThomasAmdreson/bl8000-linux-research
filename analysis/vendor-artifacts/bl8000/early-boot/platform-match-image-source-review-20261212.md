# `platform_match` Image/source review — MTU3 driver-selection edge

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
KALLSYMS: `platform_match$19754a7a35d53b12a9d180bfe567e9fd`, VA `0xffffff8008889f9c`, Image offset `0x809f9c`; next symbol at `0xffffff800888a048`, bounded body size `0xac`.  
Active source: `drivers/base/platform.c`, SHA-256 `a93d022205066fb569b9cb2fad095179238a0722f7f3ba1aa902edcac165cc9a`, `platform_match()` lines 979–1000 and `platform_match_id()` lines 952–965.

## Evidence used

Reused the exact bounded listing `platform-match-stock-disassembly-20261201.s`, SHA-256 `d41d92cb0ee81530a36870b67c43d2dbab2dca658fd1238354693b98c0f084bd`, and the structural/static data recorded in `platform-driver-layout-watchdog-review-20261201.md`. The factory KALLSYMS lookup and neighbor record is `platform-match-stock-kallsyms-lookup-20261212.txt`; decoded names validate against the exact Image's 168,096-symbol table with recomputed markers matching. `of_match_device` is the exact Image callee at VA `0xffffff8008e72060`; `strcmp` resolves to `0xffffff800808c72c`.

Active supporting sources at review time: `include/linux/acpi.h` SHA-256 `928c07dbcd995333884660debce911746c3cd0494dbcbd2cf3e5277d146db89d`; `include/linux/device.h` SHA-256 `a582740d693b4992bd86ca6072573f9b91602e0c3d10e909b21644fbc96da4cb`. Factory config SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d` has no `CONFIG_ACPI=y`; the active ACPI stub returns false.

## Branch comparison

ABI is `x0=dev`, `x1=drv`, boolean-like result in `w0`.

| Image offset | Verified Image behavior | Active C correspondence |
|---|---|---|
| `0x809fac..0x809fcc` | If `pdev->driver_override` is non-null, compare it with `drv->name` and return equality immediately. | `platform_match()` override-first branch, lines 984–986. Image loads override from the passed device-relative offset `+0x3d0`. |
| `0x809fd0..0x809fe4` | Otherwise call `of_match_device(drv->of_match_table, dev)`; non-null match returns 1 immediately. | `of_driver_match_device(dev, drv)` inline wrapper and `of_match_device()`, lines 988–989 plus `include/linux/of_device.h`. The table pointer is read at `drv+0x28`, consistent with the Android-extended `device_driver` layout. |
| ACPI path | No ACPI call appears in the Image body. | Factory config omits `CONFIG_ACPI`; active `acpi_driver_match_device()` inline stub returns false, so this source-level branch compiles away. |
| `0x809ff4..0x80a044` | After OF miss, read `pdrv->id_table` at `drv+0xa8`; scan 32-byte records until empty name, compare each name with `pdev->name`, save matching entry pointer to `pdev->id_entry`, and return whether an entry matched. | `if (pdrv->id_table) return platform_match_id(...);` and `platform_match_id()` loop/assignment, lines 952–965 and 992–994. `drv+0xa8` is the expected `platform_driver.id_table` location with Android `device_driver` size `0xa8`. |
| `0x80a028..0x80a02c` | If ID table is null, compare `pdev->name` to `drv->name`. | Name fallback, lines 997–998. |

## Result and limits

The saved Image branch order and active source agree at bounded semantic scope: driver override, OF match, config-disabled ACPI, platform ID-table scan and name fallback. The table offset is consistent with the reviewed Android KABI-aware driver layout. No source discrepancy or patch is indicated.

The next edge is now closed statically for the factory MTU3 device. Factory `mtu3_driver` at VA `0xffffff8009e95898` stores `mtu3_of_match` at object `+0x50` (VA `0xffffff8009b14398`), as already established by `mtu3-system-pm-callback-registration-image-data-crosscheck-20261211.md`. The 600 bytes at Image offset `0x1a94398` contain the two compatible strings at `+0x40` and `+0x108` (`mediatek,mt8173-mtu3`, then `mediatek,mtu3`) followed by the empty terminator; raw bytes are retained in `mtu3-of-match-stock-image-bytes-20261212.hex`. The authenticated factory FDT's `/usb0@11201000` has `compatible = "mediatek,mtu3"` (`factory-usb-fdt-resource-closure-20261211.md`). Together with the verified `platform_match()` OF call edge, the factory static artifacts establish a table match for the stock MTU3 node and the route into `platform_drv_probe()`/`mtu3_probe()`; they do not establish an observed runtime bind.

No new Ghidra export was needed: the missing evidence was table data, and the exact Image bytes and object pointer were sufficient. The reviewed source table in `drivers/usb/mtu3/mtu3_plat.c` lines 670–675 has the same ordered entries. Source SHA-256 is `956944f0b1b1b9f8b65ac09a9becb38cf69ceba2dbaa69498ccfd200dfce3953`; FDT evidence report SHA-256 is `81bfa8bc4508901d9b05f53cae3a4473f338a0d9737e66430177c5f82360e8b6`. This closes the static platform-match/MTU3 OF-table edge. No build, test, config generation, device operation, boot, or flash was performed.
