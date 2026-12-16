# Factory xHCI root-hub port-array helper — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory Image load base: `0xffffff8008080000`  
Ghidra project: `bl8000-vendor-4.19-corrected`, opened read-only with analysis
disabled. Factory symbol identity is `xhci_create_rhub_port_array` from the
retained KALLSYMS target listing.

## Address and saved evidence

| Item | Value |
|---|---|
| Function VA | `0xffffff8008cbcbe8` |
| Image file offset | `0x00c3cbe8` |
| Body end | `0xffffff8008cbcc97` |
| Ghidra body | 44 instructions |
| Raw instructions | `xhci-create-rhub-port-array-image-instructions-20261214.s` |
| Decompiler output | `xhci-create-rhub-port-array-image-pseudocode-20261214.c` |
| Recorded xrefs | `xhci-create-rhub-port-array-image-xrefs-20261214.tsv` |

The saved export and read-only Ghidra log are
`xhci-create-rhub-port-array-ghidra-export-20261214.txt` and
`xhci-create-rhub-port-array-ghidra-log-20261214.txt`. The export contains the
raw body, pseudocode and saved-project ReferenceManager references. There is
no function-local data table required for this helper.

## Factory behavior and source comparison

The checked path is the helper called twice from factory `xhci_mem_init` at
`0xffffff8008cbc88c` and `0xffffff8008cbc89c`, corresponding to active
`drivers/usb/host/xhci-mem.c:2621–2622` (USB2 and USB3 root hubs). KALLSYMS
maps the helper VA to the exact source symbol.

The Image branch and active `xhci_create_rhub_port_array()` at
`drivers/usb/host/xhci-mem.c:2492–2519` agree on these operations:

1. Return immediately when `rhub->num_ports == 0`.
2. Allocate `num_ports * 8` bytes and OR `0x8000` (`__GFP_ZERO`) into the
   caller's GFP flags, storing the result as `rhub->ports`.
3. Read the maximum-port count from `xhci->hcs_params1` and scan hardware-port
   entries with 0x20-byte stride.
4. Select entries whose `rhub` pointer equals the target hub and skip entries
   whose `hcd_portnum` is `0xff` (`DUPLICATE_ENTRY`).
5. Store the next sequential HCD port number in the hardware-port entry,
   place that entry's pointer in `rhub->ports[port_index]`, and stop when the
   hub's declared port count has been filled.

The factory body calls `__kmalloc` at `0xffffff80083ee900` after zero-extending
the 32-bit port count and shifting it left by three; the flags are ORed with
`0x8000`. In the active source, `kcalloc_node()` at line 2501 expands through
`kmalloc_array_node()` and adds `__GFP_ZERO` (`include/linux/slab.h:663–677`).
With `CONFIG_NUMA=n`, `__kmalloc_node()` is an inline wrapper around
`__kmalloc()` (`include/linux/slab.h:380–393`); the Image's direct `__kmalloc`
call is consistent with that lowering. Because the count originates as a
32-bit value on arm64, multiplying it by an 8-byte pointer cannot overflow
`size_t`; the source overflow guard in `kmalloc_array_node()` can therefore be
eliminated for this call.

Two retained candidate config artifacts set `# CONFIG_NUMA is not set`, but
neither is authenticated as the exact configuration used to build this
factory Image. Therefore the Image call target is an observed fact and the
non-NUMA expansion is a source-level reconciliation, not proof of factory
config provenance. The source/API mapping is nevertheless consistent with
the observed allocation size, flags and pointer-array layout.

The helper has no allocation-result check before storing matched port pointers
through `rhub->ports`. The active source has the same behavior. If allocation
returns NULL while at least one matching non-duplicate port is scanned, the
subsequent store would dereference NULL; this is a static conditional hazard,
not evidence that allocation failed or that the branch occurred at runtime.

Active file identities at review time:

- `drivers/usb/host/xhci-mem.c` SHA-256:
  `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`
- `include/linux/slab.h` SHA-256:
  `f9fc6670da336e4858efe993e7ffc11ecf44b8aeeeb69b05190c6fedb4876b34`
- `include/linux/gfp.h` supplies `___GFP_ZERO = 0x8000`.

## Xrefs, result, and limits

The saved Ghidra project reports two direct incoming calls from
`xhci_mem_init` and one incoming DATA reference at
`0xffffff80092ce488`. That data reference is not classified here. The xref
inventory is limited to references recorded by the saved Ghidra
ReferenceManager; it does not rule out computed references. Outgoing control
flow has one allocator call and the listed conditional/back edges; no separate
function-specific table was identified.

**Result:** bounded Image/source behavior matches; no confirmed discrepancy
and no source patch. The comparison does not establish exact factory config,
allocation success, port values, probe outcome, or boot/runtime execution.
This closes only the root-hub port-array helper implementation slice; boot
checklist row 66 remains Partial for broader MTU3/xHCI/provider closure. No
build, test, config generation, device access, boot, or flash was performed.
