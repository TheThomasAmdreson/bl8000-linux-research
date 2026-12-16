# RT Regmap API check against the BL8000 Image — 2026-12-09

## Evidence

- Exact analyzed kernel: `vendor-4.19.Image`, SHA-256
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- The saved KALLSYMS decoder validates 168,096 symbols and the marker table.
  Stock `.config` has `CONFIG_RT_REGMAP=y`.
- Bounded Image disassembly for the exported RT Regmap implementation is saved
  as `rt-regmap-core-exports-disassembly-20261209.s`, SHA-256
  `13803877f0b377272fc2404f9686f2fcf843fd0275a604ce4fddc3e8dc0f2702`.

## Confirmed exported surface

| API | Image VA | CFI entry |
| --- | ---: | ---: |
| `rt_regmap_device_register_ex` | `0xffffff8008b9cf78` | `0xffffff8009259324` |
| `rt_regmap_device_unregister` | `0xffffff8008b9d664` | `0xffffff80092572f4` |
| `rt_regmap_block_read` | `0xffffff8008b9cd7c` | `0xffffff8009255b10` |
| `rt_regmap_block_write` | `0xffffff8008b9cc04` | `0xffffff80092582f8` |
| `rt_regmap_reg_read` | `0xffffff8008b9c694` | `0xffffff800924f890` |
| `rt_regmap_reg_write` | `0xffffff8008b9c3f0` | `0xffffff80092579a0` |
| `rt_regmap_update_bits` | `0xffffff8008b9c8f0` | `0xffffff800924f888` |
| `rt_regmap_cache_reload` | `0xffffff8008b9cef0` | `0xffffff800925106c` |

The exact bounded `rt_regmap_block_read/write` entries forward the register,
byte count and data buffer to the selected device callback under the
per-device semaphore. The callback CFI target is checked against the function
pointer table before the indirect call. The register-read wrapper writes its
second and third integer arguments into 32-bit slots at offsets 0 and 8 of the
second argument, sets internal mode 1, then invokes that same path. The
register-write wrapper sets internal mode 0 and writes its third/fourth integer
arguments into those two slots. Slot meanings are left unnamed pending the
caller/object cross-check.

The registration implementation takes six arguments:
`(properties, fops, parent, client, dev_addr, drvdata)`. It validates non-null
properties and callbacks, allocates the device, copies properties into it,
stores callbacks/client/address, validates register-map order and sizes,
registers the device, initializes cache state and dispatch functions, and
returns the device pointer. The exported Image symbol is
`rt_regmap_device_register_ex`; a convenience wrapper named
`rt_regmap_device_register` is not present in KALLSYMS, so any such source-level
name must be provided by a macro/inline wrapper and still needs exact callsite
reconciliation.

## Active reconstruction impact

- Active `drivers/misc/mediatek/rt-regmap/rt-regmap.c` includes
  `<mt-plat/rt-regmap.h>`, but that header is absent from
  `sources/linux-4.19.191-stock-reconstruction`.
- Active MT6360 TCPC source depends on `struct rt_regmap_properties`,
  `struct rt_regmap_fops`, `RT_REG_DECL`, `rt_regmap_device_register`, block
  read/write and cache reload. The captured stock configuration enables this
  API, and the TCPC route is part of the USB/Type-C path.
- Other archived kernel trees contain same-named headers, but none is treated
  as BL8000 source evidence. Reconstruct the active header from the active
  implementation/callers and verify each ABI-sensitive claim against the
  exact Image before treating this build gate as closed.

No active header was added, and no build or device operation was run. Open
work remains: complete callsite/CFI cross-checks, exact `rt_regmap_device`
layout anchors used by Image callbacks, and reconstruction of the missing
declarations/macros without importing a different device tree's header.
