# MTU3 EP0 ops table review — 2026-12-05

## Evidence boundary

Static comparison of the factory `vendor-4.19.Image` object and active
reconstruction. Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
`mtu3_ep0_ops` is at VA `0xffffff8009b146f0`, Image file offset `0x1a946f0`;
its 96-byte table SHA-256 is
`48436776d831f4ba496af6cbcbae531b2af975ddbcf04592e756644e7c79a119`.

Each pointer below is an Image virtual address of a CFI jump-table entry where
present. Slots follow the 64-bit `struct usb_ep_ops` layout.

| Offset | Field | Factory pointer / symbol | Active source |
|---:|---|---|---|
| `+0x00` | `enable` | `0xffffff8009253f80` `mtu3_ep0_enable$769638d34854638af4817cf02e72a6a5.cfi_jt` | `mtu3_ep0_enable` |
| `+0x08` | `disable` | `0xffffff800925afe8` `mtu3_ep0_disable$769638d34854638af4817cf02e72a6a5.cfi_jt` | `mtu3_ep0_disable` |
| `+0x10` | `dispose` | NULL | omitted (NULL) |
| `+0x18` | `alloc_request` | `0xffffff8009263968` `mtu3_alloc_request.cfi_jt` | shared `mtu3_alloc_request` |
| `+0x20` | `free_request` | `0xffffff8009261fc4` `mtu3_free_request.cfi_jt` | shared `mtu3_free_request` |
| `+0x28` | `queue` | `0xffffff8009254fa0` `mtu3_ep0_queue$769638d34854638af4817cf02e72a6a5.cfi_jt` | `mtu3_ep0_queue` |
| `+0x30` | `dequeue` | `0xffffff80092652a8` `mtu3_ep0_dequeue$769638d34854638af4817cf02e72a6a5.cfi_jt` | `mtu3_ep0_dequeue` |
| `+0x38` | `set_halt` | `0xffffff8009253e04` `mtu3_ep0_halt$769638d34854638af4817cf02e72a6a5.cfi_jt` | `mtu3_ep0_halt` |
| `+0x40` | `set_wedge` | NULL | omitted (NULL) |
| `+0x48` | `fifo_status` | NULL | omitted (NULL) |
| `+0x50` | `fifo_flush` | NULL | omitted (NULL) |
| `+0x58` | `gsi_ep_op` | NULL | omitted (NULL) |

## Registration and implications

The factory KALLSYMS inventory identifies the table and all five EP0-specific
CFI entries (`enable`, `disable`, `queue`, `dequeue`, `halt`). The table's
shared allocation/free entries resolve to the same functions used by the
non-control table. The active initializer in `drivers/usb/mtu3/mtu3_gadget_ep0.c`
has exactly these seven populated fields and omits the other five.

In active `init_hw_ep()` the `epnum == 0` branch marks the endpoint as control,
sets a 512-byte maxpacket limit, installs `mtu3_ep0_ops`, and publishes the
endpoint as `mtu->g.ep0`. The factory Image's registration branch was already
captured in `mtu3-ep-ops-registration-stock-disassembly-20261205.s`; its
separate EP0 table reference resolves to this object at offset `0x1a946f0`.
This confirms EP0 dispatch wiring and that EP0 does not expose `.set_wedge`.

This table comparison does not establish full function-body equivalence or
runtime enumeration. EP0 request/ISR/state-machine analyses are recorded in
the neighboring `mtu3-ep0-*-source-review-*.md` reports. No build, test, or
device operation was performed.
