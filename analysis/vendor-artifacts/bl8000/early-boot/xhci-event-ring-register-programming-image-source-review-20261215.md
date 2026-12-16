# Factory xHCI event-ring register programming — Image/source review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- KALLSYMS function: `xhci_event_ring_setup`, VA `0xffffff8008cbaee0`
- Active `drivers/usb/host/xhci-mem.c` SHA-256: `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`
- Active `drivers/usb/host/xhci.h` SHA-256: `296851de6cfcc4bc81fc7e54ddf014840553786df226647732eb51701db10bbf`
- Active `include/linux/io-64-nonatomic-lo-hi.h` SHA-256: `32e362bd305ffe15d253ed2eaaa40c59add494df801c8d83311c8c9e3fd5b9b8`
- Active `arch/arm64/include/asm/io.h` SHA-256: `d5013b5eb8a3a607229b6920c1f3aaa1ec07b33a8856b2a817a358cab06a3ede`
- Reused factory raw listing SHA-256: `4ecaee3f4ad6249481e653e148611c18262ff2e37bfe2f0076dde77254bea2a0`
- Reused factory Ghidra pseudocode SHA-256: `44caf1bdc7b669a62b4e1957dbbaa47fc5745b9005620044d130dd7927069e5e`

No new Ghidra export was needed: the saved function body already contained
the success and failure branches, and the previous focused report covered
allocation-error ownership.

## Checked success path

The Image calls `xhci_ring_alloc(xhci, 1, 1, TYPE_EVENT, 0, flags)` and then
`xhci_alloc_erst()`. It returns `-ENOMEM` for a missing ring and propagates an
ERST error; those failure branches and outer cleanup were reviewed separately
in `xhci-event-ring-setup-failure-unwind-review-20261215.md`.

On success, the Image preserves ERST-size bits 16–31 and writes segment count
1. For the ERST base it reads low/high dwords, preserves the low four register
bits, combines the DMA base with the aligned address bits, then writes low
before high. For ERDP it obtains the software dequeue TRB DMA address, warns
only when the address is zero outside interrupt context, preserves DESI bits
0–2, clears EHB bit 3, combines the new aligned DMA address and writes low
before high.

These operations match active `xhci-mem.c:1840–1893`: `ERST_SIZE_MASK`,
`ERST_NUM_SEGS`, `ERST_PTR_MASK`, `ERST_EHB`, `xhci_read_64()` and
`xhci_write_64()` express the same masks and preservation rules. The read/write
ordering and barriers also match the active helper chain: `xhci.h` selects
`lo_hi_readq()` / `lo_hi_writeq()`; `io-64-nonatomic-lo-hi.h` performs low
then high dword accesses; arm64 `readl()` / `writel()` provide the observed
`dsb ld` / `dsb st` ordering. ERST-size accesses use relaxed MMIO operations,
matching their barrier-free Image load/store sequence. The event-dequeue
address is computed by active `xhci_trb_virt_to_dma()` at `xhci-ring.c:66–77`;
its success/failure boundary matches the caller's zero-address warning test.

## Limits

This verifies static register construction and source helper expansion, not
the hardware register values, DMA addresses, barriers observed at runtime,
event-ring allocation success, or xHCI startup. It is not compiled-object or
runtime equivalence. No mismatch or source patch was found. No build, test,
config generation, device access, boot, or flash was performed.
