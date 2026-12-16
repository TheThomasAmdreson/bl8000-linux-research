# BL8000 `fdt_check_header` reconstruction

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS VA: `0xffffff8009226264`; exact Image offset: `0x11a6264` (base `0xffffff8008080000`).
- Function end: `0xffffff80092263bc` / Image offset `0x11a63bc`, immediately before `fdt_offset_ptr`.
- Disassembly: `fdt-check-header-stock-disassembly-20261202.s`.

## Recovered behavior

The stock implementation accepts only `FDT_MAGIC`; it rejects sequential-write `FDT_SW_MAGIC` with `-FDT_ERR_BADMAGIC`. It validates supported/current and compatibility versions, requires current version >= last-compatible version, computes the historical header size (v1/v2/v3/v16/v17), bounds-checks totalsize against header size and `INT_MAX`, checks reserve-map offset, checks the structure block (full span for v17+, start for older versions), and checks the complete strings-block span with overflow protection. Invalid bounds return `-FDT_ERR_TRUNCATED`; invalid versions return `-FDT_ERR_BADVERSION`.

## Reconstruction change

`sources/linux-4.19.191-kernel6/scripts/dtc/libfdt/fdt.c` previously held a much weaker upstream-style check that accepted `FDT_SW_MAGIC` and did not validate block boundaries. It now contains the bounded checks and helper logic from the BL8000 donor `sources/bl8000-linux-4.19/scripts/dtc/libfdt/fdt.c`, whose semantics match the stock disassembly. The active tree already provides `FDT_V1_SIZE` through `FDT_V17_SIZE`; `fdt_header_size_()`/the inline wrapper and `<limits.h>` were added because these API/environment pieces were missing from the active base.

This is a source-level reconstruction grounded in the exact Image. No build, test, device access, or flashing was performed.
