# Factory `fdt_init_reserved_mem()` — Image/source review

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact factory KALLSYMS symbol `fdt_init_reserved_mem` at VA
  `0xffffff8009c83cac`, Image offset `0x01c03cac` using the corrected Ghidra
  RAM mapping. ABI: `void fdt_init_reserved_mem(void)`. The body spans
  `0xffffff8009c83cac..0xffffff8009c83e07`.
- The saved bounded disassembly is extracted as
  `fdt-init-reserved-mem-image-instructions-20261214.s`, SHA-256
  `303d8ccb988ebae790e3184ab32f3686916ead46129dc5c0c2f1419b4d4dfa32`.
  It contains 87 instructions taken from the retained exact-Image listing
  `reserved-memory-init-stock-disassembly-20261202.s` (SHA-256
  `73be3e4df111b3f88ff49c65163a2270f393d96c89ebe106b55632ed17d5aff6`).
- KALLSYMS source map:
  `reserved-memory-kallsyms-20261202.txt`, SHA-256
  `cf992dc55bce6665f5cfcebdafb4cf084a64f05963dc223151517b9eb8e2fc11`.
- Active `drivers/of/of_reserved_mem.c` SHA-256:
  `5806645187142b3f716395dc46b55d8a0892e03ae4ffdfd028b275ee662c7a68`.
- Active `include/linux/of_reserved_mem.h` defines seven pointer/physical
  fields in `struct reserved_mem` (`10–18`), totaling the Image's 56-byte
  record stride by source arithmetic. This is not compiler-measured ABI
  evidence.

Raw instructions were already retained; no new Ghidra export was needed.
Pseudocode, incoming xrefs, and a separate data-table dump are not required
for this bounded straight-line/caller-loop comparison. The caller and
reserved-memory table layout are covered in the existing memory-handoff
review.

## Image branches and active source

At entry, the Image calls `__rmem_check_for_overlap()` before reading the
saved-record count. That helper's sort-and-diagnostic implementation is
covered separately in `arm64-memory-handoff-review-20261201.md`. The caller
then iterates records in the global 56-byte array until the saved count.

For each record, the Image loads its FDT node offset, looks up `phandle`, and
falls back to `linux,phandle` only when the first property lookup returns
NULL. When a property is present, it converts `len / 4` big-endian cells with
`of_read_number()` and stores the result into the record's phandle field. A
missing handle does not stop this function's loop or directly skip the init
callback.

The Image tests the saved record's size. A nonzero size goes directly to
`__reserved_mem_init_node(record)` with `x0=record`. A zero size first calls
`__reserved_mem_alloc_size(node, name, &base, &size)` with `x0=node`,
`x1=record->name`, `x2=&record->base`, and `x3=&record->size`; a nonzero return
skips node initialization for that record, while zero proceeds to the same
`__reserved_mem_init_node()` call. The init callback's return is not tested
here; the loop advances and processes the next saved record. After iteration,
the Image checks the stack canary and returns, with the canary failure path
calling the factory stack-check handler.

These gates and ordering match active `drivers/of/of_reserved_mem.c:257–283`:
`__rmem_check_for_overlap()`, phandle lookup/fallback and cell conversion,
zero-size allocation, success-only callback dispatch, ignored callback
return, and forward iteration. Direct factory helper identities for the
dynamic allocator and node initializer are `__reserved_mem_alloc_size` at
`0xffffff8009c83f08` and `__reserved_mem_init_node` at
`0xffffff8009c84208`; their scoped behavior is recorded in the existing
reserved-memory reports.

## Result and limits

No source discrepancy was found in the reviewed coordinator branches, so no
patch was made. This closes only the `fdt_init_reserved_mem()` caller logic.
It does not prove a particular FDT's reserved-node count, physical dynamic
allocation addresses, compatible callback success, final #103 FDT identity,
or complete reserved-memory vendor-module parity. No build, test, config
generation, device access, boot, or flash was performed.
