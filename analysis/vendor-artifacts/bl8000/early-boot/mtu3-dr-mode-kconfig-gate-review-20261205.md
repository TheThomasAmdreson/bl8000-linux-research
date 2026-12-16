# MTU3 DT `dr_mode` versus Kconfig override — 2026-12-05

## Finding

The current reconstructed `drivers/usb/mtu3/mtu3_plat.c::mtu3_probe()` first
gets `ssusb->dr_mode` from the Device Tree with `usb_get_dr_mode(dev)` and
defaults UNKNOWN to OTG. It then conditionally overwrites that value:

```c
if (IS_ENABLED(CONFIG_USB_MTU3_HOST))
	ssusb->dr_mode = USB_DR_MODE_HOST;
else if (IS_ENABLED(CONFIG_USB_MTU3_GADGET))
	ssusb->dr_mode = USB_DR_MODE_PERIPHERAL;
```

Thus a host-only or gadget-only build disregards a DT `dr_mode = "otg"` for
the driver's startup branch. With dual-role selected, both individual
single-role symbols are unset and the DT OTG value survives. For this device,
that distinction selects `ssusb_gadget_init()`, `ssusb_host_init()`, and
`ssusb_otg_switch_init()` together; gadget-only instead takes the peripheral
branch and skips host/OTG role-switch setup. The branch semantics are static
source observations; this review did not infer the role actually taken in
attempt #103.

## Configuration evidence

| Configuration artifact | `USB_MTU3` | `USB_MTU3_HOST` | `USB_MTU3_GADGET` | `USB_MTU3_DUAL_ROLE` | SHA-256 |
|---|---:|---:|---:|---:|---|
| Captured stock config `build/stock-config-audit/.config` | y | n | n | y | `cddf37c99e29385c9186e38fc2abf67c157d33f4444f2dc3437f8da58d296a35` |
| Stock config resolved through active Kconfig, 2026-12-05 | y | n | n | y | `c4728a5113e368f8520ffc9a192d35f2a8c6cd6f761410e588294ad73046cf4e` |
| Active BL8000 initramfs defconfig | y | n | n | y | defconfig SHA `24489ebcd678cdfee58c790573d190f263da535ebcd7a7cc8ebce7d81301d99e` |
| Active BL8000 defconfig resolved, binderfs variant | y | n | n | y | `41c91afc7fe351c26697185f8a1f77d23999e4d9cb0cb79c2f70966a74ef56ed` |
| Existing `build/independent-kernel6-reconstructed/.config` | y | n | y | n | `877f747c4d26c2ee14c423a893b86880e442b9990930ee2fbf7841099e79f2ae` |

The saved stock `.config` is a runtime capture, not embedded build metadata in
the Image, and resolving it through this reconstructed Kconfig is not proof of
the exact factory compiler inputs. It is nevertheless consistent with the
factory boot evidence for dual-role operation and with the current target
defconfig. The `independent-kernel6-reconstructed` config is a separate
existing build artifact; if paired with this source it enables the gadget-only
override and does not preserve the factory DT-selected OTG path. It must not be
used as the config for the stated stock-like 4.19 target.

## Source and boot-route relationship

- `get_ssusb_rscs()` reads DT `dr_mode`; UNKNOWN defaults to OTG.
- In dual-role configuration neither override fires, so the OTG case reaches
  gadget init, host init, and OTG switch init, matching the prior
  `mtu3-probe-startup-route-review-20261202.md` analysis of the captured DT.
- `ssusb_gadget_init()` initially stops gadget hardware in OTG mode. The role
  switch later starts device mode; see `ssusb-role-switch-state-machine-20261201.md`.
- `CONFIG_USB_MTU3_GADGET=y` changes `mtu3_probe()` to peripheral-only mode,
  so that later OTG switch route is absent. This is a material boot-mode
  divergence even if the build can enumerate as a gadget.

This closes the Kconfig branch interpretation for the reviewed saved configs;
it does not establish exact factory Image configuration provenance, prove
which historical image used the independent config, or prove #103 role events.
No build, test, flash, boot, reboot, or device operation was performed.
