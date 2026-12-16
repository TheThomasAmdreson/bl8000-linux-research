# `clk_vote_rate_vdd` Image review

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Raw listing: `clk-vote-rate-vdd-stock-disassembly-20261202.s`

## Identity and ABI

Exact KALLSYMS bounds are `clk_vote_rate_vdd` at
`0xffffff80086b08ec` and `clk_unvote_rate_vdd` at `0xffffff80086b0a0c`.
Arguments are `x0=clk_core *core`, `x1=rate`; return is a status in `w0`:
zero when there is no VDD class or the vote/update succeeds, otherwise the
underlying error (including `-EINVAL` when no ceiling matches). The selected
level is internal and is not returned.

## Image behavior

`core+0xe0` is the optional VDD class pointer. With no class, the helper
returns level 0. Per-clock rate metadata is a pointer vector at `core+0x100`
with count at `core+0x108`. It compares `(rate+500)/1000` to each non-NULL
64-bit rate value rounded with the same `+500`/`/1000` rule, choosing the
first ceiling level;
missing/out-of-range selection logs and returns `-EINVAL`.

For a selected level, class fields observed are: level count `+0x30`, vote
counter array pointer `+0x28`, mutex `+0x40`. If the level is valid it locks
the mutex, increments the level counter, calls
`clk_update_vdd(class, level)`, rolls the counter back if that call fails, and
unlocks. Exact callees are KALLSYMS `clk_update_vdd` at
`0xffffff80086b05f0`, `mutex_lock` at `0xffffff800923e594`, and `mutex_unlock`
at `0xffffff800923e5e0`.

The matching unvote path is also bounded in the retained listings:
`clk_unvote_rate_vdd` (`0xffffff80086b0a0c..0xffffff80086b0b38`) repeats the
rate-to-level selection, then releases that level; no VDD class is a no-op.
`clk_unvote_vdd_level` (`0xffffff80086b083c..0xffffff80086b08ec`) checks the
level against class `+0x30`, locks `+0x40`, rejects an already-zero level
counter at the pointer in `+0x28` with a BUG path, decrements, calls
`clk_update_vdd`, restores the count if update fails, and unlocks. This
counter rollback makes a regulator update error leave the old vote accounting
intact. The `clk_vote_rate_vdd` helper returns the update status, not the
selected index; `clk_core_prepare` independently selects and stores the
committed/pending index after a successful helper call.

`clk_register` populates the optional class, rate-vector pointer, and count
from the factory's extended init-data offsets `+0x28`, `+0x30`, and `+0x38`.
This confirms the VDD role of those core fields but not provider initializers.
The vector contains direct
`unsigned long` rates, not pointers to `+0x1f4` records; `0x1f4` is the
immediate 500 added before rounded-kHz division. This matches the Xiaomi
reference's flat `rate_max` array. The helper's standalone behavior is bounded;
`clk_update_vdd` and its voltage
provider operations need their own review. Static only; no build, test,
device operation, or flash.

## Source reconstruction update

Active kernel6 now implements the rate vote helpers with the observed status
return, and wires level acquisition/release into first prepare and last
unprepare. `clk_core_prepare` records the selected level in both committed and
pending fields after a successful vote; unprepare removes the committed vote
and clears both. The exact Image listings are retained in
`clk-core-prepare-unprepare-stock-disassembly-20261202.s`. This code has not
been compiled and still needs instruction-by-instruction review of all error
and runtime-PM branches.

## Active-tree provenance correction — 2026-12-14

Any “active kernel6” wording above refers to an intermediate historical source snapshot and is not the active target for this audit. The active reconstruction is `sources/linux-4.19.191-stock-reconstruction/drivers/clk/clk.c`, SHA-256 `a0ad9404dd6fcd1a3639f0f29bc3cd2f1b703ac1c3b65916b59961524f7d0c75` after the focused `clk_update_vdd()` Image correction. Do not use the historical `kernel6` path as the current source of truth.
