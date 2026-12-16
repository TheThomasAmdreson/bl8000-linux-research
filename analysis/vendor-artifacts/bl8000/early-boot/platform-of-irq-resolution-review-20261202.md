# Platform and OF IRQ resolution review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Exact functions and callsite

| Function | Image VA/range | ABI | Raw listing |
| --- | --- | --- | --- |
| `platform_get_irq` | `0xffffff8008888d7c..0xffffff8008888e60` | `x0=pdev`, `w1=index` | `platform-get-irq-stock-disassembly-20261202.s` |
| `of_irq_get` | `0xffffff8008e793d4..0xffffff8008e7948c` | `x0=node`, `w1=index` | `of-irq-get-stock-disassembly-20261202.s` |

The exact `ssusb_gadget_init` Image body calls `platform_get_irq(pdev, 0)` at
`0xffffff8008ca6820`, stores its result in `mtu->irq` (`mtu+0x28`), and returns
immediately on a negative result before mapping `mac` or initializing the USB
controller. Source comparison: `drivers/usb/mtu3/mtu3_core.c::ssusb_gadget_init`.

## `platform_get_irq` behavior

The Image reads `pdev->dev.of_node` at platform-device offset `+0x308`. If
present, it calls `of_irq_get(node, index)`. A positive IRQ number is returned
immediately. `-EPROBE_DEFER` (`-517`) is also returned immediately. Other zero
or negative results continue to the resource-table fallback.

The fallback reads `num_resources` at `pdev+0x3c8` and the resource-array
pointer at `pdev+0x3d0`. It scans resources at a `0x60` stride, selecting
`IORESOURCE_IRQ` by `flags & IORESOURCE_TYPE_BITS`. It decrements the requested
index only on matching IRQ resources. Missing resource/index returns
`-ENXIO`. If the selected resource has trigger bits, the Image resolves its
IRQ descriptor with `irq_get_irq_data(r->start)` and applies the trigger via
`irqd_set_trigger_type`; absent IRQ data returns `-ENXIO`. Otherwise the
resource's start value is returned.

This both confirms the restored 96-byte `struct resource` ABI and shows the
direct OF path is preferred over the prebuilt resource table. `of_irq_get`
parses one OF interrupt; its inlined `irq_find_host()` path tests
`irq_find_matching_fwspec` first with `DOMAIN_BUS_WIRED`, then
`DOMAIN_BUS_ANY`. No matching domain returns `-EPROBE_DEFER`; a found domain is
passed to `irq_create_of_mapping()` and its result is returned. The exact
helper addresses are `of_irq_parse_one` `0xffffff8008e783f0`,
`irq_find_matching_fwspec` `0xffffff80082b5788`, and
`irq_create_of_mapping` `0xffffff80082b6a0c`.

## Source comparison and limits

These branches match active `drivers/base/platform.c`, `drivers/of/irq.c`,
and `include/linux/irqdomain.h`; no new source correction was required in the
functions. The exact #103 FDT interrupt specifier, selected IRQ domain, Linux
IRQ number and whether resource fallback ran remain unproven. This static
review does not establish that MTU3 obtained an IRQ on a particular runtime
boot. No build/test/device/flash.

## Authenticated factory FDT and GIC translation (2026-12-12)

The official merged factory FDT
`lk-main-dtb-overlay0-20261130.fdt` (SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`)
sets root `interrupt-parent = <1>`; phandle 1 is `/interrupt-controller`,
compatible `arm,gic-v3`, with `#interrupt-cells = <3>`. MTU3's single named
interrupt is `<0 0x80 4>` (`ssusb_mac`). Under the active
`drivers/irqchip/irq-gic-v3.c::gic_irq_domain_translate()` (source SHA-256
`77e2ebd3ba9a3966f9adfbc6b553f8d88aba30b94569beb1a80ca5de4982eb4d`),
type 0 is SPI, so the GIC hardware INTID is `0x80 + 32 = 160`; flags 4 map
to level-high. The stock Android captured config identifies
`CONFIG_ARM_GIC_V3=y` (config SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`).

This composes the already reviewed Image `platform_get_irq(pdev, 0)` →
`of_irq_get()` → OF parse/domain-map path with the factory FDT and active GIC
translation source. It identifies the static controller and hardware
interrupt input, but not a runtime `irq_domain` registration, Linux virq
assignment, resource-request success, or the exact final LK-mutated tree for
every boot. The source review is static; no new Ghidra export or kernel edit
was needed, and no #103 candidate DTB was used.

The same-run post-LK `diagnostics/alpine-stock-20261125/live.dtb` (SHA-256
`335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231`)
contains the same MTU3 interrupt tuple, inherited parent phandle 1, and GICv3
compatible. This independently confirms that this ordinary captured stock
handoff retained the merged-tree IRQ inputs after LK fixups. It still does
not expose the runtime domain mapping or Linux virq, and it is not evidence
about #103.
