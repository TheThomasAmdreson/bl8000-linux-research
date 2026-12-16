# IRQ domain flexible-array ABI review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Function: `__irq_domain_add`, VA `0xffffff80082b5010`, Image offset
`0x00235010`, next KALLSYMS function `irq_domain_add_simple` at
`0xffffff80082b544c`. Listing: `irq-domain-add-stock-disassembly-20261202.s`.

## Direct Image evidence

The function receives the linear-revmap count in `w1` and computes
`x0 = (u64)count * 4 + 0xb0` before the allocation call. Therefore the
`linear_revmap[]` flexible array begins at offset `0xb0`, with four bytes per
entry. This is direct evidence from the exact factory Image, not an inference
from the donor tree.

The same body stores `ops`/`host_data` together at `domain+0x18`, stores the
name pointer at `+0x10`, and initializes the radix tree and mutex at `+0x80`
and `+0x90`. It writes `hwirq_max` at `+0x70`, then the direct-map limit and
linear-map count at `+0x78`/`+0x7c`. These instructions agree with the
reserve-adjusted member order:

| Member | Image offset |
|---|---:|
| `name` | `0x10` |
| `ops` | `0x18` |
| `host_data` | `0x20` |
| `flags` / `mapcount` | `0x28` / `0x2c` |
| `fwnode` / `bus_token` / `gc` / `parent` | `0x30` / `0x38` / `0x40` / `0x48` |
| four KABI reserves | `0x50`–`0x6f` |
| `hwirq_max` / `revmap_direct_max_irq` / `revmap_size` | `0x70` / `0x78` / `0x7c` |
| `revmap_tree` / `revmap_tree_mutex` / `linear_revmap[]` | `0x80` / `0x90` / `0xb0` |

For the active configuration (`CONFIG_IRQ_DOMAIN_HIERARCHY=y`, generic IRQ
debugfs disabled), the upstream `struct irq_domain` layout before this
correction places the flexible array at `0x90`. The four Android KABI reserve
slots add `0x20` bytes before the reverse-map fields, producing the Image's
`0xb0` base. Restored those four `u64` reserves in active
`include/linux/irqdomain.h` and included `android_kabi.h`. Existing member
offsets before the reserve point stay unchanged; `hwirq_max` and subsequent
reverse-map data now follow the vendor ABI.

Also restored the donor's trailing `DOMAIN_BUS_WAKEUP` enum value. This does
not affect preceding enum values or structure layout; exact callsite/use
coverage for this token is still open.

This is an allocation-layout slice only. Full `__irq_domain_add` source
instruction parity, per-domain configuration branches, domain registration
callers, and the exact #103 interrupt-controller tree/domain are not closed.
No build, test, boot, flash, or device operation was performed.
