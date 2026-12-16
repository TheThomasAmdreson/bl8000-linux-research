# BL8000 `early_init_dt_scan` review

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS VA/range: `0xffffff8009c82cf4..0xffffff8009c82d1c`.
- Image offsets: `0x1c02cf4..0x1c02d1c`; bounded listing: `early-init-dt-scan-stock-disassembly-20261202.s`.
- Direct targets: `early_init_dt_verify` at Image offset `0x1c02c54`; `early_init_dt_scan_nodes` at `0x1c02cb0`.
- Next function: `unflatten_device_tree` at `0xffffff8009c82d1c`.

## Control flow and source match

The function preserves `x29/x30`, calls `early_init_dt_verify(params)` and branches on its boolean result. False returns `false` immediately and does not invoke node scans. True calls `early_init_dt_scan_nodes()`, then returns `true`. This matches the active `drivers/of/fdt.c` source; the preceding review of `early_init_dt_scan_nodes` confirms the ordered `/chosen`, root cell-count, then memory scans. Thus failure in an individual callback scan is not treated as a failure of this wrapper; the wrapper only gates all three scans on `early_init_dt_verify`.

This establishes the static FDT acceptance-to-scan transition in the factory Image. It does not establish whether #103 supplied a valid FDT, which callback properties were present, or the resulting physical memory map. No build, test, device operation, or flash was performed.
