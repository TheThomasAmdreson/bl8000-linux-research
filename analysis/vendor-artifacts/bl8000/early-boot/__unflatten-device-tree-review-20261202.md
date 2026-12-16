# BL8000 `__unflatten_device_tree` review

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS VA: `0xffffff8008e766e4`; Image offset `0xdf66e4`.
- Ghidra 12.1.4 evidence: `ev_60312ade889780a96b814a72e0601fd8743505e087cfdc8172f61f6f2fb8fd46`; pseudocode retained in `__unflatten-device-tree-stock-pseudocode-20261202.c` (decompiler output, not C source).
- Direct parser helper: exact KALLSYMS `unflatten_dt_nodes` at `0xffffff8008e769b4`.
- Direct FDT validation target: `fdt_check_header` `0xffffff8009226264`.

## Recovered behavior

ABI: `(blob, dad, mynodes, dt_alloc, detached)` in `x0..x3`, `w4`. Null `blob` returns NULL. The function emits debug logging for header magic, totalsize and version, then rejects a nonzero `fdt_check_header()` result with the stock invalid-header error and NULL.

It performs a size-only first pass through the FDT node walker with `mem=NULL` and `mynodes=NULL`; a negative size returns NULL. It rounds the resulting byte count up to four, logs it, allocates `aligned_size + 4` bytes with alignment 8 (`__alignof__(struct device_node)`) through the caller-supplied allocator, and returns NULL on allocation failure. It zeroes the tree area, writes `0xdeadbeef` immediately after it, then performs the population pass with the allocated buffer and caller's `mynodes` pointer.

After the second pass it warns if the end marker was overwritten. If `detached` is set and `mynodes` is non-NULL, it sets `OF_DETACHED` on `*mynodes`. It then returns the allocation. The factory wrapper passes `initial_boot_params`, `NULL` parent, `&of_root`, `early_init_dt_alloc_memory_arch`, and `false`, so the detach flag path is not taken for the global live tree.

## Source comparison and limits

The active reconstruction's `drivers/of/fdt.c::__unflatten_device_tree` matches these semantic stages, helper call order, allocation size/alignment, guard marker, error returns, and optional detached flag. No source correction was indicated by this function dossier. The separate stricter `fdt_check_header()` reconstruction now feeds this function and matches the exact direct target reviewed in the preceding FDT header note.

The decompiler output is evidence from the shipped Image, not original source text. Its helper address `0xffffff8008e769b4` is associated with the node-walk pass by direct calls and matching source layout; the symbol name is not asserted without independent symbol-table evidence. The internal node parser and exact #103 tree values remain to be audited. No build, test, device operation, or flash was performed.
