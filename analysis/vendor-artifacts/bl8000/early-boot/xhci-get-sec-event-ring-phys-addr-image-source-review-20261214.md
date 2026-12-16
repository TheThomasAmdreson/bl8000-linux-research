# Factory xHCI secondary event-ring physical-address callback

Date: 2026-12-14  
Scope: static review of one factory Image function and comparison with active
reconstruction sources. No build or runtime claim.

## Artifact identity and saved export

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Ghidra 12.2 DEV read-only export from the saved project, without reanalysis:

| Factory symbol | Address | Body |
|---|---:|---|
| `xhci_get_sec_event_ring_phys_addr$31ad97f862c16bf5e3df9ee13bccaf0e` | `0xffffff8008cb4c28` | `0xffffff8008cb4c28..0xffffff8008cb4db7` |

The export was split from the already-saved application log into
`xhci-get-sec-event-ring-phys-addr-stock-disassembly-20261214.s`,
`xhci-get-sec-event-ring-phys-addr-ghidra-pseudocode-20261214.c`, and incoming
and outgoing xref files beside this report. Incoming references include the
callback CFI entry at `0xffffff8009254294` and data reference at
`0xffffff80092ce290`; this does not establish a runtime call.

## Branches recovered from the factory body

1. `usb_hcd_is_primary_hcd(hcd)` (`0xffffff8008c8a710`) selects the primary
   HCD. For a non-primary/shared HCD the callback follows the `primary_hcd`
   pointer in `struct usb_hcd` at `+0x238`. The later xHCI field loads are
   relative to that selected HCD/private-data view; they must not be read as
   xHCI-private offsets without accounting for `hcd_to_xhci()`.
2. Compare `intr_num` with the byte at selected HCD base `+0x2e9`, which is
   the `xhci_hcd.max_interrupters` field reached through private data. The error
   branch is taken only when `intr_num` is greater than this value; equality
   is accepted. That branch calls `_dev_err` at `0xffffff8008882708` and
   returns zero.
3. If the halted bit (selected HCD base `+0xc90`, bit 1) is set, the
   secondary-ring pointer array (selected HCD base `+0x418`) is NULL, the
   indexed ring is NULL, or its first segment is NULL, return zero. These
   are HCD-relative Image offsets; source access is through the xHCI-private
   state selected by `hcd_to_xhci()`.
4. On the valid path, use the device at `hcd + 8`, the first segment TRB
   pointer and DMA address, and length `0x1000` to obtain an SG table. The
   Image dispatches through the device DMA `get_sgtable` operation when
   present, with the generic helper at `0xffffff80082c438c` as fallback; the
   operation result is not checked in this body, matching the comparison
   source.
5. Store the segment DMA address through the third argument. Convert the
   SG table's first page to a physical address, free the SG table via
   `0xffffff80086521fc`, and return that physical address. The body also
   retains the compiler stack-canary check.

The 0x1000 length and first-segment fields agree with the candidate source's
`TRB_SEGMENT_SIZE`, `first_seg->trbs`, and `first_seg->dma`. The branch order,
strict-greater-than bound, halted check, null checks, output DMA write, SG
table release, and zero returns are represented in the Xiaomi Ruby source at
`sources/xiaomi-kernel-ruby/drivers/usb/host/xhci.c:5239-5271`. That source is
used only as a semantic cross-reference; factory instructions above are the
BL8000 authority. The architecture `page_to_phys()` macro in the active
4.19 tree (`arch/arm64/include/asm/memory.h:259`) accounts for the Image's
expanded page-to-physical calculation. The active DMA API defines
`dma_get_sgtable()` in `include/linux/dma-mapping.h:504-516`.

## Reconstruction state and limits

The active reconstruction `drivers/usb/host/xhci.c` contains no
`xhci_get_sec_event_ring_phys_addr` implementation, and active `xhci.h` has no
`sec_event_ring` member. The function therefore remains a confirmed source
gap. No isolated function patch was made: its backing fields and allocation,
initialization, cleanup and callback registration must be reconstructed as a
coherent xHCI feature from factory evidence. Existing generic USB-core
dispatch declarations and wrappers are restored in commit `fcd2473`, but the
active xHCI driver still does not install its three callbacks.

Active `drivers/usb/host/xhci.c` SHA-256 at this review:
`4312e211dafc4c4566f029576243261e7e69d4467b35d2b7c499a17874c3dbb8`.

The export establishes function-local behavior and a CFI-table reference; it
does not identify the callback's complete runtime caller set, prove that a
secondary interrupter was enabled on a particular boot, or establish exact
source structure offsets. The next useful evidence is the factory setup and
cleanup caller/index flow paired with allocation ownership and unwind.

## Cross-check against the factory setup/cleanup bounds

The saved `xhci_sec_event_ring_setup` body at
`0xffffff8008cbb100` rejects unless `intr_num < max_interrupters`; cleanup at
`0xffffff8008cba594` applies the same strict bound. `xhci_event_ring_init` at
`0xffffff8008cbb214` allocates its three secondary arrays at exactly
`max_interrupters` entries, and `xhci_event_ring_cleanup` iterates indices
1 through `max_interrupters - 1`. In contrast, this phys-address callback
rejects only when `intr_num > max_interrupters`, so equality passes and then
indexes those arrays out of bounds. This is a confirmed function-to-function
boundary inconsistency in the factory Image. The sibling source contains the
same comparison. For faithful stock reconstruction, preserve and document
this factory behavior rather than silently “fixing” it; whether an external
caller can supply the boundary value is unknown.

The setup callback's recorded incoming refs are its CFI entry and a data
pointer-table reference; `xhci_event_ring_init` itself only creates the
primary ring and allocates secondary arrays. No direct in-Image setup caller
was established. Generic exported `usb_sec_event_ring_setup` likewise has
only its export/CFI references in the saved focused Ghidra export. An external
module or runtime call remains unproven.

## Correction — active source restoration verified (2026-12-14)

The reconstruction-gap statements above describe the source snapshot at the time of this review and are superseded by the later factory-backed restoration in `xhci-secondary-event-ring-image-source-recovery-20261214.md`. The active tree now contains `xhci_get_sec_event_ring_phys_addr()` and the `xhci_hc_driver` callback assignment, plus secondary-ring storage, setup, handler, init and cleanup. Current active source hashes match the restoration report exactly: `xhci.c` `f6550aa168f4c17d780be6e64ed3b8cde41cc6d046272c755855627eb4687d49`; `xhci-mem.c` `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`; `xhci.h` `296851de6cfcc4bc81fc7e54ddf014840553786df226647732eb51701db10bbf`. Factory Image SHA-256 remains `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

The checked slice now has source implementations for the factory getter at `0xffffff8008cb4c28`, setup `0xffffff8008cbb100`, cleanup `0xffffff8008cba594`, handler `0xffffff8008cba3dc`, event-ring init `0xffffff8008cbb214`, event-ring cleanup `0xffffff8008cba874`, and common setup `0xffffff8008cbaee0`. Factory's getter strict `intr_num > max_interrupters` comparison is intentionally preserved despite setup/cleanup using `>=`; that Image boundary inconsistency is documented, not corrected. Callback-table slots `+0x168/+0x170/+0x178` are supported by factory bytes/CFI evidence.

This closes the previously reported *source absence* for this bounded secondary-ring implementation; it does not establish an in-image normal indirect caller, runtime index, or secondary-ring use on a given boot. Checklist row 66 remains Partial for broader MTU3/xHCI startup and provider branches. No source changes were made while writing this correction. Static only.
