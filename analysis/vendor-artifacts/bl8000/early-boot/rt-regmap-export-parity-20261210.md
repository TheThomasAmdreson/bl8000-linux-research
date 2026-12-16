# BL8000 RT Regmap export-name parity — 2026-12-10

## Method and scope

Decoded the complete 168,096-entry CONFIG_KALLSYMS name table from the factory Image with
`analysis/scripts/extract_bl8000_kallsyms.py` (address table offset `0x1202400`,
256-byte generated table alignment). The decoder validated the recomputed marker
offsets. Its output was narrowed after decoding to RT-related names; the complete
Image was not re-analyzed in Ghidra.

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Active RT Regmap core SHA-256: `83c8fd9ee99940ddef82525b659dae1a8f82ef2d434a0bf2feca32109537da2d`.
- Active reconstructed header SHA-256: `e5ca31a3a33d3844e78f9c0302ba8bcfa8ecc3a7743cc88c5005c4067ffdc2fc`.
- Extracted all-`rt_` filtered name set SHA-256: `f660ef12c86c6b6cf2dd391835d633dda65a7cec894caacc4bf4b301b333d644`.

## Export parity

The active `rt-regmap.c` contains 17 `EXPORT_SYMBOL` declarations.
For every declaration, the factory KALLSYMS set contains the callable symbol plus
both `__ksymtab_<name>` and `__kstrtab_<name>`. Thus the prior apparent missing
symbols came from an incomplete output filter (`--match rt_regmap`), which omitted
`rt_asyn_regmap_*`, `rt_is_reg_volatile`, `rt_get_regsize`, and `rt_cache_*` names;
it was not evidence that these exports are absent in the factory Image.

| Export | Function address | `__ksymtab` address | `__kstrtab` address |
|---|---:|---:|---:|
| `rt_regmap_cache_sync` (source line 170) | `0xffffff8008b9bcfc` | `0xffffff8009baee28` | `0xffffff8009bf97dd` |
| `rt_regmap_cache_write_back` (source line 211) | `0xffffff8008b9bf30` | `0xffffff8009baee38` | `0xffffff8009bf97f2` |
| `rt_is_reg_volatile` (source line 232) | `0xffffff8008b9c1bc` | `0xffffff8009baedd8` | `0xffffff8009bf980d` |
| `rt_get_regsize` (source line 250) | `0xffffff8008b9c2c0` | `0xffffff8009baedc8` | `0xffffff8009bf9820` |
| `rt_regmap_reg_write` (source line 595) | `0xffffff8008b9c3f0` | `0xffffff8009baee78` | `0xffffff8009bf982f` |
| `rt_asyn_regmap_reg_write` (source line 604) | `0xffffff8008b9c674` | `0xffffff8009baed78` | `0xffffff8009bf9843` |
| `rt_regmap_reg_read` (source line 652) | `0xffffff8008b9c694` | `0xffffff8009baee68` | `0xffffff8009bf985c` |
| `rt_regmap_update_bits` (source line 714) | `0xffffff8008b9c8f0` | `0xffffff8009baee88` | `0xffffff8009bf986f` |
| `rt_regmap_block_write` (source line 732) | `0xffffff8008b9cc04` | `0xffffff8009baee08` | `0xffffff8009bf9885` |
| `rt_asyn_regmap_block_write` (source line 745) | `0xffffff8008b9ccac` | `0xffffff8009baed68` | `0xffffff8009bf989b` |
| `rt_regmap_block_read` (source line 763) | `0xffffff8008b9cd7c` | `0xffffff8009baedf8` | `0xffffff8009bf98b6` |
| `rt_cache_getlasterror` (source line 775) | `0xffffff8008b9ce24` | `0xffffff8009baed98` | `0xffffff8009bf98cb` |
| `rt_cache_clrlasterror` (source line 784) | `0xffffff8008b9ceac` | `0xffffff8009baed88` | `0xffffff8009bf98e1` |
| `rt_regmap_cache_reload` (source line 862) | `0xffffff8008b9cef0` | `0xffffff8009baee18` | `0xffffff8009bf98f7` |
| `rt_regmap_add_debugfs` (source line 887) | `0xffffff8008b9cf70` | `0xffffff8009baede8` | `0xffffff8009bf990e` |
| `rt_regmap_device_register_ex` (source line 1585) | `0xffffff8008b9cf78` | `0xffffff8009baee48` | `0xffffff8009bf9924` |
| `rt_regmap_device_unregister` (source line 1601) | `0xffffff8008b9d664` | `0xffffff8009baee58` | `0xffffff8009bf9941` |

Parity result: 17/17 export names, function symbols, ksymtab records, and kstrtab records found.
This verifies name/export-table presence only; it does not prove ABI signatures, behavior, linker resolution for this target configuration, or object/compiler parity. Those need their own checks.

The existing `rt-regmap-header-symbols-20261210.txt` is a targeted selection artifact, not a complete RT export inventory. Do not use its absence of a name as proof of absence from the factory Image.
