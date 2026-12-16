# Syscon regmap read/write operation path review

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Active source snapshot

| Source | SHA-256 |
|---|---|
| `drivers/base/regmap/regmap.c` | `da82389c001ee9f9dab8188b381c24b11310a99b9715f7ab893d9c16d396b394` |
| `drivers/base/regmap/internal.h` | `3cd724554f55b4abfd42bb23e25add2b3a7976fcef43816d00cea8b0fd0273aa` |
| `include/linux/regmap.h` | `2f9883a677ae729067a0e70113097ac412c30dd6f704ae24080d56ec069c85db` |
| `drivers/base/regmap/regmap-mmio.c` | `ba56416a0dd8fd91fb3872ebbe71121588f74fdeedc67d7b54a6a4c3e788cfa1` |
| `arch/arm64/include/asm/io.h` | `d5013b5eb8a3a607229b6920c1f3aaa1ec07b33a8856b2a817a358cab06a3ede` |

## Image function and pointer map

| Function/path | Image VA | Saved evidence |
|---|---:|---|
| `regmap_read()` wrapper | `0xffffff80088aa698` | `regmap-read-wrapper-image-export-20261211.txt`, SHA-256 `bb1475a2b50bb7c3cb32a35a1364f4f4b631f620caf33d2e65b382744c237f26` |
| `_regmap_read()` | `0xffffff80088aa77c` | `regmap-read-internal-image-export-20261211.txt`, SHA-256 `aa0d287d085394c0e0724c5cc20451f5906e807b854a35609304a948766c577e` |
| `regmap_write()` wrapper | `0xffffff80088a891c` | `regmap-write-wrapper-image-export-20261211.txt`, SHA-256 `fee017bf862431836267b8caea2d743b7327555632238d037a23445bcafbce67` |
| `_regmap_write()` | `0xffffff80088a8670` | `regmap-write-internal-image-export-20261211.txt`, SHA-256 `364213b4c33e482948c97fcb0af02c82e6a2f2cb1a807024c309b42458f9595c` |
| `_regmap_bus_reg_read()` | `0xffffff80088a7a78` | `regmap-bus-reg-read-image-instructions-20261211.txt`, SHA-256 `7fcb3debc9818743ac978a2709820179f79d5805529adde5e90bb37170d45b80` |
| `_regmap_bus_reg_write()` | `0xffffff80088a7aec` | `regmap-bus-reg-write-image-instructions-20261211.txt`, SHA-256 `3f51d8ec0460f71b2ad78b3e83546cbb3daa3ef66f3e4afdae01dbe7655b6e23` |
| MMIO bus `reg_write` wrapper | `0xffffff80088b0284` | `regmap-mmio-write-wrapper-image-instructions-20261211.txt`, SHA-256 `d74cc43a9462cdf61d210753bcccee761017b5db3b47e4431f84bbc829aa50c7` |
| MMIO bus `reg_read` wrapper | `0xffffff80088b0328` | `regmap-mmio-read-wrapper-image-instructions-20261211.txt`, SHA-256 `648cca6c43b29813ad5314b6407138e266dc1dd599cc43b55017ae0e07e15fec` |
| selected MMIO `read32le` callback | `0xffffff80088b01a4` | `regmap-mmio-read32le-image-instructions-20261211.txt`, SHA-256 `9e565ed52089a9308126e98e9788da4f2d6125e4b2abdbbdbb4eadb0ce7d706e` |
| selected MMIO `write32le` callback | `0xffffff80088b01c4` | `regmap-mmio-write32le-image-instructions-20261211.txt`, SHA-256 `2a4e45fd9b9d4cf952bbb17e3cd1596b4ea4266ba76184f46c180ab51e915384` |

The named entry identities for `_regmap_read()` and `_regmap_write()` are also
recorded in `cpu-isolation-xref-function-index-20261206.txt`; other static
function names above are attributed by the recovered call sites, callback
tables and instruction semantics rather than a standalone KALLSYMS label.

## Caller-specific path

For syscon, the exact Image core initializer selects the direct register bus
callbacks because `regmap_mmio` supplies `reg_read`/`reg_write` while generic
`read`/`write` are NULL. The stored map fields are at offsets `+0x148` and
`+0x150`; bus context is at `+0xa0`, bus pointer at `+0x98`. Image CFI entries
`0xffffff800925ad0c` and `0xffffff800926d330` branch to the two direct bus
wrappers above. Those wrappers load the bus's `reg_read` at `bus+0x38` or
`reg_write` at `bus+0x20`, pass the saved bus context and original register /
value arguments, and return the callback result. Active `struct regmap_bus`
layout has the same field order and the matching `_regmap_bus_reg_read()` /
`_regmap_bus_reg_write()` bodies at `regmap.c:2402` and `:1705`.

The exact Image MMIO bus constant is at `0xffffff8009a9bb28`; saved bytes in
`regmap-mmio-bus-image-bytes-20261211.txt` show write callback CFI pointer
`0xffffff800926d344` at offset `+0x20` and read callback pointer
`0xffffff800925acf8` at `+0x38`. Those entries branch to the two MMIO wrappers
above. In those wrappers, context fields match `regmap_mmio_context`: `clk`
`+0x10`, write callback `+0x18`, read callback `+0x20`. The context was
initialized with `clk_id == NULL`, so `ctx->clk` is `ERR_PTR(-ENODEV)` and the
enable/disable-clock calls are skipped. The wrappers invoke the selected
context callback and return success; their checked indirect calls include
Image CFI guards.

The selected context callbacks were followed in the companion
`regmap-core-init-image-source-review-20261211.md`: `read32le` is a 32-bit load
plus ARM64 read barrier/control dependency and `write32le` is a write barrier
plus 32-bit store. This closes the syscon direct read/write callback chain
from regmap API wrapper through MMIO access at bounded semantic scope.

## API/cache behavior compared with active source

The `regmap_read()` wrapper checks `IS_ALIGNED(reg, map->reg_stride)`, acquires
the configured map lock, calls `_regmap_read()`, unlocks and returns its result.
The write wrapper has the same sequence around `_regmap_write()`. Both Image
wrappers match the active source at `regmap.c:2472-2489` and `:1773-1790`, with
additional CFI validation around indirect lock callbacks.

For the syscon-created map, `REGCACHE_NONE` makes `regcache_init()` set
`cache_bypass=true`; `cache_only` remains false. Thus `_regmap_read()` skips
cache lookup/write, checks readable access, invokes the stored callback, and
returns the callback result. `_regmap_write()` checks max/access restrictions,
skips cache write, and dispatches to the stored callback. These are the
corresponding active-source branches in `regmap.c:1734-1790` and `:2428-2489`.
The Image's optional per-CPU trace/observer code surrounds successful
operations; active source has `trace_regmap_reg_read/write()` at the same
semantic points. Exact static-key/listener internals are not expanded here.

## Remaining limits

- This closes the direct syscon read/write route at bounded semantic scope,
  not every regmap bus/cache/range/config branch.
- #103's final FDT, mapped-resource validity, syscon/clock provider runtime
  success, selected runtime mux parents, and MTU3 USB success remain unknown.
- The larger MTU3 supplier/defer graph and LK watchdog/FDT boot attribution
  remain open in `boot-critical-source-closure-checklist-20261211.md`.

Static analysis only; no source/config change, build, test, config generation,
phone operation, or flash was performed.
