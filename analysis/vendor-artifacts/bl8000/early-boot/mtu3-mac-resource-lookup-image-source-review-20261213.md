# MTU3 named `mac` resource lookup — factory Image/source review

## Identity and retained evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory `ssusb_gadget_init` VA: `0xffffff8008ca67dc`.
- Callsite: `0xffffff8008ca684c`, in `ssusb-gadget-init-stock-disassembly-20261202.s` (SHA-256 `266db852e89baaa7f6280e379d3ada9abbe6f4866acbe70e6c210ec2131ca758`).
- Generic helper: `platform_get_resource_byname` at `0xffffff8008888e9c`; raw body and active-source comparison are in `platform-get-resource-byname-stock-disassembly-20261213.txt` and `mtu3-ippc-resource-lookup-image-source-review-20261213.md`.
- Active caller source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_core.c`, `ssusb_gadget_init()` / `platform_get_resource_byname()` around lines 889–899.
- FDT identity and resource inputs: authenticated merged stock FDT SHA-256 `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`; see `factory-usb-fdt-resource-closure-20261211.md` and `of-device-allocation-review-20261202.md`.

## Call arguments, ordering, and FDT join

At `0xffffff8008ca684c`, the factory passes `(pdev, IORESOURCE_MEM=0x200, "mac")` to `platform_get_resource_byname`; the exact string is loaded from the Image's read-only data. It passes the returned resource and `&pdev->dev` to `devm_ioremap_resource()` at `0xffffff8008ca685c`, saves the result in `mtu+0x18` (`mac_base`), and returns the mapping error if it is an error pointer. This agrees with the active `ssusb_gadget_init()` source.

The helper's already-reviewed Image body walks resource records in array order, requires the requested resource type, then compares the exact name. For the authenticated `/usb0@11201000` FDT, the first MEM entry is named `mac`, at `0x11201000`, size `0x2e00` (inclusive end `0x11203dff`); it therefore selects resource index 0. The separate `ippc` call in `mtu3_probe()` at `0xffffff8008ca2e94` selects resource index 1 at `0x11203e00`, size `0x100` (inclusive end `0x11203eff`). Thus the static probe sequence obtains/maps `ippc` in the shared-resource path before the gadget initializer obtains/maps `mac`.

## Source comparison and scope

The `ssusb_gadget_init()` listing confirms the named lookup and mapping call sequence summarized in `ssusb-gadget-init-source-review-20261202.md`; the generic helper body matches active `drivers/base/platform.c:163–179`. The address-to-resource join uses the authenticated merged factory FDT and `of_device_alloc()` resource-name construction evidence. The following `devm_ioremap_resource()` behavior is separately reviewed in `devm-ioremap-resource-source-review-20261204.md`. No source discrepancy or patch is indicated.

This is a bounded static caller/FDT edge. It does not prove that the resource was created, claimed, or mapped at runtime, identify the final FDT in attempt #103, or close all MTU3 suppliers and probe/defer paths. The retained caller listing is not a complete incoming Ghidra xref inventory; pseudocode and a data table are unnecessary for this direct call/tuple join. No build, test, config generation, device action, boot, or flash was performed.
