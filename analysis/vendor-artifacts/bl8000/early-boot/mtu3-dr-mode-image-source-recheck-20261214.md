# Factory MTU3 `dr_mode` dispatch — direct Image/source recheck

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS: `mtu3_probe`, VA `0xffffff8008ca2b8c`.  
Saved raw listing: `mtu3-probe.s`, SHA-256
`f993ea37dc75de5623361ac4fb948022a6acc7f039c2eea7e15b1dc6b43df07d`.  
Saved pseudocode: `mtu3-probe-image-pseudocode-20261213.c`, SHA-256
`700c165e36078e5dbaf9ac9610ea2897a257d4dcefcece853105cf94be0375df`.  
Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_plat.c`,
SHA-256 `b91e0a04ad13b4e4a34c59d2acbc172b92cc58f6a014134f9fbecd96419c9f8d`.

## Checked Image branch

Reused the retained raw listing, pseudocode, and entry-xref export; no new
Ghidra query was needed. After the inlined IP software-reset sequence, the
Image loads `ssusb->dr_mode` from `ssusb+0x128` at Image offset `0xc23030`,
sets `ssusb->is_host` at `ssusb+0x12c` from the comparison with peripheral
mode (`2`), then dispatches:

| Factory condition | Image call path | Active source |
| --- | --- | --- |
| mode `1` (host) | `ssusb_host_init()` at `0xc230b8`, then shared success block | `mtu3_plat.c:532–538` |
| mode `3` (OTG) | `ssusb_gadget_init()` at `0xc2305c`, `ssusb_host_init()` at `0xc230b8`, `ssusb_otg_switch_init()` at `0xc23288`, then shared success block | `mtu3_plat.c:539–555` |
| mode `2` (peripheral) | `ssusb_gadget_init()` at `0xc230d4`, then shared success block | `mtu3_plat.c:525–531` |
| other | diagnostic and `-EINVAL` | `mtu3_plat.c:556–559` |

There is no emitted single-role override store between the reset and the
`dr_mode` load at `0xc23030`; dispatch consumes the field established by the
preceding inlined resource parser. The authenticated merged factory FDT gives
`/usb0@11201000` `dr_mode = "otg"` (see
`factory-usb-fdt-resource-closure-20261211.md`). Thus the Image-backed static
input selects the OTG sequence. The captured config's `DUAL_ROLE=y` and
single-role symbols unset are consistent, but that config is not treated as
cryptographic provenance for the Image; the emitted Image branch is the
authority for this conclusion.

Active source retains the same conditional `IS_ENABLED(CONFIG_USB_MTU3_HOST)` /
`CONFIG_USB_MTU3_GADGET` overrides before `is_host` and the switch. With both
single-role selectors unset in the active target defconfig, those conditions
do not fire and the FDT value reaches the same OTG branch. Existing focused
reports cover the branch error unwind and success work-item setup. No source
discrepancy or patch was found here.

## Limits

This verifies the static mode-selection and dispatch edge for the authenticated
factory FDT input. It does not prove that runtime probe reached this branch,
that any initializer succeeded, that a role event occurred, or that USB ACM
enumerated. It does not establish exact #103 handoff contents. Static only;
no build, test, config generation, device run, boot, or flash.


## Revalidation after source updates (2026-12-15)

Recomputed the SHA-256 values directly from the retained files. The
pseudocode digest is `700c165e36078e5dbaf9ac9610ea2897a257d4dcefcece853105cf94be0375df`
(the earlier header contained a transposed character). The raw listing and
xref TSV digests above match their files. Active `mtu3_plat.c` is now
`b91e0a04ad13b4e4a34c59d2acbc172b92cc58f6a014134f9fbecd96419c9f8d` after
the separately documented resume PHY-error correction. Rechecking the mode
setup against current source leaves the Image comparison unchanged: `dr_mode`
is read from the resource parser's stored value; `is_host` is false only for
peripheral mode; OTG calls gadget, host, then switch. The official merged FDT
selects OTG. No new source mismatch was found. Config artifacts are supporting
context and are not used to claim the factory Image's build provenance.
