# MTK USB extcon probe: Image-to-source closure

Date: 2026-12-04  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image listing: `extcon-probe.s`, SHA-256 `0946056a5283d3bd6b227843bbba53fb11151f8d9822655eb64589fc97144115`  
Active candidate: `sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/extcon/extcon-mtk-usb.c`, SHA-256 `0f83dfc5910c7a80a0f992e2c0db977df9183af10cb97a0f7248d7fa14ca5456`.

## Function boundary and arguments

The saved listing begins `mtk_usb_extcon_probe` at Image file offset `0xb27354` (VMA `0xffffff8008ba7354`, established Image base `0xffffff8008080000`). Its normal return is reached at `0xb27a9c` through the common success path; the tail at `0xb27ab4` calls the stack-check failure routine. The C ABI is `int probe(struct platform_device *pdev)`, with `pdev` in `x0`; `dev` is `&pdev->dev`. Probe state is the allocated `struct mtk_extcon_info *` held in the preserved callee-saved register seen throughout the listing. Exact object offsets and helper ABIs are tracked in `extcon-update-role-source-review-20261203.md`.

## Reconstructed order and return behavior

The Image performs extcon allocation/registration, parses `dev-conn`, adds the role-switch connection, obtains the USB role switch, gets VBUS regulator, reads optional VBUS voltage/current and Type-C bypass/U3 properties, creates `extcon_usb` workqueue, establishes initial NONE role and VBUS-off state, samples/sets up ID GPIO, initializes the `charger` power-supply notifier, and attempts TCPC lookup/notifier registration. It then publishes `g_extcon`, stores platform drvdata, and returns 0.

The current source calls `mtk_usb_extcon_psy_init()` after ID-pin setup and before TCPC setup. The helper gets the `charger` phandle, registers the power-supply notifier, reads ONLINE/AUTHENTIC/USB_TYPE and queues DEVICE when applicable. Probe logs `failed to init psy` on helper error and continues, matching the Image's nonfatal path. Property-read errors are logged and do not abort probe; failed AUTHENTIC read is treated as zero.

### Initial power-supply sample and queued role record (2026-12-05)

The probe listing's inline initial sample is now checked against the helper's
full decision and queue shape. It requests property IDs 4 (ONLINE), 5
(AUTHENTIC), then `0x3b` (USB_TYPE) into stack slots `sp+0x10`, `sp+8`, and
`sp+0`, respectively. ONLINE failure logs and skips the sample. AUTHENTIC
failure logs, writes zero to its slot, and continues. USB_TYPE failure logs
and skips the sample. After logging all three values, the Image skips when
AUTHENTIC is nonzero or ONLINE is false; otherwise `(usb_type | 2) == 3`
selects only values 1 and 3 (USB_TYPE_SDP and USB_TYPE_CDP in this source
tree). On a match, it allocates a zeroed `0x98`-byte role-work record, stores
the extcon pointer at record `+0`, initializes delayed work at `+8`, stores
DEVICE (1) at `+0x90`, and queues that work on CPU 8 using the extcon
workqueue at extcon `+0x20`, delay zero. This is distinct from the power-
supply notifier's `USB_TYPE` values 4/6 check documented in
`extcon-notifier-callback-source-closure-20261204.md`.

The active `mtk_usb_extcon_psy_init()` preserves these branch outcomes: it
uses the corresponding enum constants, does not alter role on a negative
sample, and calls `mtk_usb_extcon_set_role(...DEVICE)` on the positive sample.
That helper allocates the same `0x98`-byte object and uses the role-work
layout/CPU/workqueue recorded in
`extcon-update-role-source-review-20261203.md`. This closes the initial
sample's bounded semantic/ABI slice; it does not prove compiler instruction
parity, the `charger` phandle's runtime provider, or successful execution on
attempt #103. No build, test, device operation, or flash was performed.

TCPC lookup failure (`get tcpc device fail`) and TCP notifier registration failure (`register notifer fail`) return errors from the helper, but the probe logs `failed to init tcpc`, continues, publishes state and returns success. The candidate follows that policy. On successful notifier registration it saves `tcpc_dev`.

Early failure paths now return directly as observed in the Image: role-switch acquisition returns `PTR_ERR`; VBUS regulator acquisition logs `failed to get vbus` and returns its pointer error; workqueue allocation failure returns `-ENOMEM`. ID-pin initialization failure is logged but probe continues. These branches do not enter the former candidate cleanup labels; those labels are absent from the current probe.

## Evidence and limits

Image string-table offsets corroborate the paths: `failed to get usb role` at `0x188fd41`, `failed to get vbus` at `0x1868a44`, `failed to init id pin` at `0x16ea2e0`, `failed to init psy` at `0x16d7ca5`, `get tcpc device fail` at `0x16d7cb9`, `register notifer fail` at `0x1843a91`, and `failed to init tcpc` at `0x18a2f0a`. The review is a static bounded control-flow/source comparison of the saved exact-Image listing; it does not certify compiler output, the final LK FDT, runtime probe success in attempt #103, or full driver/notifier parity. No build, test, phone operation or flash was performed. Remaining USB boot audit items are listed in the main audit status and the extcon role/source review.
