# Factory `of_fwnode_ops` callback address proof

Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Saved callback listing:
`of-fwnode-property-callbacks-stock-disassembly-20261211.s`, SHA-256
`09c0585b4f96353d143f22fd135e9cdeb2a83a5a0669c574d6091cd0f1b2e0a3`

## Object identity and slots

The earlier `is_of_node()` review gave `0x1aadae0` as an Image file offset.
Decoding the factory Image KALLSYMS table confirms symbol `of_fwnode_ops` at
VA `0xffffff8009b2dae0`, which is Image offset `0x1aadae0` with link base
`0xffffff8008080000`. The 16-pointer object begins at that offset. Its source
layout in `include/linux/fwnode.h` makes `property_present` slot `+0x20` and
`property_read_int_array` slot `+0x28`.

Raw little-endian pointer words in the factory Image are:

| Slot | Stored pointer | KALLSYMS identity |
|---|---:|---|
| `of_fwnode_ops + 0x20` (`property_present`) | `0xffffff8009256704` | `of_fwnode_property_present.cfi_jt` |
| `of_fwnode_ops + 0x28` (`property_read_int_array`) | `0xffffff800925c1c0` | `of_fwnode_property_read_int_array.cfi_jt` |

These are CFI jump-table entries, not the callback bodies. Exact factory
instructions at the two entries are unconditional branches:

- `0xffffff8009256704`: instruction `0x17f07791`,
  `b 0xffffff8008e74548`, the KALLSYMS entry for
  `of_fwnode_property_present`.
- `0xffffff800925c1c0`: instruction `0x17f060f5`,
  `b 0xffffff8008e74594`, the KALLSYMS entry for
  `of_fwnode_property_read_int_array`.

Thus the generic property dispatcher’s indirect call through each stored CFI
entry reaches the callback body identified by the factory Image, rather than
merely a source-inferred target.

## Callback bodies and source correspondence

`of_fwnode_property_present` at `0xffffff8008e74548` validates the fwnode,
compares `fwnode->ops` against `of_fwnode_ops` (forming VA
`0xffffff8009b2dae0` from Image pages), converts the fwnode to its containing
`device_node` by subtracting `0x20`, and calls factory `of_find_property` at
`0xffffff8008e6f444`. The result is normalized to bool. This is the active
`of_fwnode_property_present()` → `of_property_read_bool()` route, with the
inline bool helper compiled to the property lookup.

`of_fwnode_property_read_int_array` at `0xffffff8008e74594` validates the
fwnode and ops pointer, obtains the `device_node`, and calls
`of_find_property`. Its size dispatch is over element sizes 1, 2, 4 and 8;
unsupported sizes return `-ENXIO`. For the T-PHY wrapper’s `elem_size=4`,
the Image takes the 32-bit case, validates the requested byte count against
property length, endian-converts each BE32 word, and returns success. The
active source path is `of_fwnode_property_read_int_array()` calling
`of_property_read_u32_array()` (the 4.19 inline wrapper for the variable-u32
reader); LTO has inlined/specialized this case into the callback body. The
separate factory `of_property_read_variable_u32_array` review remains evidence
for that shared reader contract, but is not claimed as a direct call edge from
this specialized callback.

## Scope and limits

This closes the exact table-slot → CFI entry → callback-body address chain for
the two operations used by the T-PHY parser, and the corresponding bounded
source route. It does not prove complete compiler-byte parity, all OF table
slots, exact #103 final-FDT values, or runtime provider success. No source was
changed; no build, test, config generation, device, boot, or flash operation
was performed.
