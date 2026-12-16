# MTU3 non-control endpoint ops table review — 2026-12-05

## Scope and evidence

Compared active `drivers/usb/mtu3/mtu3_gadget.c` table and `init_hw_ep()`
registration against the factory 4.19 Image. This is a bounded static slice;
it does not close the overall USB or boot audit.

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- `mtu3_ep_ops` VA `0xffffff8009b14820`, Image file offset `0x1a94820`, 12
  pointer slots (96 bytes).
- `init_hw_ep` VA `0xffffff8008caa254`, Image offset `0xc2a254`; source assigns
  `mtu3_ep0_ops` to EP0 and `mtu3_ep_ops` to nonzero endpoints.
- Raw listing `mtu3-ep-ops-registration-stock-disassembly-20261205.s`, SHA-256
  `7131b41f19a63f202bfab52654708d57fa03c910d31a5d8c335bdb65173943b3`
  (230 lines), includes `init_hw_ep` and `mtu3_gadget_setup` spans.

## Exact table map

Each value is a 64-bit pointer to a factory CFI jump-table entry (`.cfi_jt`),
not directly to the function body.

| Offset | Field | Factory pointer / symbol | Active source |
|---:|---|---|---|
| `+0x00` | `enable` | `0xffffff8009253f84` `mtu3_gadget_ep_enable.cfi_jt` | `mtu3_gadget_ep_enable` |
| `+0x08` | `disable` | `0xffffff800925afec` `mtu3_gadget_ep_disable.cfi_jt` | `mtu3_gadget_ep_disable` |
| `+0x10` | `dispose` | NULL | omitted (NULL) |
| `+0x18` | `alloc_request` | `0xffffff8009263968` `mtu3_alloc_request.cfi_jt` | `mtu3_alloc_request` |
| `+0x20` | `free_request` | `0xffffff8009261fc4` `mtu3_free_request.cfi_jt` | `mtu3_free_request` |
| `+0x28` | `queue` | `0xffffff8009254fa4` `mtu3_gadget_queue.cfi_jt` | `mtu3_gadget_queue` |
| `+0x30` | `dequeue` | `0xffffff80092652b0` `mtu3_gadget_dequeue.cfi_jt` | `mtu3_gadget_dequeue` |
| `+0x38` | `set_halt` | `0xffffff8009253e00` `mtu3_gadget_ep_set_halt.cfi_jt` | `mtu3_gadget_ep_set_halt` |
| `+0x40` | `set_wedge` | `0xffffff800925aff8` `mtu3_gadget_ep_set_wedge.cfi_jt` | `mtu3_gadget_ep_set_wedge` |
| `+0x48` | `fifo_status` | NULL | omitted (NULL) |
| `+0x50` | `fifo_flush` | NULL | omitted (NULL) |
| `+0x58` | `gsi_ep_op` | NULL | omitted (NULL) |

The ordered Image values were read at file offset `0x1a94820` as 12
little-endian words. Each non-NULL pointer resolves in factory KALLSYMS to the
named CFI entry. Slot order, non-NULL callback identities, and NULL slots
exactly match the active C initializer.

## Registration path

Factory `init_hw_ep` selects `mtu3_ep0_ops` for `epnum == 0`; its nonzero branch
selects the `mtu3_ep_ops` object at offset `0x1a94820` and stores its address in
`mep->ep.ops`. Active source does the same. `mtu3_gadget_init_eps()` initializes
EP0 and then each IN/OUT endpoint pair, so this is the published dispatch
table for non-control endpoints, not an unused initializer.

This verifies callback wiring and object registration only. It does not prove
full callback-body equivalence, CFI/compiler configuration parity, all
endpoint initialization, or runtime USB behavior. No source edit, build, test,
or device operation was needed or performed.
