# OF node/property helpers used by address translation

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Evidence identity

Read-only exports from the persistent Ghidra 12.2 project:

| Factory helper | Image VA | Saved export |
|---|---:|---|
| `of_get_property` | `0xffffff8008e6f594` | `of-get-property-image-export-20261211.txt` |
| `of_find_property` | `0xffffff8008e6f444` | `of-find-property-image-export-20261211.txt` |
| `of_get_parent` | `0xffffff8008e6fe58` | `of-get-parent-image-export-20261211.txt` |
| `of_n_addr_cells` | `0xffffff8008e6f11c` | `of-n-addr-cells-image-export-20261211.txt` |
| `of_n_size_cells` | `0xffffff8008e6f1a8` | `of-n-size-cells-image-export-20261211.txt` |
| `of_property_read_variable_u32_array` | `0xffffff8008e73970` | `of-property-u32-array-image-export-20261211.txt` |
| `of_property_read_string_helper` | `0xffffff8008e73ca0` | `of-property-string-helper-image-export-20261211.txt` |

## Bounded source comparison

- `of_find_property()` takes `devtree_lock` via `_raw_spin_lock_irqsave`,
  walks the node's property list, compares names, optionally writes the
  property length, unlocks, and returns the property or NULL. `of_get_property`
  performs the same protected search and returns `property->value`, writing
  length when requested. This matches active `drivers/of/base.c` and
  `__of_find_property()`.
- `of_get_parent()` returns NULL for a NULL input; otherwise it reads
  `node->parent` under the same lock. `of_node_get()` is an inline identity
  under captured `CONFIG_OF_DYNAMIC=n`, so the Image's direct pointer return
  matches the active wrapper.
- `of_n_addr_cells()` / `of_n_size_cells()` repeatedly try the current node's
  parent (when present), read `#address-cells` / `#size-cells`, and stop at
  the first successful property. If absent through root, both return 1, the
  active ARM64 `OF_ROOT_NODE_*_CELLS_DEFAULT` value.
- `of_property_read_variable_u32_array()` returns `-EINVAL` for absent
  property, `-ENODATA` for NULL value, `-EOVERFLOW` for a short value or a
  value beyond nonzero max, and otherwise BE32-decodes the requested count
  (`sz_min` when `sz_max==0`, otherwise actual property length / 4). Its
  inlined `of_find_property_value_of_size()` checks and error codes match
  active `drivers/of/property.c`.
- `of_property_read_string_helper()` distinguishes missing property
  (`-EINVAL`), NULL value (`-ENODATA`) and unterminated/truncated string
  (`-EILSEQ`); scans bounded NUL-terminated strings, applies `skip`/`sz`,
  optionally stores pointers, then returns count or `-ENODATA`. This matches
  active `drivers/of/property.c`, including the `reg-names` use from
  `of_address_to_resource()`.
- Inlined `of_read_number()` behavior visible in the address helpers folds
  BE32 cells left-to-right into a 64-bit value, matching active
  `include/linux/of.h`.

The property and parent wrappers resolve their lock calls to Image
`_raw_spin_lock_irqsave` (`0xffffff8009242ba8`) and
`_raw_spin_unlock_irqrestore` (`0xffffff8009242cec`).

## Closure limit

These generic helpers and their bounded field/error semantics are source-closed
for the reviewed paths. This does not close all callers of OF properties,
specific final-FDT contents, range traversal runtime success, or MMIO mapping.
Exact #103 FDT/provider attribution and downstream mappings remain open. No
source/config changes, build, test, generated config, phone action or flash
were performed for these helper comparisons.
