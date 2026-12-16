# MT6360 PMU/PMIC/LDO RT Regmap factory consumers — 2026-12-10

## Scope and build selection

The active BL8000 defconfig has `CONFIG_MACH_MT6877=y`, and
`drivers/misc/mediatek/pmic/mt6360/Makefile` selects the `v1/` subtree for that
machine. The active target config enables `MFD_MT6360_PMU`, `MT6360_PMIC` and
`MT6360_LDO`. The non-v1 copies in this tree are not the selected implementation.

Factory KALLSYMS names these tables and registration helpers:

| Consumer | Factory props VA | Factory fops VA | Register helper VA | Map count | Map VA | Mode |
|---|---:|---:|---:|---:|---:|---:|
| PMU | `0xffffff8009e37f78` | `0xffffff8009e37f68` | `0xffffff80088e9660` | 192 | `0xffffff8009e37fa8` | `0x21` |
| PMIC | `0xffffff8009e3aa60` | `0xffffff8009d9bfd8` | `0xffffff80088f1db8` | 57 | `0xffffff8009e3aa90` | `0x21` |
| LDO | `0xffffff8009e3b1b0` | `0xffffff8009d9c260` | `0xffffff80088f1e4c` | 30 | `0xffffff8009e3b1e0` | `0x21` |

Each registration helper formats the dynamic `name`, then calls the common
factory `rt_regmap_device_register_ex` at `0xffffff8008b9cf78`, stores the
returned regmap pointer and maps failure to `-EINVAL`. This ties the named
props tables to the same RT Regmap core.

## Register-map parity

The Image stores a pointer array of 8-byte pointers to 24-byte descriptors. The
static comparator `analysis/scripts/compare_mt6360_pmic_regmap_tables.py`
compares active `v1` declarations with factory descriptor order, address, size,
type and non-NULL writable-mask pointer. It reports zero mismatches across all
279 entries:

- PMU: 192/192, `mode=0x21`, `io_log=0`.
- PMIC: 57/57, `mode=0x21`, `io_log=0`.
- LDO: 30/30, `mode=0x21`, `io_log=0`.

Full per-entry evidence is `mt6360-pmic-regmap-table-parity-20261210.tsv`
(SHA-256 `a260884f70670c694598124b95388bc3ca3dcec6abb724dbe5e610385733a6c8`);
comparator SHA-256 is
`f1542220c8ba55118ee0911e7a4153365c6f094dbb2dfffce114ab2c1230ab69`. This
checks descriptor metadata and non-NULL mask pointers, not raw mask bytes.

Mode `0x21` selects write-through cache, pass-through chip I/O, multi-byte
register groups and special debug semantics, as for the MT6360 TCPC map. The
PMU/PMIC/LDO groups pointers are null and `rt_format` is zero.

## fops callback recovery and source comparison

Factory `fops` entries are 8-byte pointers to CFI branch stubs. Decoding the
first AArch64 branch at each pointer gives these bodies:

| Consumer | Read slot -> body | Write slot -> body | Image evidence |
|---|---|---|---|
| PMIC | `0xffffff8009256e70` -> `0xffffff80080deea4` | `0xffffff8009260724` -> `0xffffff80080defb4` | `mt6360-pmic-read-callback-image-20261210.txt`; `mt6360-pmic-write-callback-listing-20261210.txt` |
| LDO | `0xffffff8009256e74` -> `0xffffff80080e05a8` | `0xffffff8009260728` -> `0xffffff80080e06b8` | `mt6360-ldo-read-callback-image-20261210.txt`; `mt6360-ldo-write-callback-listing-20261210.txt` |
| PMU | `0xffffff8009256e78` -> `0xffffff80088e9574` | `0xffffff800926072c` -> `0xffffff80088e9588` | `mt6360-pmu-read-callback-image-20261210.txt`; `mt6360-pmu-write-callback-image-20261210.txt` |

PMU callbacks each tail through the exact Image helpers `i2c_smbus_read_i2c_block_data`
(`0xffffff8008d4d660`) and `i2c_smbus_write_i2c_block_data`
(`0xffffff8008d4d7b0`), returning their result. This matches the active
`mt6360_pmu_read_device()` / `mt6360_pmu_write_device()` wrappers.

PMIC and LDO callbacks implement the same checked CRC packet protocol in Image
and active `v1` C:

- accept only addresses with `(addr & 0xc0) == 0` and lengths 1–4;
- form the command byte from low six address bits plus the length selector
  `((len - 1) << 6)` (the Image uses an equivalent low-byte `+0xc0` form);
- reads send `(i2c_addr << 1) | 1`, fetch payload plus CRC, calculate CRC-8 with
the consumer's CRC table, reject mismatch with `-EINVAL`, copy payload on match,
and propagate a negative SMBus read result;
- writes send `i2c_addr << 1`, command, payload and CRC-8, call SMBus I2C block
write with `len + 2` bytes, and propagate its result.

PMIC and LDO share the protocol but use their respective chip-data CRC tables.
Their Image read functions were bounded Ghidra exports; Ghidra did not mark the
write bodies as functions, so the exact existing listing ranges are retained
instead. The PMU callbacks are only direct block-I/O wrappers. Do not apply the
TCPC callback behavior (byte-data branch, wake source, retry loop) to these
three PMIC consumers.

Bounded source/control-flow parity is established for all three maps, register
helpers and callback pairs. Remaining limits: no generated-object/compiler
parity, the raw mask bytes remain outside the file-backed Image, and these
findings do not close RT Regmap's complete internal `struct device` layout or
the full boot audit. No kernel source/build/test/device operation was run.
