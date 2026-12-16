# MTU3 host-init caller and error-unwind review

Factory `vendor-4.19.Image` SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
`mtu3_probe` begins at VA `0xffffff8008ca2b8c` / Image offset
`0x00c22b8c`; next KALLSYMS symbol `mtu3_remove` is at
`0xffffff8008ca34d8`. The raw byte listing was extracted from that span with
the temporary AArch64 wrapper and LLVM objdump and is saved as
`mtu3-probe-image-disassembly-20261211.s`, SHA-256
`46385770183baff9fb5fd2cf13d96ed6facebe46d2534617a3df9cb01354d1c3`.
Active comparison source `drivers/usb/mtu3/mtu3_plat.c` SHA-256:
`b50e531adfcc4def582a4f76de03668648c5af91e5ae5a7a9d5c009170b9ad9f`.

## The two host-init callers

KALLSYMS xrefs and the factory disassembly identify two calls in the single
`mtu3_probe` function:

| Call VA / offset | Mode path | Failure branch |
|---|---|---|
| `0xffffff8008ca30b8` / `0x00c230b8` | `USB_DR_MODE_HOST` | Saves `ret`, logs `failed to initialize host`, jumps to common `comm_exit` |
| `0xffffff8008ca325c` / `0x00c2325c` | `USB_DR_MODE_OTG`, after successful gadget init | Saves `ret`, logs `failed to initialize host`, jumps to `gadget_exit`, then common `comm_exit` |

The host-only failure does not call `ssusb_host_exit()`. The OTG failure also
does not call `ssusb_host_exit()`; it calls `ssusb_gadget_exit()` because the
gadget had initialized before host init. This matches the active `mtu3_probe`
switch and labels. By contrast, if `ssusb_otg_switch_init()` fails after a
successful host init, the image branches through `host_exit`, so that path
does call `ssusb_host_exit()` before gadget/common cleanup.

The host-exit target itself was checked separately at Image offset
`0x00c25450`, length `0x44`; its exact listing is
`ssusb-host-exit-image-disassembly-20261211.s`, SHA-256
`80c9088a9fe62e8bdc8a5b304f565473502aa6fbf78d1a35354bdb00c01b7406`.
It calls `of_platform_depopulate(dev)`, conditionally calls
`ssusb_set_vbus(&ssusb->otg_switch, 0)` when `is_host` at `ssusb+0x12c` is
true, then calls `ssusb_host_disable(ssusb, false)`. This confirms that the
absence of `ssusb_host_exit()` on the two failure edges also omits these
specific cleanup actions.

## What common cleanup does and does not do

Both host-init failure paths reach the common resource cleanup. The Image
calls `ssusb_clks_disable()`, disables the `vusb33` supply, powers off the
generic PHY array, and exits those PHY handles. It does not call
`ssusb_host_disable()` or `ssusb_host_exit()` on these edges. In particular,
it does not call `ssusb_set_vbus(..., 0)` to pair the earlier
`ssusb_set_vbus(..., 1)` in `ssusb_host_init()`.

Earlier conditional inference (narrowed by the 2026-12-14 return-reachability
review): if `ssusb_set_vbus(..., 1)` enabled a non-NULL VBUS regulator and
`of_platform_populate()` then failed, this caller CFG contains no matching
VBUS regulator disable. But the factory `of_platform_populate()` ignores
child-create errors and returns zero for the authenticated non-NULL MTU3 OF
root. Thus child-population failure cannot trigger this scenario on that
factory path; do not treat the hypothesized VBUS leak as an explanation for
the factory boot. The generic NULL-root lookup failure is outside the
authenticated FDT input. See
`mtu3-host-init-populate-return-reachability-image-review-20261214.md`.

The regulator-core consequence is confirmed against the active 4.19 source:
`drivers/regulator/core.c::_regulator_put()` only removes/releases the consumer
handle and does not call `regulator_disable()`; its API comment explicitly
requires consumers to balance every successful enable before `regulator_put()`.
Thus devres release alone would not balance an unmatched enable count if that
generic hypothetical path were ever reached; the active factory child-error
path does not return the triggering `of_platform_populate()` failure.

The source and Image agree at the inspected caller edges. This closes only
these caller/unwind slices, not the whole `mtu3_probe`, child-platform probe
chain, USB ACM path, exact #103 handoff, or LK watchdog diagnosis. No build,
test, config generation, device action or flash was performed.

## 2026-12-14 return-reachability correction

The caller CFG above remains accurate for a nonzero `ssusb_host_init()`
result, but the earlier conditional example that attributed such a result to
`of_platform_populate()` failing on child creation was too broad. The factory
`of_platform_populate()` with a non-NULL root ignores each
`of_platform_bus_create()` result, resumes supplier sync-state, marks the
root populated, and returns zero. The authenticated MTU3 OF node supplies
that non-NULL root to `ssusb_host_init()`. Its preceding `ssusb_host_setup()`
is void and its internal status returns are ignored. Therefore child creation
or child probe errors do not reach the host-init failure labels in this
factory path, and the earlier conditional VBUS-unbalance scenario is not a
supported child-population-failure explanation. The generic NULL-root lookup
failure remains outside the authenticated FDT path. See
`mtu3-host-init-populate-return-reachability-image-review-20261214.md`.
