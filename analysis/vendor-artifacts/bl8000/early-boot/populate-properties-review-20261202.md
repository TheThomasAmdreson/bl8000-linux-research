# BL8000 `populate_properties` review

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact KALLSYMS: `populate_properties` VA `0xffffff8008e76da4`, Image offset `0xdf6da4`; next symbol is `of_fdt_raw_read` at `0xffffff8008e77028`.
- Raw listing: `populate-properties-stock-disassembly-20261202.s`.
- Exact KALLSYMS corroboration and adjacent FDT helpers: `unflatten-kallsyms-20261202.txt`.
- The caller `unflatten_dt_nodes` embeds `populate_node`'s setup/wrapper and directly calls this 6-argument helper, matching the active C call graph after stock compiler inlining.

## ABI and property loop

Arguments are `blob=x0`, node offset `w1`, allocation cursor pointer `x2`, `device_node *np=x3`, node path `x4`, and `dryrun=w5`. The function initializes the property-list tail at `np+0x58`, calls exact `fdt_first_property_offset` (`0xffffff80092273c0`), then repeatedly calls exact `fdt_getprop_by_offset` (`0xffffff800922789c`) and exact `fdt_next_property_offset` (`0xffffff800922745c`). `strcmp` and `memcpy` resolve through exact KALLSYMS to `0xffffff800808c72c` and `0xffffff800808c280`.

For each property it obtains value, name and byte length. A missing value or property name emits the corresponding warning and advances to the next property. It tracks whether a property named `name` exists. Every valid property reserves `sizeof(struct property)=0x18` bytes at 8-byte alignment, including in dry-run; dry-run then skips all writes and continues.

On the population pass, `phandle` or `linux,phandle` writes `np->phandle` only when the current value is zero; `ibm,phandle` writes it unconditionally. The Image reads the big-endian 32-bit value. It stores property name at `+0`, length at `+8`, value pointer at `+0x10`, appends the node to the linked list and advances the tail pointer. On completion it writes a NULL list terminator only when not in dry-run.

If no `name` property appeared, it takes the final path component after the last `/`, removes the unit-address suffix beginning at `@` when one exists, allocates a property plus copied name bytes, stores literal property name `"name"`, copies the selected unit-name bytes and adds the trailing NUL. The generated property's length includes that NUL. Dry-run still advances the allocation cursor by the same aligned amount but does not materialize the property. If dynamic debug is enabled, the Image logs the fixed-up property through exact KALLSYMS `__dynamic_pr_debug` at `0xffffff8008673e60`.

## Source parity and limits

The active and BL8000 donor source slices from `static void populate_properties(...)` up to `static bool populate_node(...)` are byte-identical (2,271 bytes, SHA-256 `9a619d857d01380a17f3266ebc33e12a86e88f90551a1688a7a5e21411a4a9a2`). Image instruction flow, offsets, helper targets and field stores agree with this source logic. No correction was indicated.

This closes the property population helper's static source path, not the exact set/content/order of properties in the unavailable final #103 FDT, dynamic-debug runtime state, or allocation outcome. No build, test, device operation, or flash was performed.
