# MTU3 T-PHY init/power loop and probe unwind — Image/source review

Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Bounded probe listing: `mtu3-probe.s`, SHA-256
`f993ea37dc75de5623361ac4fb948022a6acc7f039c2eea7e15b1dc6b43df07d`  
Active source: `drivers/usb/mtu3/mtu3_plat.c`, SHA-256
`956944f0b1b1b9f8b65ac09a9becb38cf69ceba2dbaa69498ccfd200dfce3953`.

## Image call contract

The reviewed code is inside factory `mtu3_probe()` at VA
`0xffffff8008ca2b8c`; the static `ssusb_phy_init()` loop is inlined into its
resource-init path. `ssusb->phys` is loaded from `ssusb+0x20`, and signed
`num_phys` from `ssusb+0x28`. Generic PHY functions resolve to exact Image
offsets / KALLSYMS:

| Function | Image offset | ABI |
|---|---:|---|
| `phy_init` | `0x6041fc` | `x0 = struct phy *`, returns status in `w0` |
| `phy_exit` | `0x60431c` | `x0 = struct phy *`, returns status in `w0` |
| `phy_power_on` | `0x604440` | `x0 = struct phy *`, returns status in `w0` |
| `phy_power_off` | `0x604580` | `x0 = struct phy *`, returns status in `w0` |

The generic callback wrappers and refcount/PM/regulator semantics are reviewed
separately in `generic-phy-core-callback-review-20261201.md`.

## Init and power-on sequence

Image offsets `0xc22f48..0xc22f78` check `num_phys > 0`, then call
`phy_init(phys[i])` in ascending index order. Success increments `i` and
continues. On the first error, the Image preserves the original return value
and at `0xc23068..0xc23090` calls `phy_exit(phys[i-1])` down through index 0;
the failed instance itself is not exited by this loop. It then emits the
`failed to init phy` diagnostic and follows shared clock/regulator cleanup.
This matches active `ssusb_phy_init()` and its `exit_phy` label.

After all PHYs initialize, Image offsets `0xc22f78..0xc22fa0` call
`phy_power_on(phys[i])` in ascending order. On failure it preserves the
original error and at `0xc2310c..0xc23134` calls `phy_power_off()` in reverse
order for previously powered instances only. The failing PHY is not powered
off by this outer loop; its generic `phy_power_on()` wrapper owns its local
regulator/runtime-PM unwind. The probe then calls `phy_exit()` for all
initialized PHY instances in ascending order, disables SSUSB clocks, and
disables `vusb33`, preserving the original power-on error. This matches the
candidate's `ssusb_phy_power_on()` rollback followed by `ssusb_rscs_init()`'s
`phy_err` / `phy_init_err` labels.

Both rollback loops ignore `phy_exit()` / `phy_power_off()` return values;
the initial failure code remains the one returned from `ssusb_rscs_init()`.
The generic `phy_power_on()` wrapper is separately responsible for undoing
the failing instance's own regulator/runtime-PM acquisition. These error
returns and ownership boundaries agree with the current source.

If the init loop itself fails, its own reverse `phy_exit()` rollback has
already removed successful prior init refs; the outer edge skips the later
all-PHY exit loop and goes directly to clock disable then `vusb33` disable.
If every init and power-on succeeds, the code rejoins the successful
`mtu3_probe()` path without unwind. The caller/helper boundaries and order
agree with the active source; this is bounded semantic parity, not generated
object identity.

## Probe error-path limits

This closes the T-PHY init/power acquisition and local error-unwind loop in
the factory probe at source-semantic scope. It does not prove that the exact
#103 FDT supplied the same `num_phys` or nodes, that factory providers/maps
were live, or that any of these factory calls occurred in #103. Exact #103
final LK FDT/provider-list state, provider runtime success, lower helper parity
and complete USB/boot closure remain open. No build, test, config generation,
device, boot, or flash action was performed.

## Normal resource-exit path in `mtu3_remove()`

The adjacent factory `mtu3_remove()` listing confirms the active
`ssusb_rscs_exit()` order at Image offsets `0xc23534..0xc2358c`: disable all
SSUSB clocks; disable `vusb33`; call `phy_power_off(phys[i])` in ascending
order; then call `phy_exit(phys[i])` in ascending order. The return values
from the per-PHY power-off and exit calls are ignored, as in active
`ssusb_rscs_exit()`. This is the normal remove path and is distinct from the
reverse rollback used when initialization fails. The reviewed slice is
bounded to resource release; it does not claim whole `mtu3_remove()` parity or
runtime removal behavior.


## Revalidation after MTU3 caller edits (2026-12-15)

The active `drivers/usb/mtu3/mtu3_plat.c` SHA-256 is now
`b91e0a04ad13b4e4a34c59d2acbc172b92cc58f6a014134f9fbecd96419c9f8d`. The
retained `mtu3-probe.s` SHA-256 remains
`f993ea37dc75de5623361ac4fb948022a6acc7f039c2eea7e15b1dc6b43df07d`.
Rechecked the existing PHY init and power unwind against that exact caller
listing and the current `ssusb_phy_init()`, `ssusb_phy_power_on()`, and
`ssusb_rscs_init()` implementations. The loops still preserve the failing
return, reverse only successfully initialized/powered predecessors, and let
`ssusb_rscs_init()` unwind clocks and regulator in the matching labels. No
additional source discrepancy was found. This does not resolve runtime PHY
provider state or the historical #103 final-FDT identity.
