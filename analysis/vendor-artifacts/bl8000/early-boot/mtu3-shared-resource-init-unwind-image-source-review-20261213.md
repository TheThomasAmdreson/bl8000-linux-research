# MTU3 shared regulator/clock/PHY startup and unwind — Image/source review

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS caller: `mtu3_probe`, VA `0xffffff8008ca2b8c`; the
`ssusb_rscs_init()` helper is compiler-inlined in this body.  
Active source: `drivers/usb/mtu3/mtu3_plat.c`, SHA-256
`abac69288916e15ac206dcea05d79d06d0b79ddcfbf9175145e36e90e063c489`.

## Evidence reused

The saved Image raw listing is `mtu3-probe.s`, SHA-256
`f993ea37dc75de5623361ac4fb948022a6acc7f039c2eea7e15b1dc6b43df07d`; the
corresponding saved-project Ghidra export with pseudocode and entry refs is
`mtu3-probe-image-refs-pseudo-20261213.json`, SHA-256
`a48cf974f0ab773b9444c2a8b0e4f92256efd227dcdc3fbca3e0570107b5581b`. The
bounded raw call/branch range below is independently present in
`mtu3-probe-image-disassembly-20261211.s` (file SHA-256
`46385770183baff9fb5fd2cf13d96ed6facebe46d2534617a3df9cb01354d1c3`). No
new Ghidra query was needed. Generic `phy_init/exit/power_on/power_off`,
`ssusb_clks_enable`, and regulator wrapper bodies already have separate
bounded reviews cited below.

## Checked factory sequence

At Image `0xffffff8008ca2ee0`, the probe calls factory `regulator_enable()`
with `ssusb->vusb33`. A nonzero result is saved, logged, and jumps directly to
common return; no clock or PHY resource has yet been acquired by this helper.
On success it calls `ssusb_clks_enable(ssusb)` at `0xffffff8008ca2f04`. If
that fails, the Image calls `regulator_disable(vusb33)` at
`0xffffff8008ca2f14` and returns the original clock error. The separate
`ssusb_clks_enable()` review confirms that it reverses any earlier clock
prepares/enables before returning the error.

After clock success the Image loops over `ssusb->phys[0..num_phys-1]`,
calling generic `phy_init()` at `0xffffff8008ca2f60`. If a PHY init fails at
index `i`, it calls `phy_exit()` on only the already-initialized indices
`i-1..0`, in reverse order (`0xffffff8008ca307c..0xffffff8008ca3090`), logs
the original error, disables the clocks, disables `vusb33`, and returns that
error. It does not call `phy_exit()` on the PHY whose init failed.

Only after every PHY initializes does the Image loop over the array again and
call `phy_power_on()` at `0xffffff8008ca2f8c`. On failure at index `i`, it
first calls `phy_power_off()` for already-powered indices `i-1..0` in reverse
order (`0xffffff8008ca3118..0xffffff8008ca3134`), then logs the error, calls
`phy_exit()` for all initialized PHYs in forward order
(`0xffffff8008ca3158..0xffffff8008ca3170`), disables clocks, disables
`vusb33`, and returns the original power-on error. The generic
`phy_power_on()` wrapper has its own regulator/runtime-PM/callback unwind;
its wrapper behavior is covered in `generic-phy-core-callback-review-20261201.md`.

When all PHYs power on successfully, the Image proceeds to IP software reset
and the selected HOST/OTG/PERIPHERAL initialization branch. For the
authenticated factory FDT, the MTU3 `phys` property supplies two PHYs; this is
an input-derived loop count, not a claim that either runtime callback
succeeded.

## Active-source comparison

The inlined Image order and error edges match active source:

- `ssusb_rscs_init()` enables `vusb33`, calls `ssusb_clks_enable()`, initializes
  all PHYs, then powers them on (`mtu3_plat.c:225–260`).
- `ssusb_phy_init()` exits only prior successful PHYs in reverse order on an
  init error (`mtu3_plat.c:95–112`).
- `ssusb_phy_power_on()` powers off only prior successful PHYs in reverse
  order on a power-on error (`mtu3_plat.c:124–140`).
- The caller-side labels then call `ssusb_phy_exit()` where applicable,
  disable clocks, and disable `vusb33`; the same order is visible in the Image
  failure branches. The separate CCF report covers clock-helper rollback.

No source discrepancy was found in this bounded startup/unwind sequence; no
patch was needed. The review does not prove regulator/provider availability,
clock callbacks, PHY callback success, hardware register readiness, later
gadget/host success, or runtime probe outcome. It closes only the shared
resource acquisition and error-unwind slice of the broader MTU3 startup row.
Static only; no config generation, build, test, device operation, boot, or
flash was performed.
