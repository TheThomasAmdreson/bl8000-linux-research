# MTU3 system suspend/resume Image-to-source review (2026-12-11)

## Evidence and scope

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact saved Ghidra project: `../ghidra-project/bl8000-vendor-4.19-corrected.gpr`, program `vendor-4.19.Image`; opened with `-readOnly -noanalysis`.
- `mtu3_suspend`: `0xffffff8008ca3644..0xffffff8008ca3763`.
- `mtu3_resume`: `0xffffff8008ca3764..0xffffff8008ca38d3` (entry was defined only in the disposable read-only session because no saved function boundary existed).
- Captured files: `mtu3-suspend-image-export-20261211.txt`, `mtu3-resume-image-export-20261211.txt`, and the contiguous instruction export `mtu3-pm-image-instructions-20261211.txt`.
- Candidate source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_plat.c`.

## Factory behavior

Both callbacks gate their USB power sequence on `ssusb->is_host` (`ssusb+0x12c`). The factory Image contains a direct SMC sequence in each function, rather than a call to the separately exported `ssusb_set_power_resource()` helper:

- Suspend: `ssusb_host_disable(ssusb, true)`, forward PHY power-off loop, `ssusb_ip_sleep()`, `ssusb_clks_disable()`, `ssusb_wakeup_set(ssusb, true)`, then SMC function `0xc2000527` with request argument `0`.
- Resume: SMC function `0xc2000527` with request argument `1`, `ssusb_wakeup_set(ssusb, false)`, `ssusb_clks_enable()`, then forward PHY power-on loop. If a PHY power-on fails, the Image powers off only already powered PHYs in reverse order, calls `ssusb_ip_sleep()`, and returns that error. Success calls `ssusb_host_enable()` and returns zero; its return value is ignored.

The SMC calls are guarded by `is_host`, not `spm_mgr`. Each also emits the same operation log used by `ssusb_set_power_resource()`. The separately exported helper accepts source modes 2/3 and maps them to SMC requests 0/1, while modes 0/1 are unsupported. Therefore the smallest source-level expression of the exact PM behavior is to call that helper with 2 on suspend and 3 on resume.

## Source correction

Active `mtu3_suspend()` previously omitted the request-0 SMC after wakeup setup; active `mtu3_resume()` omitted the request-1 SMC before wakeup teardown. Both calls are now restored as `ssusb_set_power_resource(ssusb, 2)` and `ssusb_set_power_resource(ssusb, 3)`. This reproduces the observed log/SMC arguments through the reviewed helper and preserves the Image's `is_host` guard and operation ordering. No `spm_mgr` guard was added because the Image does not branch on that field in these two callbacks.

The first source comparison also exposed a second mismatch: `mtu3_resume()` sent a PHY power-on error to `ssusb_clks_disable()`, while the Image reverses only the PHYs already powered, then calls `ssusb_ip_sleep()` and returns the original error without disabling the clocks. Corrected the source error path to call `ssusb_ip_sleep()` and preserve `ret`. Static comparison now agrees at the bounded control-flow level: clock-enable error returns directly; `ssusb_phy_power_on()` performs reverse cleanup of prior PHYs; its error then enters `ssusb_ip_sleep()`; host-enable return is ignored. The factory 4.19 config has `CONFIG_PM=y`, so these callbacks are on the selected source/config route.

## Limits

This closes the bounded system-PM callback bodies and the two missing SMC
effects at source-semantic scope. Factory callback registration is separately
confirmed from the Image's `mtu3_driver.driver.pm` pointer and six-entry
`mtu3_pm_ops` table in
`mtu3-system-pm-callback-registration-image-data-crosscheck-20261211.md`.
The candidate source has not been compiled into an object; PM runtime behavior,
whether a PM event occurred in #103, and the complete MTU3 helper/caller graph
remain open. No build, test, config generation, device operation, or flash was
performed.

SHA-256:

- `mtu3-suspend-image-export-20261211.txt`: `cb68630982d05a108ce05b6ccbb245373872b6ec251df9e86590282dc381e229`
- `mtu3-resume-image-export-20261211.txt`: `7d01bcbd3b379c8e0176d4414a5364c3f1359ad75f5123e882648ee84f94db48`
- `mtu3-pm-image-instructions-20261211.txt`: `d2b19279a735331dcb1ae6fc54c7ed7cb295acb3f64c9fcd30b94c2533ea60f0`
- Active `mtu3_plat.c` after corrections: `a6cc3eab71a7c060e9db3fb5e1a29408732a9ccfc4221cd81142bcd19c6cfead`

## Follow-up correction — suspend IP sleep call

A later source-to-instruction pass found one omitted call in the active
`mtu3_suspend()`: the factory instruction at `0xffffff8008ca36ac` branches to
`ssusb_ip_sleep()` (Image offset `0xc2da3c`) after the forward
`phy_power_off()` loop and before `ssusb_clks_disable()` at `0xffffff8008ca36bc`.
The source previously went directly from `ssusb_phy_power_off(ssusb)` to
`ssusb_clks_disable(ssusb)`. Added `ssusb_ip_sleep(ssusb)` at that exact point
in `drivers/usb/mtu3/mtu3_plat.c`. The call uses `x0 = ssusb`; the helper's
register/port sequence is independently covered in
`ssusb-ip-sleep-image-source-review-20261211.md`.

Updated source SHA-256: `956944f0b1b1b9f8b65ac09a9becb38cf69ceba2dbaa69498ccfd200dfce3953`.
This closes the newly found suspend-order omission at source-semantic scope,
alongside the earlier request-0/request-1 SMC and resume-error-path
corrections. It does not prove callback registration in a post-edit object or
runtime suspend/resume. No build, test, config generation, device operation,
or flash was performed.
