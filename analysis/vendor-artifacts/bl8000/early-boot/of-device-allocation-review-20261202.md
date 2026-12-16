# OF platform-device allocation review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Function identities and ABI

| Function | Image VA/range | ABI | Listing |
| --- | --- | --- | --- |
| `of_device_alloc` | `0xffffff8008e728b0..0xffffff8008e72a84` | `x0=np`, `x1=bus_id`, `x2=parent` | `of-device-alloc-stock-disassembly-20261202.s` |
| `of_device_make_bus_id` | `0xffffff8008e72a84..0xffffff8008e72b9c` | `x0=struct device *dev` | `of-device-make-bus-id-stock-disassembly-20261202.s` |

Calls from the allocator resolve through exact Image KALLSYMS: `platform_device_alloc`
(`0xffffff8008889180`), `of_address_to_resource` (`0xffffff8008e77930`),
`of_irq_count` (`0xffffff8008e7957c`), and
`of_irq_to_resource_table` (`0xffffff8008e795e4`). Bus-ID creation uses
`of_get_property` (`0xffffff8008e6f594`) and `of_translate_address`
(`0xffffff8008e77060`).

## Reconstructed behavior

`of_device_alloc` creates an initially named `platform_device` with
`PLATFORM_DEVID_NONE`. It counts translated address resources by repeatedly
calling `of_address_to_resource(np, index, &temp_res)` until failure, then
counts IRQs with `of_irq_count(np)`. If either count is nonzero it allocates
`num_reg + num_irq` resource slots. The Image's overflow-checked allocation
multiplies that count by `0x60` bytes per slot. It records the count and pointer
at platform-device offsets `+0x3c8` and `+0x3d0`, fills address entries, then
fills IRQ entries after them. Failed address conversion triggers the Image's
`WARN_ON` path; an incomplete legacy IRQ table emits debug output. Allocation
failure drops the device and returns NULL.

It then retains the node into `dev->dev.of_node`, sets `dev->dev.fwnode` to
`&np->fwnode`, selects the supplied parent or the global `platform_bus`, and
sets the requested bus ID. With no bus ID it calls
`of_device_make_bus_id()`.

The bus-ID helper starts at the device node and walks toward the root. At each
node it reads `reg`; when `of_translate_address()` succeeds (result is not
`OF_BAD_ADDR`), it builds a name from the translated address and node name,
preserving an existing device name as a suffix when present, then returns. If
translation is unavailable, it prepends that node's basename to the current
device name and continues with the parent.

## Independent IRQ-resource stride check

The adjacent `of_irq_to_resource_table` (`0xffffff8008e795e4..0xffffff8008e79654`)
is saved as `of-irq-to-resource-table-stock-disassembly-20261202.s`. It calls
`of_irq_to_resource` for each index, stops on a result below 1, and advances
the destination pointer by exactly `0x60` bytes per IRQ. Active
`drivers/of/irq.c` advances a `struct resource *` in its source loop, so this
is an independent emitted-code confirmation that the stock `sizeof(struct
resource)` is `0x60`. This matters directly for the MTU3 device's IRQ resource
array. The exact number and values of MTU3 IRQs remain dependent on the final
#103 FDT.

## Source correction

The active `include/linux/ioport.h` previously lacked four Android KABI reserve
slots present in the BL8000 donor. The Image's `0x60` allocation stride proves
the required `struct resource` size is 96 bytes. The base fields in the active
header account for 64 bytes; four `ANDROID_KABI_RESERVE()` `u64` fields add the
remaining 32 bytes without moving the established fields. Restored the four
reserve slots and the `<linux/android_kabi.h>` include. This is an ABI/layout
correction, not merely a matching allocation constant.

The function behavior otherwise matches active `drivers/of/platform.c`; no
other source change was needed. Exact resource counts, addresses, IRQ values
and final names depend on the #103 final FDT and resource-translation state.
No build/test/device/flash.


## Active-tree bounded recheck — 2026-12-12

Rechecked the saved Image range `0xffffff8008e728b0..0xffffff8008e72a84` against active `drivers/of/platform.c` after the neighboring `of_platform_device_create_pdata` correction. The allocator still matches the reviewed flow: count address resources until `of_address_to_resource` fails; count IRQs; allocate the combined resource array using the restored 0x60-byte `struct resource`; fill address resources then IRQ resources; retain the OF node and fwnode; select supplied parent or `platform_bus`; set explicit bus ID or derive one. The Image listing confirms the overflow-checked combined-size calculation, stores resource count/pointer, advances each destination by 0x60, warns but continues on address-conversion errors, and emits debug handling for incomplete IRQ mapping. Active source implements these loops and ownership/name assignments. No further source discrepancy was found in this allocator wrapper.

This closes the allocator's bounded control/data-flow comparison only. The exact MTU3 resource count, translated addresses, IRQ mappings and final name remain dependent on the final #103 FDT and address/IRQ providers. It does not close the larger `of_platform_bus_create` inlined auxdata/supplier path or runtime device creation. No Ghidra export was needed because the required raw listing and a prior Image/source review were already retained; no build/test/device action was performed.

## Authenticated factory FDT input values (2026-12-12)

The official merged boot-base + factory-DTBO FDT
`lk-main-dtb-overlay0-20261130.fdt` (SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`)
supplies concrete pre-LK-fixup inputs for `/usb0@11201000`: two address/size
tuples, named `mac` and `ippc`, at `0x11201000` size `0x2e00` and
`0x11203e00` size `0x100`; one interrupt tuple `<0 0x80 4>`, named
`ssusb_mac`; and `#address-cells = <2>`, `#size-cells = <2>`. This bus node
has an empty `ranges` property, so the reviewed empty-range address translation
path preserves these two addresses. The allocator therefore takes two
address-resource iterations and an IRQ count of one for this authenticated
factory input; resource ends are inclusive (`0x11203dff` and `0x11203eff`).
The interrupt specifier is recorded as input only: its Linux IRQ mapping
depends on interrupt-domain registration and is not inferred here. This closes
the factory merged-FDT input values, not the post-LK final tree for every boot,
resource registration success, or compiled-object parity. It does not use or
attribute the archived #103 candidate DTB. No source edit or Ghidra export was
needed.

The same-run post-LK `diagnostics/alpine-stock-20261125/live.dtb` (SHA-256
`335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231`)
retains the same two MTU3 `reg` tuples, `reg-names`, empty `ranges`, and IRQ
tuple/name as the authenticated merged factory FDT. Thus those resource
inputs are also confirmed for this captured ordinary stock handoff after LK
fixups. This does not cover other boots, runtime resource creation, or #103.
