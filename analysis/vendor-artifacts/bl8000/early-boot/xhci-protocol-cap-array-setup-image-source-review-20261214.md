# Factory xHCI protocol-capability counting and port-cap array setup

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Identity and evidence

The checked sequence is inlined into factory `xhci_mem_init` at
`0xffffff8008cbb31c`; KALLSYMS has no separate `xhci_setup_port_arrays`
function body. Saved evidence is the complete caller listing and pseudocode:
`xhci-mem-init-stock-disassembly-20261214.s` and
`xhci-mem-init-ghidra-pseudocode-20261214.c`, indexed under the `xhci_mem_init`
address and Image hash. The checked decompiler regions are around lines
434–449, 626–646, and 673–857. No static function table is consumed here; the
protocol-capability chain is read from controller MMIO at runtime.

## Checked branch and source mapping

For a discovered USB Protocol Capability (ID 2), the Image follows the
capability `NEXT` byte in four-byte units, skips intervening non-protocol
capabilities, and counts each matching protocol entry. This is the two-pass
flow in active `drivers/usb/host/xhci-mem.c:2558–2570`, using
`xhci_find_next_ext_cap()` at `drivers/usb/host/xhci-ext-caps.h:100–126`.
The first matching entry seeds the count; subsequent lookups begin at the
previous offset and return the next ID-2 entry. An all-ones MMIO value or a
zero NEXT field terminates the Image walk, as in the helper's `readl()` and
`val == ~0` / `next == 0` gates.

The Image then allocates two zeroed arrays from the counted entries:

- `ext_caps`: `count * 4` bytes, matching active `kcalloc_node(count,
  sizeof(*xhci->ext_caps), ...)` where entries are `u32`;
- `port_caps`: `count * 16` bytes, matching active
  `kcalloc_node(count, sizeof(*xhci->port_caps), ...)` where
  `struct xhci_port_cap` is 16 bytes on arm64.

Both Image allocations pass caller GFP flags ORed with `0x8000` (`__GFP_ZERO`)
to factory `__kmalloc` at `0xffffff80083ee900`. Active `kcalloc_node()` adds
the same zero flag in `include/linux/slab.h:675–677`. Saved candidate configs
have `CONFIG_NUMA=n`, for which `__kmalloc_node()` lowers to `__kmalloc`, but
the exact factory config provenance is not authenticated; this config detail
is supporting reconciliation only. The Image-side sizes and zeroing flag are
direct observations.

If either array allocation fails, the Image leaves the setup path for the
shared `xhci_mem_init` failure tail. Active source returns `-ENOMEM` from the
helper, and its caller takes that same common tail (`xhci-mem.c:2572–2580,
2776–2794`). On success, the Image revisits protocol entries and invokes the
inlined port decoder. It stops early when combined USB2 and USB3 port counts
equal the hardware maximum, otherwise follows the next protocol capability;
this matches active source `xhci-mem.c:2582–2591`. The previously reviewed
duplicate-port branch is separately documented in
`xhci-port-duplicate-hub-map-image-source-review-20261214.md`.

Active `drivers/usb/host/xhci-mem.c` SHA-256 at review time:
`7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`.

## Limits

This closes the found-protocol-capability count, array-size/zeroing and
second-pass termination sequence at bounded static scope. It does not
establish the controller's actual MMIO capability list or port counts. It
does not close the detailed `xhci_add_in_port()` decode cases, exact factory
config provenance, runtime allocation success, or the wider probe/defer
chain. The separate no-matching-protocol-capability caller error edge is
documented in `xhci-no-protocol-cap-failure-image-source-review-20261214.md`.
No source discrepancy or patch was found. Row 66 remains Partial. No build,
test, config generation, device access, boot, or flash was performed.
