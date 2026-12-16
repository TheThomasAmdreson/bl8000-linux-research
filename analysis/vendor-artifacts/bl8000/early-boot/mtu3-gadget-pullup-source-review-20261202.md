# MTU3 gadget pullup Image/source review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS symbol `mtu3_gadget_pullup`: `0xffffff8008ca9e9c..0xffffff8008caa05c`.
- Bounded Image listing: `mtu3-gadget-pullup-stock-disassembly-20261202.s`.
- Helper addresses: `mtu3-gadget-pullup-kallsyms-20261202.txt`.
- Candidate: `drivers/usb/mtu3/mtu3_gadget.c::mtu3_gadget_pullup()` and tail field in `mtu3.h`.

## Recovered behavior

The function receives `gadget` in `x0`, `is_on` in `w1`; `gadget_to_mtu3()` subtracts `0xa0`. Its dynamic-debug message precedes controller IRQ masking. It calls `disable_irq(mtu->irq)` at `0xffffff80082ae6d4`, then takes `mtu->lock` with IRQ-save semantics. It normalizes `is_on` to boolean.

- If `mtu->is_active` is false, it only stores `softconnect=is_on`.
- Otherwise, if the requested value differs from `softconnect`, it stores the new value. Turning off calls `mtu3_nuke_all_ep(mtu)` at `0xffffff8008ca9398` first; both transitions then call `mtu3_dev_on_off(mtu,is_on)` at `0xffffff8008ca57e4`.
- It releases the lock and unconditionally reenables the controller IRQ with `enable_irq(mtu->irq)` at `0xffffff80082ae8c8`.
- On an on-request, if the byte at `mtu+0x5b4` bit 0 is clear, it logs `update gadget-ready property`, checks `dev->of_node` for property `gadget-ready`, and if absent logs `no gadget-ready node`, allocates a zeroed `struct property` of size `0x58` with `GFP_KERNEL`, assigns its `name`, and calls `of_add_property()`.
- Allocation failure logs `kzalloc failed`; add failure logs `add prop failed`. Both return zero and leave the one-time flag clear. If the property already exists or adding it succeeds, stock sets bit 0 at `mtu+0x5b4`. The allocation uses `0x6080c0`, which decodes under the captured 4.19 GFP layout to `GFP_KERNEL | __GFP_ZERO`.

The callback targets/arguments and key BL Image offset callsites are: `disable_irq(mtu->irq)` at `0xc29ec4`; `mtu3_nuke_all_ep(mtu)` at `0xc29f24`; `mtu3_dev_on_off(mtu,is_on)` at `0xc29f30`; `enable_irq(mtu->irq)` at `0xc29f44`; `of_find_property(dev->of_node,"gadget-ready",NULL)` at `0xc29f7c`; `kmem_cache_alloc_trace(...,0x6080c0,0x58)` at `0xc29fa8`; and `of_add_property(dev->of_node,prop)` at `0xc29fbc`. `_dev_info` callsites use the exact Image strings at `0x9911041` (`update gadget-ready property\n`) and `0x97b7d16` (`no gadget-ready node\n`). The error printk strings are at `0x98d767e` (`kzalloc failed\n`) and `0x9983611` (`add prop failed\n`), each with the stock `KERN_ERR` prefix.

The current source had omitted the IRQ disable/enable pair, endpoint drain on active pullup-off, and Device Tree property side effect. Those operations have now been restored in `mtu3_gadget_pullup()`. Added `gadget_ready_property_present` after `hw_version`; the Image address is immediately after the last proved `mtu` scalar and the new field is a separately aligned 32-bit bitfield whose bit 0 matches the Image byte access. Its semantic meaning is inferred from the guard and set sites.

The dynamic property has an identified Linux consumer: MT6360 charger `is_usb_rdy()` follows the charger DT node's `usb` phandle and tests `gadget-ready` on the MTU3 node. The captured initial FDT has no such property; stock `mtu3_gadget_pullup()` adds it, allowing `__mt6360_enable_usbchgen()`'s CDP-ready poll to exit. Image/source and runtime details are in `mt6360-gadget-ready-handshake-review-20261202.md`. This is a charger handoff; no LK consumer is established.

## Comparison and boundary

The branch conditions, call arguments/order, lock/IRQ sequence, property name, allocation size/zeroing flags, error logs and success flag update are bounded by the Image and now represented in source. The function's broad endpoint-disable/USB link effects are delegated to the separately reviewed `mtu3_nuke_all_ep()` and `mtu3_dev_on_off()` bodies. The nested property-registration path is now bounded-closed against active source through `of_add_property()` → `__of_add_property_sysfs()` → `safe_name()` → `sysfs_create_bin_file()`; reports are `of-add-property-image-source-review-20261214.md`, `of-add-property-sysfs-helper-image-source-review-20261214.md`, `of-safe-name-image-source-review-20261214.md`, and `sysfs-create-bin-file-image-source-review-20261214.md`. The exact original vendor field name and selected-compiler bytes remain unknown; no runtime claim is made for attempt #103.

No build, test, boot, flash, or device operation was performed after the source correction.
