# MTU3 endpoint field layout — factory Image/source comparison (2026-12-13)

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory KALLSYMS: `ssusb_gadget_init` `0xffffff8008ca67dc`, `mtu3_config_ep` `0xffffff8008ca6030`, `mtu3_deconfig_ep` `0xffffff8008ca6518`, `mtu3_gpd_ring_alloc` `0xffffff8008cab200`, `mtu3_gpd_ring_free` `0xffffff8008cab254`.
- Retained raw listing SHA-256s: `ssusb-gadget-init-stock-disassembly-20261202.s` `266db852e89baaa7f6280e379d3ada9abbe6f4866acbe70e6c210ec2131ca758`; `mtu3-config-ep-stock-disassembly-20261202.s` `291b6d5dee07cd1b67aef9e7c93ed02dd5adb3c90590b59af49ab98190104ccb`; `mtu3-deconfig-ep-stock-disassembly-20261202.s` `3913183cfc16a1a4bb3640ee4a0aed492d9d9a38fbadaf23faa86c71b66886ca`; `mtu3-gpd-ring-alloc-stock-disassembly-20261204.s` `53ba0b7b08e369936849a9f50f058a2501bf5f15db7b85b31106944e9e08236f`; `mtu3-gpd-ring-free-stock-disassembly-20261204.s` `3b8787244ad8ee95374c7922dfe547ee73c1d5fe034b924ce407cf8fc8fc5f38`.
- Active source: `drivers/usb/mtu3/mtu3.h` SHA-256 `a9c4796b2c580c3da8de534aebcf713c8b8347c33a78fee958d69c4cc5a6560b`; `include/linux/usb/gadget.h` SHA-256 `726ddb38929be83298ba8f320cc687d8c5d88ba4e978c591c5a82b0bd49d3805`.
- Embedded factory IKCONFIG SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d` records `CONFIG_ARCH_DMA_ADDR_T_64BIT=y`. Extraction from the exact Image now reproduces this file byte-for-byte; see the provenance correction below. Derived preprocessor view SHA-256 `905b7089cece4bfc477032f9f4b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb` remains a separate derived artifact.

## Provenance correction — exact embedded IKCONFIG (2026-12-15)

The earlier statement that the config/Image association was unproven is
superseded. The factory Image at
`analysis/vendor-artifacts/bl8000/vendor-4.19.Image` has SHA-256
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
Running the active reconstruction's `scripts/extract-ikconfig` against that
exact file returned 161,612 bytes with SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`, exactly
matching `factory-image-ikconfig-embedded-20261215.config`. The extracted
config contains `CONFIG_ARCH_DMA_ADDR_T_64BIT=y`.

This binds the config condition to the hashed factory Image for purposes of
the source-derived layout. It does **not** turn the manually calculated
`sizeof(struct mtu3_ep) == 0xd8` into compiler-emitted DWARF or a compiled
layout probe; that size remains an ABI/source calculation corroborated by
the Image's `0xd8` element stride and `0x1b0` paired allocation.

## Observed Image field accesses

In `mtu3_config_ep`, the Image reads endpoint `+0x6c` as a halfword (max packet), `+0x80` as a pointer (FIFO descriptor), `+0x68` as a byte (endpoint number), `+0x70` as a word (slot), writes `+0x7c`, `+0x74`, `+0x78` (FIFO segment size, total FIFO size and address), then reads bytes `+0x69` and `+0x6a` (transfer type and direction). `mtu3_deconfig_ep` accesses `+0x68`, `+0x6a`, `+0x60` (MTU backpointer), `+0x80`, `+0x78`, and `+0x74`. These usages agree with the declaration order in `struct mtu3_ep` at `mtu3.h:308–330`.

The ring helpers provide further anchors: `mtu3_gpd_ring_alloc` passes `mep+0x98` to the allocator and stores two-pointer pairs at `+0xa0` and `+0xb0`; `mtu3_gpd_ring_free` loads the pair at `+0x98`, clears pairs at `+0xa0/+0xb0`, and clears `+0x98`. This agrees with `struct mtu3_gpd_ring` at `mtu3.h:207–213` embedded after `req_list`.

The inlined `ssusb_gadget_init` endpoint setup at `0xffffff8008ca6ac4..0xffffff8008ca6b88` independently uses an element stride of `0xd8`, a paired IN+OUT size of `0x1b0`, and the `num_eps*0xd8` second-array offset. It initializes `mtu` at endpoint `+0x60`, endpoint number at `+0x68`, and FIFO pointers at `+0x80` in each direction for indices 1 through `num_eps-1`.

## Source-derived layout calculation

Factory Image anchors constrain the embedded `struct usb_ep` layout more directly than a hand-only bitfield calculation. In `init_hw_ep`, `ep.name` is set to the in-record string buffer at `mep+0x50`; active declaration order puts `char name[12]` immediately after `struct usb_ep`, so the observed start anchors a `0x50`-byte prefix. The Image initializes endpoint-list links at `+0x18`, uses the operations pointer at `+0x10`, and updates capability bits at `+0x28`. The exact factory `usb_ep_set_maxpacket_limit()` body stores the duplicated 16-bit value at `ep+0x2e`, anchoring the adjacent `maxpacket`/`maxpacket_limit` pair declared in `gadget.h`. With this Image-backed prefix, `name[12]` occupies `mtu3_ep+0x50..0x5b`; 4 bytes of alignment put `mtu` at `+0x60`. The subsequent source members match Image anchors: `epnum +0x68`, `type +0x69`, `is_in +0x6a`, `maxp +0x6c`, `slot +0x70`, `fifo_size +0x74`, `fifo_addr +0x78`, `fifo_seg_size +0x7c`, and `fifo +0x80`. `req_list` is `+0x88..+0x97`. With 64-bit `dma_addr_t` and four 64-bit pointers, `gpd_ring` is `+0x98..+0xbf`; its descriptor pointers are `+0xc0/+0xc8`, `flags +0xd0`, `wedged +0xd4`, `busy +0xd5`, and final 8-byte structure alignment yields the source-derived `sizeof(struct mtu3_ep)=0xd8`.

Thus the active declaration's source-derived field offsets and size agree with the direct factory Image anchors. For the embedded `usb_ep`, the image-backed name and paired maxpacket anchors are recorded separately in `usb-ep-set-maxpacket-limit-image-source-review-20261213.md`; no claim is made that every `usb_ep` subfield has been directly anchored. The array arithmetic in `mtu3_mem_alloc()` (`mtu3_core.c:516–562`) is consistent with the Image's `0x1b0`/`0xd8` constants. No source discrepancy or patch is indicated.

## Limits

This is a manual C-layout derivation under the AArch64 LP64 ABI and the exact Image's embedded `CONFIG_ARCH_DMA_ADDR_T_64BIT=y`, corroborated by the Image's observed offsets/stride. It is not a compiler-emitted `pahole`/DWARF record or a compiled layout probe. No build, config generation, test, device operation, boot or flash was performed. The entire endpoint lifecycle and other MTU3 source/compiler parity remain open.
