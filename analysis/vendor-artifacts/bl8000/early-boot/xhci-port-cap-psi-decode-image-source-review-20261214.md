# Factory xHCI protocol-port and PSI decode — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Code identity and field notes

The checked `xhci_add_in_port()` code is inlined into factory
`xhci_mem_init` at `0xffffff8008cbb31c`; saved body evidence is
`xhci-mem-init-stock-disassembly-20261214.s` and
`xhci-mem-init-ghidra-pseudocode-20261214.c`. The relevant decompiler block is
around lines 686–797. The Image KALLSYMS inventory retains
`xhci_add_in_port.descriptor` at `0xffffff8009f9e108`, but no separate text
body for that helper; the active source implementation is
`drivers/usb/host/xhci-mem.c:2355–2490`.

Field mapping recovered from the Image block and checked against the source:

| Factory value / address calculation | Source meaning |
|---|---|
| `puVar5` | current Supported Protocol Capability MMIO entry |
| `uVar7 = first_dword >> 24` | major revision |
| `uVar24 = first_dword >> 16` (with USB3 normalization) | minor revision |
| `uVar8 = puVar5[2]` | third capability dword |
| `uVar31 = uVar8 & 0xff` | port offset |
| `uVar11 = (uVar8 >> 8) & 0xff` | port count |
| `uVar8 >> 28` | PSI entry count |
| `xhci + 0x298`, stride `0x10` | `port_caps` array, 16-byte entries |
| `xhci + 0x299` | `num_port_caps` |
| entry `+0` / `+8..+0xb` | PSI pointer / count, unique-ID count, major/minor revision bytes |

The recovered layout agrees with active `struct xhci_port_cap` and existing
paired-allocation/layout evidence. It is not a claim that every compiled
`xhci_hcd` offset has been proven from this helper alone.

## Checked branches

The factory reads the capability's first dword. Major revision 3 selects the
USB3 hub; minor revisions 1–15 are shifted into the BCD minor nibble, matching
`xhci-mem.c:2365–2388`. Revisions 0–2 select the USB2 hub; other revisions
log and skip that entry, as active source does.

The Image reads port offset/count from the third dword. It rejects offset 0
and rejects an inclusive end (`offset + count - 1`) beyond the controller's
maximum-port count. This matches the guard at `xhci-mem.c:2394–2405`. For a
valid entry it reserves a `port_caps` slot, increments the count and applies
the `max_caps` bound, then stores revision bytes; this matches
`xhci-mem.c:2407–2413`.

For nonzero PSI count, the Image allocates `count * 4` bytes with flags
`0x6080c0` (the active `GFP_KERNEL | __GFP_ZERO`) through factory
`__kmalloc` at `0xffffff80083ee900`. It stores the first PSI entry, then copies
each remaining entry from the capability MMIO list. The unique-ID count
starts at one and increments when adjacent entries' PSIV low nibbles differ.
If allocation fails, the Image resets `psi_count` to zero, increments the
unique-ID count once and continues without returning an error. This matches
active `xhci-mem.c:2411–2441` for the successful and failed-allocation paths.
The available candidate configs set `CONFIG_NUMA=n`, but exact factory config
provenance is not authenticated; only the Image's direct call target, size and
flags are asserted as factory facts.

The factory also caches USB2 capability dwords only while the cache count is
below the cap limit, sets software LPM for HCI `0x96` when L1C is present, and
sets software LPM for HCI `>= 0x100`, adding hardware LPM when HLC is set.
These gates and bit effects match active `xhci-mem.c:2442–2463`.

Active `drivers/usb/host/xhci-mem.c` SHA-256 at review time:
`7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`.

## Result and limits

No discrepancy or source patch was found in the checked protocol-entry decode,
PSI allocation/fallback, cache or LPM branches. The cross-hub duplicate-port
case is separately recorded in
`xhci-port-duplicate-hub-map-image-source-review-20261214.md`.

This does not establish actual controller MMIO values, port revisions, PSI
contents, allocation success or xHCI probe result. Other setup/cleanup code
and the wider MTU3 supplier/defer chain remain open; checklist row 66 remains
Partial. No build, test, config generation, device access, boot, or flash was
performed.
