# Factory PWRAP wrapper layout — partial static map — 2026-12-10

## Artifact and method

- Exact factory Image: `../vendor-4.19.Image`
- SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Evidence: complete bounded `pwrap_probe` disassembly, complete
  `pwrap_disable` disassembly/decompilation, KALLSYMS decoding, and read-only
  xrefs from the saved Ghidra project. No project reanalysis or image mutation.
- Related files: `pwrap-probe-disassembly-20261208.s`,
  `pwrap-disable-complete-disassembly-20261210.s`,
  `pwrap-disable-stock-pseudocode-20261210.c`,
  `pwrap-disable-global-xrefs-20261210.txt`,
  `pwrap-probe-regmap-call-target-20261210.txt`.

## Observed fields

| `wrp` offset | Recovered use | Evidence |
| --- | --- | --- |
| `+0x00` | device pointer | probe stores the embedded `pdev->dev` pointer at `+0`; `pwrap_disable` passes the pointed-to value to the dynamic debug helper |
| `+0x08` | primary wrapper MMIO base | `pwrap_disable` writes through this field on the feature-bit-9-clear path; probe stores the primary `devm_ioremap_resource` result here |
| `+0x10` | separate `spi_mst` MMIO base | `pwrap_disable` writes through this field on the feature-bit-9-set path; probe maps and stores the second resource here |
| `+0x18` | regmap pointer | probe calls `__devm_regmap_init` at `0xffffff80088a8220` and stores its result at wrapper `+0x18` (`0xffffff80086d8b24`) |
| `+0x20` | master descriptor pointer | `pwrap_disable` reads feature word at descriptor `+0x30`; probe stores master match data at wrapper `+0x20` |
| `+0x28` | slave descriptor pointer | probe stores slave match data at wrapper `+0x28` |
| `+0x30` | `clk_spi` | `devm_clk_get(dev, "spi")`; result stored by probe at `+0x30` |
| `+0x38` | `clk_wrap` | `devm_clk_get(dev, "wrap")`; result stored by probe at `+0x38` |
| `+0x40` | `clk_ulposc` | conditional `devm_clk_get(dev, "ulposc")`; result stored at `+0x40` |
| `+0x48` | `clk_ulposc_osc` | conditional `devm_clk_get(dev, "ulposc_osc")`; result stored at `+0x48` |
| `+0x50` | `clk_wrap_sys` | feature-bit-12 path calls `devm_clk_get(dev, "wrap_sys")`; result stored at `+0x50` |
| `+0x58` | `clk_wrap_tmr` | same feature-bit-12 path calls `devm_clk_get(dev, "wrap_tmr")`; result stored at `+0x58` |
| `+0x60` | `rstc` | `__devm_reset_control_get(dev, "pwrap", NULL, NULL)`; result stored at `+0x60` |
| `+0x68` | `rstc_bridge` | only in bridge-feature path: reset handle requested with ID `"pwrap-bridge"`; stored at `+0x68` |
| `+0x70` | `bridge_base` | only in bridge-feature path: named memory resource `"pwrap-bridge"` is mapped and stored at `+0x70` |

String arguments and pointer-store instructions in the saved probe disassembly:

| Member | Call PC | String VA / content | Store PC |
| --- | --- | --- | --- |
| `clk_spi` | `0xffffff80086d80dc` | `0xffffff80098dd19b` / `spi` | `0xffffff80086d80e8` |
| `clk_wrap` | `0xffffff80086d81c8` | `0xffffff80097872e0` / `wrap` | `0xffffff80086d81d4` |
| `clk_ulposc` | `0xffffff80086d8304` | `0xffffff8009965dd9` / `ulposc` | `0xffffff80086d8310` |
| `clk_ulposc_osc` | `0xffffff80086d835c` | `0xffffff80097872e5` / `ulposc_osc` | `0xffffff80086d8368` |
| `clk_wrap_sys` | `0xffffff80086d83c0` | `0xffffff8009773ecb` / `wrap_sys` | `0xffffff80086d83cc` |
| `clk_wrap_tmr` | `0xffffff80086d8418` | `0xffffff800980ca92` / `wrap_tmr` | `0xffffff80086d8424` |
| `rstc` | `0xffffff80086d8088` | `0xffffff800980ca8c` / `pwrap` | `0xffffff80086d8094` |
| `rstc_bridge` | `0xffffff80086d8178` | `0xffffff80097f9a5b` / `pwrap-bridge` | `0xffffff80086d8184` |
| `bridge_base` | `0xffffff80086d8138` (`platform_get_resource_byname`), then `0xffffff80086d814c` (`devm_ioremap_resource`) | `0xffffff80097f9a5b` / `pwrap-bridge` | `0xffffff80086d8158` |

The probe allocates `0x78` bytes with `devm_kmalloc` and stores the returned
wrapper pointer in global `wrp` at `0xffffff800a184ee8` (store instruction at
`0xffffff80086d7f5c`). The saved KALLSYMS table names that global `wrp`.

The probe allocates exactly `0x78` bytes. All 15 pointer-sized slots from
`+0x00` through `+0x70` are now accounted for by probe stores and uses. The
clock helper at `0xffffff80086ae0dc` is independently identified as
`devm_clk_get` in `mtu3-optional-clock-api-analysis-20261201.md`; reset and
resource helper roles are supported by the call arguments, result handling,
and matching factory strings. The first six members and trailing clock/reset/
bridge members in the active declaration now follow these recovered offsets.
This is a private source layout, not an external binary ABI.

Under the active 64-bit pointer layout, the declaration now totals `0x78`
bytes (15 pointer-sized fields), matching the factory allocation. No compiler
layout tool or build was run; this size follows from the recovered member
sequence and the AArch64 pointer width.

## Cross-reference and call-path limit

`pwrap_disable` (`0xffffff80086d7e1c`) reads global `wrp`, and probe writes the
global. The only saved Ghidra incoming xref to the function body itself is its
KALLSYMS address entry at file offset `0x1228ff8`; the full-image direct AArch64
`BL` census found no caller. This shared data does not establish that
`pwrap_disable` is invoked. See
`pwrap-disable-absolute-pointer-census-20261210.txt` and
`pwrap-disable-function-xrefs-20261210.txt` for boundaries.

The active declaration now includes `clk_wrap_sys` and `clk_wrap_tmr` between
`clk_ulposc_osc` and `rstc`, matching the remaining observed offsets. Probe
behavior for enabling and error unwinding these two feature-bit-12 clocks still
needs full control-flow comparison; recovering their fields does not by itself
prove that the current probe implementation is equivalent. No build, test, or
device/flash operation was performed for this update.

## Clock-control cross-check

The probe body confirms feature bits 11 and 12 are the descriptor's ULPOSC and
`wrap_sys`/`wrap_tmr` groups, respectively. Under bit 12 it acquires both
`devm_clk_get` handles in order (`"wrap_sys"`, then `"wrap_tmr"`) and stores
them at `+0x50` and `+0x58`. Later control flow calls the factory clock-core
helpers on those same slots; KALLSYMS identifies the relevant callees as
`clk_prepare`, `clk_enable`, `clk_disable`, and `clk_unprepare`. Failure paths
unwind in reverse order. The current reconstruction does not yet request or
enable these two clocks in `pwrap_probe`; therefore its bit-12 probe behavior
is incomplete even though the struct layout now matches. Exact error labels,
branch targets, and ordering are preserved in
`pwrap-probe-disassembly-20261208.s` (notably `0x86d8fb4..0x86d9058` and
cleanup at `0x86d8c5c..0x86d8ca4`).
