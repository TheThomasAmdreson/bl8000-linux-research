# CCF `clk_core` VDD layout reconstruction

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Image observations

The reviewed Image functions directly access these `struct clk_core` offsets:

| Offset | Field interpretation | Evidence |
|---|---|---|
| `+0x40` / `+0x44` | `num_parents` / `new_parent_index`, 32-bit slots | `clk_core_evict_parent_cache_subtree`; rate-change/reparent paths |
| `+0x48` | current `rate` | prepare and rate-vote paths |
| `+0x70` | flags | prepare/unprepare |
| `+0x78` | orphan byte | orphan-status walk |
| `+0x79` | runtime-PM enabled byte | `clk_register`, speculative-rate and prepare paths |
| `+0x7a` / `+0x7b` | need-sync / boot-enabled bytes | clock sync-state reviews |
| `+0x80` / `+0x84` | prepare/protect counts | prepare/unprepare and rate paths |
| `+0xb8` / `+0xc0` | children hlist / child node | orphan and parent-cache walks |
| `+0xd8` | notifier count | rate-speculation path |
| `+0xe0` | optional VDD class pointer | prepare, vote and rate-set paths |
| `+0xe8` / `+0xec` | committed / pending VDD level | unprepare and set-rate transaction |
| `+0xf0` | rate-change list node | set-rate transaction |
| `+0x100` / `+0x108` | rate ceiling pointer / entry count | rate-to-level helper |

The factory `clk_register` body calls `kzalloc` with `0x110` bytes. This is
consistent with the last observed field ending at `+0x10c`, rounded to the
structure alignment. It also excludes the ordinary `CONFIG_DEBUG_FS` members
from this build: the debugfs dentry/list pair would grow the core past `0x110`
when appended in the Linux 4.19 layout. This is a derived config constraint,
not a recovered `.config` file.

The primary source's pre-VDD structure was eight bytes short before the
`min_rate`/children region. An opaque `u64 stock_layout_reserved_0x88` slot was
added after `protect_count`; its semantic name/value is intentionally unknown.
With that slot, `CONFIG_DEBUG_FS` disabled, and the VDD extension after `kref`,
the expected offsets line up: children `+0xb8`, notifier count `+0xd8`, VDD
class `+0xe0`, and the final rate count at `+0x108`. `kref` is four bytes at
`+0xdc`, consistent with the class beginning at `+0xe0`.

## Source changes in primary tree

In `sources/linux-4.19.191-stock-reconstruction`:

* `clk_core.num_parents` and `new_parent_index` were widened to the observed
  32-bit slots; the fields after them retain their established offsets.
* The missing runtime-PM state byte and opaque eight-byte layout slot were
  added.
* The target defconfig now disables `DEBUG_FS` to match the observed `0x110`
  object allocation and VDD offsets.
* `clk_init_data` and `clk_core` gained the observed VDD metadata fields, and
  `clk_register` copies them and initializes its rate-change list node.
* Rate-ceiling selection, voltage-class voting/update/unwind, prepare/unprepare
  vote lifecycle, subtree voting, provider rate-change error propagation, and
  VDD transaction-list rollback/cleanup have been ported from the separate
  reconstruction copy into primary.

The VDD C implementation remains an instruction-reviewed first pass, not a
verified compiler/object match. In particular, VDD class initializer callers,
module clients, all provider error branches, and clock-init runtime reachability
remain open. No build, test, device action, or flash was performed.
