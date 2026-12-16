# OF bus selection and logical-PIO helper review

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Evidence identity

Exact Image bodies were read from the persistent Ghidra 12.2 project in
read-only/noanalysis mode. Relevant Image symbols:

- `find_io_range_by_fwnode`: `0xffffff8008661c24`
- `logic_pio_trans_hwaddr`: `0xffffff8008661d08`
- ISA bus match: `0xffffff8008e77fb0`
- ISA count cells: `0xffffff8008e77fd8`
- ISA flags: `0xffffff8008e781a0`
- default count cells: `0xffffff8008e781b8`
- default flags: `0xffffff8008e78390`
- RCU callees: `__rcu_read_lock` `0xffffff80082c0a54`,
  `__rcu_read_unlock` `0xffffff80082c0a68`.

Saved exact exports/instruction ranges are adjacent:
`find-io-range-image-export-20261211.txt`,
`logic-pio-trans-image-export-20261211.txt`,
`of-bus-isa-match-image-export-20261211.txt`,
`of-bus-default-count-image-export-20261211.txt`, and the three
`of-bus-*-image-instructions-20261211.txt` files.

## Bus callbacks

The ISA match body compares the node name with `"isa"` and returns true for
equality, matching `of_bus_isa_match()`. The ISA count callback writes address
cells 2 and size cells 1 to non-NULL outputs. The default count callback calls
`of_n_addr_cells()` and `of_n_size_cells()` independently when their output
pointers are non-NULL. The ISA flags body tests bit 0 of the first BE32 cell:
set gives `IORESOURCE_IO` (`0x100`), clear gives `IORESOURCE_MEM` (`0x200`).
The default flags body returns `IORESOURCE_MEM` (`0x200`). These match the
active `of_bus_isa_*` and `of_bus_default_*` implementations. With captured
`CONFIG_PCI=n`, ISA/default are the applicable bus descriptors; PCI-specific
translator functions are not in the active table.

## Logical PIO lookup and translation

`find_io_range_by_fwnode()` takes the RCU read lock, walks the global range
list, compares each entry's `fwnode` field at offset `+0x10` with its input,
keeps the first equal entry, unlocks, and returns the entry or NULL. The
resolved lock calls are the Image's `__rcu_read_lock`/`__rcu_read_unlock`,
matching active `list_for_each_entry_rcu()` in `lib/logic_pio.c`.

`logic_pio_trans_hwaddr(fwnode, addr, size)` calls that lookup. It returns
`~0UL` if there is no entry or its `flags` at `+0x30` equal
`LOGIC_PIO_CPU_MMIO` (1); it also returns `~0UL` when the entry's `size` at
`+0x28` is smaller than the requested size. Otherwise it returns
`addr - hw_start(+0x18) + io_start(+0x20)`. Field offsets and branch behavior
match active `struct logic_pio_hwaddr` and `logic_pio_trans_hwaddr()` in
`include/linux/logic_pio.h` / `lib/logic_pio.c`.

## Closure limit

The OF ISA/default bus match/count/flag helpers and logical-PIO lookup/address
translation are source-closed at bounded control-flow and field-offset
scope. This does not prove that the exact #103 FDT registers such a range or
that the runtime path takes it. OF property/range parsing, final FDT/resource
validity, downstream MMIO mapping and #103 attribution remain open. No source
or config change, build, test, generated config, phone action or flash was
performed for these helper comparisons.
