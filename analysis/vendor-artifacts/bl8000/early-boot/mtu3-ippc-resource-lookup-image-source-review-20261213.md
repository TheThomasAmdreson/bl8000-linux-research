# MTU3 named `ippc` resource lookup — factory Image/source review

## Identity and evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory function: `platform_get_resource_byname`, VA `0xffffff8008888e9c`; next symbol `platform_get_irq_byname` at `0xffffff8008888f10`.
- Raw AArch64 body: `platform-get-resource-byname-stock-disassembly-20261213.txt`, SHA-256 `ad14ebe190c83757b28ea6522e8f1d05789f886f9b7a6f64b6dbdbacb1d46589`.
- KALLSYMS and caller args: `platform-get-resource-byname-kallsyms-lookup-20261213.txt`.
- MTU3 caller: `mtu3_probe` at VA `0xffffff8008ca2b8c`; direct call at `0xffffff8008ca2e94` in saved `mtu3-probe.s` (SHA-256 `f993ea37dc75de5623361ac4fb948022a6acc7f039c2eea7e15b1dc6b43df07d`).
- Active implementation: `sources/linux-4.19.191-stock-reconstruction/drivers/base/platform.c:163–179`.
- FDT/resource inputs: `factory-usb-fdt-resource-closure-20261211.md` and `of-device-allocation-review-20261202.md`.

## Caller arguments and FDT join

At the callsite, the factory Image passes `(pdev, IORESOURCE_MEM, "ippc")`: `x0=pdev`, `w1=0x200`, and `x2` points to the exact Image string at file offset `0x16f0c14` (`"ippc\0"`). The caller obtains the returned resource in `x1`, passes `&pdev->dev` in `x0` to `devm_ioremap_resource()`, stores that mapping in the SSUSB state at `+0x18` (`ippc_base`), and propagates an error pointer. This is the second call in the inlined `get_ssusb_rscs()` sequence; the earlier `mac` mapping is a separate resource lookup.

The authenticated factory merged FDT gives `/usb0@11201000` two memory resources and matching names in order: `mac` at `0x11201000` size `0x2e00`, then `ippc` at `0x11203e00` size `0x100`. The corresponding `of_device_alloc()` report establishes resource name/record creation. Thus the exact named lookup selects the second MEM resource for this saved factory FDT input; its inclusive range is `0x11203e00..0x11203eff`. This is a static input-to-resource join, not proof that the runtime claim/map succeeded on a particular boot.

## Factory body compared with active source

The Image reads `num_resources` and the resource-array pointer from `platform_device`, then walks entries in order using the 0x60-byte `struct resource` stride. A null name skips the entry. Otherwise it masks `flags` with `0x1f00` (`IORESOURCE_TYPE_BITS`), compares that value with the requested type, and only on a type match calls `strcmp(resource->name, requested_name)`. A zero string comparison returns that resource; exhaustion returns NULL. Factory KALLSYMS resolves the sole direct call in this body, `0xffffff800808c72c`, as `strcmp`.

This matches active `platform_get_resource_byname()` at `drivers/base/platform.c:163–179`, including null-name skipping, type-before-name matching, array order and NULL on no match. The active `resource_type()` mask is `IORESOURCE_TYPE_BITS=0x1f00`; `IORESOURCE_MEM=0x200`. No source discrepancy or patch is indicated. The following `devm_ioremap_resource()` validation, resource claim, map and unwind is separately reviewed in `devm-ioremap-resource-source-review-20261204.md`.

## Scope limits

This closes the generic helper body at bounded control-flow scope and the MTU3 `ippc` caller/FDT edge. No complete Ghidra incoming-xref export was requested because the retained full raw body is a short, direct loop and the checked boot path is established from the caller listing; other users of the generic helper are not closed by this report. Pseudocode adds no needed branch information here; no table is involved. No compiled-object parity, runtime resource registration/mapping success, final LK FDT for other runs, or #103-specific values are inferred. Static only; no build, test, config generation, device action, boot or flash.
