# MTU3 probe startup-route review

## Evidence boundary

- Factory `vendor-4.19.Image` SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS `mtu3_probe`: `0xffffff8008ca2b8c`; next function `mtu3_remove`: `0xffffff8008ca34d8`.
- Bounded raw listing: `mtu3-probe.s` (Image offsets, from the retained factory Image wrapper).
- Candidate: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_plat.c`.
- Static only; no build, boot, flash, or device operation.

## Probe and route findings

The Image allocates/zeros the `ssusb_mtk` state, sets the 32-bit coherent DMA mask, attempts to rename the platform device to the DT node name, installs driver data, then obtains the SSUSB resources. After `device_rename` it checks the return and optionally logs; it does not separately write `platform_device.name`. The probe then enables runtime PM/async suspend, initializes shared regulator/clock/PHY resources, performs the IP software reset, and branches on `dr_mode`. The control-flow order agrees with the candidate probe flow; a previously added manual `pdev->name` synchronization was unsupported and has been removed.

The DT-resource parser is partly inlined into the Image function. Its four vendor boolean assignments are the previously recovered non-semantic-name mapping recorded in `mtu3-probe-property-field-mapping-20261201.md`; the active source now reproduces the observed byte stores. The optional-clock behavior is separately covered in `mtu3-optional-clock-api-analysis-20261201.md`.

Image enum dispatch establishes the startup branches:

- PERIPHERAL (`dr_mode == 2`): call `ssusb_gadget_init()` and then initialize the DP-pullup work item.
- HOST (`dr_mode == 1`): call `ssusb_host_init()` and then initialize the work item.
- OTG (`dr_mode == 3`): call gadget init, then host init, then `ssusb_otg_switch_init()`. Only after the switch init succeeds does probe initialize DP-pullup work and return success.
- Other values: log unsupported mode and return `-EINVAL`.

The error edges unwind in reverse ownership order: OTG-switch failure exits host then gadget; host-init failure exits gadget; all mode initialization failures exit shared resources; common-init failure releases runtime PM. Early DMA/resource failures return before those resources are acquired. This matches the active source labels and their ordering.

### Platform-name store correction (2026-12-03)

At Image `0xffffff8008ca2cc0..0xffffff8008ca2ce0`, the probe passes
`dev` and `of_node->name` to `device_rename`, checks its return, and logs on
failure. The next state write is `ssusb` into `dev->driver_data` at `+0xc8`;
there is no store to `platform_device.name`. Removed the reconstruction's
additional `pdev->name = pdev->dev.kobj.name` assignment and corrected the
earlier sentence that said the Image updates the platform name. This aligns
the source with the observed probe operations; no build or runtime validation
was performed.

For the captured factory DT, `dr_mode="otg"`, so the static route is the OTG branch. The separate `ssusb_gadget_init()` review establishes that gadget setup initially calls `mtu3_stop()` in OTG mode; the role-switch callback is therefore responsible for later device activation. The call to the initial NONE-role setter and its effects are documented in `ssusb-otg-switch-init-analysis-20261201.md` and `ssusb-role-switch-state-machine-20261201.md`.

## Limits and remaining work

The inlined resource-parser comparison is recorded in
`mtu3-get-ssusb-rscs-source-review-20261205.md`. That follow-up resolves the
PHY-count call, branch sequence, and allocation API/flags: `devm_kcalloc()` in
the active source is equivalent here to the Image's `devm_kmalloc(count << 3,
GFP_KERNEL | __GFP_ZERO)`. Do not retain the earlier allocation discrepancy
as an open item. A successful platform probe still does not prove that either
T-PHY or MTU3 bound successfully on attempt #103, that a particular role-
switch event occurred, that ACM enumerated, or that the LK watchdog was
serviced. Those require exact handoff/runtime evidence. Full helper/CFI/source
closure and configuration/dependency closure remain open.
