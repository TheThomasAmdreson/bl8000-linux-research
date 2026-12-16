# BL8000 MTU3 clock enable and disable dispatch, 2026-12-14

## Scope and evidence

This review joins the MTU3 clock tuples to the actual CCF indirect calls,
provider callbacks and return paths in the stock Image. In particular, a
failure returned by a TOP mux write can reach the consumer, while a failure
returned by the IFRAO gate write is discarded by that callback. The factory
registration of the AXI parent also exposes a separate source discrepancy.

Factory `../vendor-4.19.Image` SHA-256
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`,
base `0xffffff8008080000`. The companion
`mtu3-ccf-enable-gate-dispatch-image-bytes-20261214.txt` (SHA-256
`f78036c27573b93ec45402bd6c3ac27c8a0f642e13802eeb0414ec391ae044f5`)
records same-Image KALLSYMS, table bytes, CFI destinations, WARN records,
and the actual instructions missing after the Ghidra BRKs. It also records
the hashes of the retained inputs. All 171 words in the six indicated
provider windows from `../clock-evidence/clock-code.s` equal their Image
words. Reused the retained `clk-core-enable-image-export-20261211.txt`,
`clk-core-disable-image-export-20261211.txt` and
`clk-register-image-export-20261211.txt`. The missing facts were local
Image bytes, with no need for a fresh Ghidra session. Numbers starting at
`0x63...` or `0x64...` below are file offsets when explicitly marked.

## Factory FDT and selected clock graph

The official base plus DTBO entry 0 is
`../lk-main-dtb-overlay0-20261130.fdt`, SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.
See `factory-usb-fdt-resource-closure-20261211.md` and
`factory-stock-merged-fdt-dtc-20261213.dts:873–890,8310–8319`.
Node `/usb0@11201000` has four clock names. Phandle `0x45` selects
`/syscon@10001000` (IFRAO, one argument). TOP is the distinct syscon
at `0x10000000`. The order below omits the separate APMIXED `ref_ck`
in slot 1 and the absent optional `mcu_ck`. Only the IFRAO gates are
direct specifiers. Factor and mux parents are resolved by descriptor name
under the condition that the corresponding cores exist and are linked.

| MTU3 name, tuple | IFRAO gate, mask | TOP 1:1 factor | TOP mux | TOP enable / disable offsets and mask |
|---|---|---|---|---|
| `sys_ck <0x45 0x24>` | 36 `ifrao_ssusb`, `0x2` | 99 `fusb_ck` | 154 `usb_sel` | `0xa8 / 0xa4`, `0x80` |
| `dma_ck <0x45 0x2d>` | 45 `ifrao_apdma`, `0x40000` | 78 `axi_ck` | 122 `axi_sel` | `0x18 / 0x14`, `0x80` |
| `host_ck <0x45 0x33>` | 51 `ifrao_ssusb_xhci`, `0x80000000` | 100 `fssusb_xhci_ck` | 155 `ssusb_xhci_sel` | `0xa8 / 0xa4`, `0x8000` |

The IFRAO gate records at VA `0xffffff8009a588f0`, `0xffffff8009a58b30`
and `0xffffff8009a58cb0` all point at bank 2 (`0xffffff8009a58fc8`).
Its physical field order is **status, clear, set** with words
`0xac, 0xa8, 0xa4`. At file offsets `0x63e8f8–0x63e910`,
`mtk_clk_register_gates` loads `w4,w3` from offsets 4 and 8, `w5`
from 0. In `mtk_clk_register_gate`, `0x640064–0x64006c` save these
arguments and `0x6400a4–0x6400ac` store set, clear, status and bit
at gate offsets `+0x20, +0x24, +0x28, +0x2c`. Accordingly the IFRAO
enable write uses **0xa8**, disable uses **0xa4**, and status uses
**0xac**. The earlier reading of the packed triple as set/clear/status
in the IFRAO callback review swapped set and status. This corrects that
interpretation. The active source already has the factory order.

For sources under `sources/linux-4.19.191-stock-reconstruction/`, see
`drivers/clk/mediatek/clk-mtk.h:150–165`, `clk-mtk.c:78–99,127–149`,
`clk-gate.c:298–341`, `clk-mt6877.c:30,380–381,422–425,1440–1444,1617–1626,1932–1936,1968–1976,2071–2072,2089–2090,2101–2102`,
and `include/dt-bindings/clock/mt6877-clk.h:88,109–110,132,164–165,255,264,270`.

## From registered ops to the actual callback

The factor loop at Image file offset `0x63e838` calls KALLSYMS
`clk_register_fixed_factor` (`0xffffff80086bb300`). The similarly named
`clk_hw_register_fixed_factor` has a distinct entry at
`0xffffff80086bb208`. The former materializes `clk_fixed_factor_ops`
at `0xffffff8009a55388` in `x9` and stores it in the local init data
before calling `clk_hw_register` at `0xffffff80086bb3a4`. The factor
has NULL enable and disable slots. Thus the factor can recurse to a parent
and update counts without a hardware enable callback of its own.
See `drivers/clk/clk-fixed-factor.c:65–118`.

The IFRAO descriptor's ops pointer at `+0x28` travels through `x7` into
init data (`0x63e8f4, 0x64005c, 0x6400cc` in the Image).
`mtk_clk_register_muxes` at `0xffffff80086c0d00` takes the TOP mux
ops from `+0x30` and stores the descriptor, lock and regmap in the
hardware object. It ORs the flags with `0x4` before `clk_register(NULL, hw)`
(file offsets `0x640dcc–0x640e0c`). See `clk-mux.c:247–281`.

At `clk_core_enable` (`0xffffff80086b72b0`), instructions
`0xffffff80086b740c–0xffffff80086b7438` take `core->ops` at `+8`,
load its enable pointer at `+0x20`, skip NULL or call via `blr x20`
with `core->hw` at `+0x10`. Disable (`clk_core_disable`,
`0xffffff80086b6fac`) uses ops `+0x28` at
`0xffffff80086b70fc–0xffffff80086b7124`. For the aligned CFI addresses
below, the subtract/rotate checks reduce to dividing the byte difference
from the branch table base by four. Enable uses base
`0xffffff800926aae8` and unsigned limit 35. Disable uses base
`0xffffff8009263508` and limit 38. All four entries pass.

| Ops object and slot | CFI entry | Index | Actual branch target |
|---|---|---:|---|
| `mtk_clk_gate_ops_setclr 0xffffff8009a56380 +0x20` | `0xffffff800926ab58` | 28 | `mtk_cg_enable 0xffffff80086bfba0` |
| same `+0x28` | `0xffffff8009263558` | 20 | `mtk_cg_disable 0xffffff80086bfbd0` |
| `mtk_mux_gate_clr_set_upd_ops 0xffffff8009a56c90 +0x20` | `0xffffff800926ab10` | 10 | `mtk_clk_mux_enable_setclr 0xffffff80086c0b88` |
| same `+0x28` | `0xffffff800926355c` | 21 | `mtk_clk_mux_disable_setclr 0xffffff80086c0c0c` |

The branch words and KALLSYMS are both present in the companion file.
Indirect targets are resolved from those data, independent of Ghidra's
recorded reference coverage. See `include/linux/clk-provider.h:239–247`.

## Error propagation and reference counts

The following transitions agree with `drivers/clk/clk.c:1006–1031,1063–1097`.

- With a nonzero prepare count and zero enable count, the parent is enabled
  first at `0xffffff80086b7300`. Parent failure branches to the return
  at `0xffffff80086b7308`, skipping the child's callback and increment.
  An already enabled core only increments its own count. A NULL core succeeds.
- The TOP mux enable function passes the clear offset and mask shown above
  to `regmap_write` (`0xffffff80088a891c`) at `0xffffff80086c0be0`,
  preserves `w0` across optional unlock and returns it. A nonzero callback
  result at `0xffffff80086b7534` takes the parent disable at
  `0xffffff80086b753c` and returns the saved error. If encountered while
  recursively enabling a linked mux for this consumer, the error propagates
  through the factor to the IFRAO core before its clear write. See
  `drivers/clk/mediatek/clk-mux.c:78–119`.
- IFRAO `mtk_cg_enable` calls the same regmap API at
  `0xffffff80086bfbc0` and immediately zeroes `w0` at
  `0xffffff80086bfbc4`. Even a returned error from that write reaches
  CCF as success. The count increments at `0xffffff80086b72e8–0xffffff80086b72ec`
  and this write alone cannot trigger parent rollback. See
  `drivers/clk/mediatek/clk-gate.c:174–186,204–214,252–258`.
- A noncritical final disable invokes the optional callback, then releases
  the parent at `0xffffff80086b7224`. Both IFRAO and TOP disable writes
  (`0xffffff80086bfbf0`, `0xffffff80086c0c5c`) discard the result.
  Multiple references only decrement the count. The AXI mux requires
  special care here because of its critical flag.
- For the lower bus path see `regmap-operation-path-image-source-review-20261211.md`
  and `drivers/base/regmap/regmap.c:1734–1790`. The error analysis is
  conditional. It establishes how a returned error is treated without
  claiming that a particular mapped MMIO write failed or succeeded.

## Warning continuations recovered from the Image

The saved Ghidra functions omit instructions immediately following these
`brk #0x800` sites. Within the KALLSYMS bounds of `__bug_table`, the
relative signed displacement in each matching entry points to the exact
BRK. All three have flags `0x0901` at entry `+4`, consistent with
`BUGFLAG_WARNING | BUGFLAG_TAINT(TAINT_WARN)` in
`include/asm-generic/bug.h:10–13` and `include/linux/kernel.h:593`.

| Condition | BRK VA | Relative record VA | Continuation if resumed |
|---|---|---|---|
| Enable without prepare | `0xffffff80086b7570` | `0xffffff8009fcb3a8` | `mov w20, #-108` and branch to `0xffffff80086b7540`, returning `-ESHUTDOWN` |
| Disable with zero references | `0xffffff80086b7254` | `0xffffff8009fcb388` | branch to `0xffffff80086b7228` |
| Disable with one critical reference | `0xffffff80086b726c` | `0xffffff8009fcb390` | same return with no decrement or hardware callback |

`include/uapi/asm-generic/errno.h:91` assigns 108 to `ESHUTDOWN`.
No runtime warning or panic policy is inferred.

## Registration discrepancy exposed by the DMA parent

TOP ID 122 `axi_sel` has descriptor flags `0x800`, which become `0x804`
at registration. This sets `CLK_IS_CRITICAL` (bit 11). The other two
selected TOP muxes have `0x4`. The IFRAO descriptors have zero flags
before their constructor adds `0x1004`. Therefore the AXI mux in this
graph exercises the critical registration logic if registration reaches it.
The normal first consumer of an already enabled AXI mux takes the additional
reference path. Reaching a hardware callback on each consumer request
cannot be assumed.

In the saved `clk_register` body at `0xffffff80086b3c48`, both
`0xffffff80086b4378` and `0xffffff80086b45e0` test flags byte
`+0x71`, bit 3. The first critical pair calls prepare/enable at
`0xffffff80086b4380 / 0xffffff80086b43e4` after saving boot-enabled
state. It proceeds through hold state and orphan processing. The empty
list and loop exit at `0xffffff80086b4428` and `0xffffff80086b4484`
both reach `0xffffff80086b45a0`, including a second optional
`ops + 0xa0` invocation prior to the second critical pair at
`0xffffff80086b45e8 / 0xffffff80086b464c`. All three selected ops
objects have a NULL `+0xa0` slot. Both critical pairs discard the
prepare and enable return values. The further bit-15 branch starting
at `0xffffff80086b4684` is separate and is clear for these descriptors.

The pre-correction active `drivers/clk/clk.c` (SHA-256
`a0ad9404dd6fcd1a3639f0f29bc3cd2f1b703ac1c3b65916b59961524f7d0c75`,
`__clk_core_init` around lines 3373 and 3427–3468) had a single optional
init and a single critical pair that checked both returns and unwound on
failure. This is a source difference in registration, distinct from the
matching generic enable/disable and gate callback bodies above. The
registration branch warrants a separate focused source correction.

## Boundaries

The joined dispatch describes the factory graph and the selected ops for
linked providers. Actual registration, parent selection, current counts,
syscon mapping, gate state, warning handling, and hardware behavior are
unobserved. No attribution to attempt #103 is required. This review used
only static files. No device, build, configuration generation or boot was
involved.
