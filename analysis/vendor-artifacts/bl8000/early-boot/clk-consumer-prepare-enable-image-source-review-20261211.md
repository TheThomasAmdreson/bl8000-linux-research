# CCF consumer prepare/enable path: Image/source review

Date: 2026-12-11. Factory input is `vendor-4.19.Image` (SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`).
Comparison source is the active reconstruction's
`sources/linux-4.19.191-stock-reconstruction/drivers/clk/clk.c`.

## Exact functions and retained exports

| Factory KALLSYMS function | Image VA | Candidate source | Raw export SHA-256 |
|---|---:|---|---|
| `clk_prepare` | `0xffffff80086b0eb4` | `clk_prepare()` / inlined prepare-lock wrapper | `dc27548dc532515aaabe1576c81297c706f39cccd9dcfdef5021e5f0b3930eb3` |
| `clk_enable` | `0xffffff80086b10c0` | `clk_enable()` / inlined enable-lock wrapper | `12a6a3aa53c515f364a12d03d3cf0729f8e28a382e2f0192da2f2310a63d866e` |
| `clk_disable` | `0xffffff80086b0fb0` | `clk_disable()` / inlined disable-lock wrapper | `d776fb87b99d91ecf7da543d32858d197f180bd2af1543b538bbb7a2858f721c` |
| `clk_unprepare` | `0xffffff80086b0dc0` | `clk_unprepare()` / inlined unprepare-lock wrapper | `08d0614cbd8efd11e9139fa5bb56e77d7b8a2147a4f43d99a2ca796f5d115948` |
| inferred `clk_core_prepare` | `0xffffff80086b6bdc` | `clk_core_prepare()` | `2e4c2b5843c8f36e902a08183e023874ce263912c496b90f6ee24079c8376a3b` |
| inferred `clk_core_enable` | `0xffffff80086b72b0` | `clk_core_enable()` | `20e2f0fe5f0de41025e984c37ec18df56565f4decf87d134903bfdb73fed101f` |
| inferred `clk_core_disable` | `0xffffff80086b6fac` | `clk_core_disable()` | `9dd0aed0eca997c5c0764dc467328160ff3c5b20b79275745f1f18dde89e042b` |
| inferred `clk_core_unprepare` | `0xffffff80086b6894` | `clk_core_unprepare()` | `56ed212e6ee49038b30f0cd5f1289be60734b9c4f860eba70e3dcee301e3d41f` |

Each raw export is in this directory as
`clk-{prepare,enable,disable,unprepare,core-prepare,core-enable,core-disable,core-unprepare}-image-export-20261211.txt`.
The first four public names are confirmed by the Image's KALLSYMS evidence
(`early-boot/smi-clock-call-targets-kallsyms-20261203.txt`); static core
helper names are inferred from call edges and source-shaped behavior, not
claimed as exported symbol names.

## Parameters, state and call edges

The four public routines receive a `struct clk *` in `x0`; its first word is
`clk->core`. Their core callees receive that `struct clk_core *`. In the
reconstructed `struct clk_core`, the observed Image counters are
`enable_count` at `+0x7c` and `prepare_count` at `+0x80`; `flags` is at `+0x70`,
the parent pointer at `+0x28`, ops at `+0x08`, hardware at `+0x10`, device at
`+0x20`, and rate at `+0x48`. These offsets are used here as observed
correspondence with the active member order, not as compiler-derived layout
proof.

The prepare wrapper uses mutex `0xffffff8009e056d0`, owner/depth state at
`0xffffff800a184c68/+0x70`, and calls core body `0xffffff80086b6bdc`. The
enable wrapper saves/restores DAIF around the IRQ-safe spinlock at
`0xffffff800a184c74`, with owner/depth at
`0xffffff800a184c80/+0x88`, then calls `0xffffff80086b72b0`. Disable calls
`0xffffff80086b6fac`; unprepare calls `0xffffff80086b6894`. Recursive lock
ownership/depth paths are visible in the exports and correspond to the
active `clk_prepare_lock()` and `clk_enable_lock()` re-entrancy logic.

## Bounded source correspondence

- `clk_prepare()` returns zero for a NULL handle and otherwise enters the
  prepare-lock path. `clk_core_prepare()` short-circuits NULL/already-prepared
  cores; on the zero-count path it acquires runtime PM, prepares the parent,
  performs trace/VDD work, calls provider `ops->prepare(hw)` if present, and
  either unwinds on error or increments the count and applies rate protection
  for `CLK_SET_RATE_GATE`. The observed Image order/control flow corresponds
  to active `clk.c` lines 910-995. Image also contains stock trace callbacks,
  VDD-level/Fmax handling and rollback; exact provider callback targets and
  runtime-PM subpaths are not closed by this report.
- `clk_enable()` returns zero for a NULL handle and enters the IRQ-safe
  enable-lock path. `clk_core_enable()` rejects an unprepared core, recursively
  enables the parent on the zero-enable-count path, calls `ops->enable(hw)`,
  disables the parent on callback failure, and increments the count on success.
  This matches the active source at lines 1063-1129 at outer-flow scope.
- `clk_disable()` ignores NULL/error handles. Its core path checks for
  underflow/critical-clock conditions, decrements the enable count, invokes
  `ops->disable(hw)` only on the final reference, then disables the parent.
  This matches active source lines 1006-1060 at bounded scope.
- `clk_unprepare()` ignores NULL/error handles. Its core path checks
  underflow/critical-clock conditions, removes rate protection, decrements the
  prepare count, warns if still enabled, invokes `ops->unprepare(hw)` on the
  final reference, drops runtime PM/VDD state and recursively unprepares the
  parent. This matches active source lines 842-905 at bounded scope.

## USB consumer handle mapping in the saved live DT

This supplements the factory Image control-flow review with the separately
captured `diagnostics/hardware/device-tree-live.dts`; it is not attribution of
the exact attempt #103 handoff FDT. Its MTU3 clock tuples are
`<0x45 0x24 0x7a 0x0c 0x45 0x2d 0x45 0x33>` and names are ordered
`sys_ck`, `ref_ck`, `dma_ck`, `host_ck`. The candidate `get_ssusb_rscs()` also
requests optional `mcu_ck`, which has no named entry in this saved DT:

| `ssusb_mtk` member | DT name / tuple | Recovered supplier |
|---|---|---|
| `sys_clk` | `sys_ck`, `<0x45 0x24>` | IFRAO ID 36 `ifrao_ssusb`, parent `fusb_ck` |
| `ref_clk` | `ref_ck`, `<0x7a 0x0c>` | APMIXED ID 12 `usbpll` |
| `mcu_clk` | no `mcu_ck` tuple | candidate optional lookup yields no handle for the saved DT |
| `dma_clk` | `dma_ck`, `<0x45 0x2d>` | IFRAO ID 45 `ifrao_apdma`, parent `axi_ck` |
| `host_clk` | `host_ck`, `<0x45 0x33>` | IFRAO ID 51 `ifrao_ssusb_xhci`, parent `fssusb_xhci_ck` |

The provider IDs/names and parent links are independently reflected in
`clock-evidence/selected-tables.txt`, `include/dt-bindings/clock/mt6877-clk.h`
and the active MT6877 descriptor tables. Since the CCF public `clk_prepare`
and `clk_enable` bodies return zero on a NULL handle and disable/unprepare
return without work for NULL/error handles, the five-slot
`ssusb_clks_enable()` path tolerates the absent optional `mcu_ck` in this
saved DT. This only explains the candidate behavior under this captured DT;
it does not establish that #103 carried the same tuples or that any non-NULL
provider handle/gate was successfully resolved or enabled.

## Audit limits and next work

This closes the generic CCF consumer wrapper and outer core transitions at
bounded source-flow scope; it does not prove which MT6877 clocks were returned
to the USB driver, whether their provider callbacks succeeded on attempt #103,
or the runtime parent/rate/DRAM state. Indirect provider operations, exact CCF
helper descendants, provider resource state and #103 FDT attribution remain
open. The saved-live-DT handles and the previously reviewed MT6877 mux/factor
callbacks are now mapped above; do not treat that mapping as #103 proof. Next
close the exact Image `devm_clk_get_optional()`/OF provider lookup path used
by `get_ssusb_rscs()`, then reconcile lookup/defer behavior with the remaining
MTU3 helper gaps and LK/FDT/watchdog evidence. No build, test, config
generation, device operation or flash was performed.
