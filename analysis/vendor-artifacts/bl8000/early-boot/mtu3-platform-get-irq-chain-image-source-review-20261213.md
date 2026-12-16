# MTU3 `platform_get_irq(0)` chain — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Authenticated merged base+DTBO FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`

## Newly exported evidence

Saved Ghidra project `bl8000-vendor-4.19-corrected` was opened read-only with
analysis disabled. A single batch exported the two functions whose prior
evidence had raw listings but lacked function pseudocode and direct xrefs:

| Function | Image VA | Raw instructions | Recorded incoming refs |
|---|---:|---:|---:|
| `platform_get_irq` (Ghidra auto-name) | `0xffffff8008888d7c` | 57 | 50 |
| `of_irq_get` (Ghidra auto-name) | `0xffffff8008e793d4` | 46 | 9 |

Batch JSON: `mtu3-platform-get-irq-chain-ghidra-evidence-20261213.json`, SHA-256
`2e8fdbf8615637e4fe4028c6ebd093821b5dc50c4bb8f0a1c35c248395428540`. Per-
function `.s`, `.c`, and `-xrefs.tsv` exports are adjacent and address-indexed.
The older raw listings remain
`platform-get-irq-stock-disassembly-20261202.s` and
`of-irq-get-stock-disassembly-20261202.s`.

The factory call site is `ssusb_gadget_init()` at
`0xffffff8008ca6820`, passing index 0. `platform_get_irq()` first checks
`pdev->dev.of_node` at offset `+0x308` and calls `of_irq_get(node, 0)`. It
returns a positive IRQ immediately and propagates `-EPROBE_DEFER` immediately;
other nonpositive results continue to the platform IRQ-resource fallback.
This matches active `drivers/base/platform.c:89–131`.

For `of_irq_get()`, the factory body calls `of_irq_parse_one()` at
`0xffffff8008e783f0`, then performs the inlined host search by invoking
`irq_find_matching_fwspec()` first with `DOMAIN_BUS_WIRED` (`1`), then
`DOMAIN_BUS_ANY` (`0`). If neither finds a domain it returns `-EPROBE_DEFER`;
otherwise it calls `irq_create_of_mapping()` at `0xffffff80082b6a0c` and
returns the mapping result. This matches active `drivers/of/irq.c:388–407` and
the retained `platform-of-irq-resolution-review-20261202.md`.

## Factory FDT-selected input

The authenticated MTU3 node has one IRQ named `ssusb_mac`, tuple
`<0 0x80 4>`. It inherits root interrupt-parent phandle 1, which resolves to
the GICv3 interrupt controller with three interrupt cells. The already
reviewed factory GIC translation maps SPI number `0x80` to hardware INTID 160
and flags 4 to level-high. The selected factory GICv3 domain/ops and MTU3's
GIC mapping route are separately documented in
`mtu3-of-irq-domain-selection-image-source-review-20261212.md` and
`mtu3-gic-domain-map-image-source-review-20261212.md`.

For this static input, the Image uses the OF path before the resource fallback.
The factory control flow includes a defer branch if the matching domain is not
available at lookup time. The FDT tuple and selected domain logic do not prove
a runtime Linux virq, successful descriptor allocation, IRQ request, or
interrupt delivery. No #103 runtime attribution is used.

## Active source comparison and limits

| Source | Lines | SHA-256 |
|---|---:|---|
| `drivers/base/platform.c` | 89–131 | `a93d022205066fb569b9cb2fad095179238a0722f7f3ba1aa902edcac165cc9a` |
| `drivers/of/irq.c` | 287–407 | `c999bbf4870a39cf990960662c85acc04b57b92d4c5a650ac876cceaf0a5aebb` |

The checked branches agree with the active 4.19.191 source; no discrepancy or
patch was found. Ghidra's ReferenceManager counts are recorded entry refs, not
a guarantee that computed/indirect references are all represented. This
review covers the factory Image path and authenticated merged FDT, not an
unknown final-LK tree or runtime mapping outcome. Static only; no config
generation, build, test, device operation, boot, or flash.
