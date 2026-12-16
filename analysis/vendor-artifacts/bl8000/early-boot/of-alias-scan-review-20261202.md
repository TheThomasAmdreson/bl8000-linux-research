# BL8000 `of_alias_scan` review

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact KALLSYMS: `of_alias_scan` VA `0xffffff8008e71ab0`, raw Image offset `0xdf1ab0`, ends before `of_alias_get_id` at `0xffffff8008e71d5c`.
- Bounded raw listing: `of-alias-scan-stock-disassembly-20261202.s`.

## Recovered behavior and ABI

The sole argument is callback `dt_alloc` in `x19`. `of_find_node_by_path` is the exact Image symbol at `0xffffff8008e70320`; it sets global `of_aliases` from `/aliases`, then `of_chosen` from `/chosen`, falling back to `/chosen@0`. If chosen exists, the Image calls `of_property_read_string` (`0xffffff8008e73b4c`) for `stdout-path`, then `linux,stdout-path` only on failure. When a string is found it resolves the node and options with `of_find_node_opts_by_path` (the same `0xffffff8008e70320` entry). The Image contains no PPC legacy `/aliases/stdout` branch; the stock config has no `CONFIG_PPC=y` entry.

If `of_aliases` or its property list is null, the function returns. It walks `of_aliases->properties` (`device_node.properties` offset `+0x58`; `property.next` `+0x18`). It skips exact names `name`, `phandle`, and `linux,phandle` via `strcmp` (`0xffffff800808c72c`). For each remaining property it resolves `property.value` (`+0x10`) as a node path; unresolved paths are ignored. It scans backward over trailing ASCII decimal digits, takes the remaining prefix as stem, and uses exact KALLSYMS `kstrtoint` (`0xffffff800865f464`) with base 10 to parse the suffix; invalid/overflow suffixes are skipped.

The allocator is called indirectly as `dt_alloc(sizeof(*ap)+stem_len+1, 8)`, matching `sizeof(struct alias_prop)=0x28`, `__alignof__(*ap)=8`. A null allocation skips that property. Exact `memset` is `0xffffff800808c580`. The emitted writes establish `alias_prop` fields: list head at `+0`, alias pointer at `+0x10`, resolved node pointer at `+0x18`, parsed id at `+0x20`, stem bytes at `+0x24` with a terminating NUL. The stem copy resolves to `strncpy` at `0xffffff800923585c`. The code then links the record at global `aliases_lookup` (Image global storage around raw `0x27e5360`) using `__list_add_valid` at `0xffffff8008663b9c`, and emits the source `pr_debug` through `__dynamic_pr_debug` at `0xffffff8008673e60` when enabled. `printk` at `0xffffff80082a7870` and `__cfi_slowpath` at `0xffffff8008372bc8` also appear in bounded control-flow paths.

## Source comparison and limits

The active `drivers/of/base.c` candidate has the same source-level sequence: chosen/stdout selection, aliases guard, excluded property names, path resolution, trailing decimal suffix parse, aligned allocation, zeroing, and `of_alias_add` list insertion/debug. The factory compiler inlines `of_alias_add` into this function. `CONFIG_PPC` legacy fallback is not emitted, matching the stock ARM64 config. No source correction is indicated by this bounded function.

This confirms the static alias construction mechanism only. Without the exact final LK-edited FDT from attempt #103, the actual aliases, chosen stdout string/options, allocation success, and resulting alias list are not known. The OF alias scan body is now statically reviewed; later OF population/driver binding and exact #103 USB route remain open. No build, test, device operation, or flash was performed.
