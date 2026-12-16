# MTU3 endpoint-array layout — static checkpoint (2026-12-13)

## Scope and evidence

This is a bounded static follow-up to `mtu3-endpoint-memory-init-source-review-20261202.md` and `ssusb-gadget-init-source-review-20261202.md`. Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Factory function: `ssusb_gadget_init`, KALLSYMS VA `0xffffff8008ca67dc`; saved listing: `ssusb-gadget-init-stock-disassembly-20261202.s`. No new Ghidra export was required for this checkpoint.

## Image facts confirmed

At `0xffffff8008ca6ac4..0xffffff8008ca6b88`, the Image derives `num_eps = min(TX_EP_NUM, RX_EP_NUM) + 1`, requests `num_eps * 0x1b0` bytes from the zeroing allocator, sets the two endpoint-array pointers to the allocation base and base plus `num_eps * 0xd8`, and accesses entries with stride `0xd8`. Thus the Image treats one IN plus one OUT record as `0x1b0` bytes and each individual endpoint record as `0xd8` bytes. Representative instructions are `0xffffff8008ca6ad0` (`0x1b0`), `0xffffff8008ca6af4` (`0xd8`), `0xffffff8008ca6b00` (second-array pointer), and `0xffffff8008ca6b80` (entry stride).

The active `mtu3_mem_alloc()` at `drivers/usb/mtu3/mtu3_core.c:516–562` expresses the same allocation algorithm as `kcalloc(mtu->num_eps * 2, sizeof(*ep_array), ...)`, with `out_eps = &ep_array[mtu->num_eps]`, and assigns TX/RX FIFO pointers to matching endpoint indices. The active `struct mtu3_ep` is at `drivers/usb/mtu3/mtu3.h:308–330`; the embedded `struct usb_ep` is at `include/linux/usb/gadget.h:257–278`.

## What this checkpoint established (superseded by the field map below)

The Image's array arithmetic and active source's element-count arithmetic agree. The initial check left exact field offsets and the declaration's size open. A subsequent saved-artifact review mapped the endpoint fields and manually derived `sizeof(struct mtu3_ep)==0xd8` under the captured AArch64 LP64/64-bit DMA configuration, corroborated by the Image. See `mtu3-endpoint-field-layout-image-source-review-20261213.md`. This is not compiler-emitted layout evidence, and captured config/Image cryptographic association remains unproven.

## Historical next step (completed by the follow-up report)

Map Image endpoint field accesses starting with `+0x60/+0x68`, then continue with another open boot-critical source edge; the bounded field-map result is recorded in the follow-up report.

Static audit only. No configuration generation, build, test, device operation, boot, or flash was performed.
