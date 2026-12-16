# `clk_set_rate` vendor Image review (partial)

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Raw listing: `clk-set-rate-stock-disassembly-20261202.s`

## Identity and ABI

KALLSYMS identifies `clk_set_rate` at `0xffffff80086b1b7c`. The listing begins
at its Image offset `0x631b7c` (Image VA base `0xffffff8008080000`). The
wrapper takes `x0=struct clk *`, `x1=unsigned long rate`, acquires
`prepare_lock`, handles exclusive protection, calls the internal rate-change
path, releases the lock, and returns the status in `w0`. The disassembly spans
the wrapper plus inlined/local bodies; do not treat the full listing as one
source-level function.

## Confirmed transaction flow

The internal path first rejects a NULL core as success, temporarily marks a
prepared clock when needed, computes rate boundaries and rounds the request,
then asks `clk_calc_new_rates` (Image VA `0xffffff80086e8660`) to construct the
pending tree. If there is no pending top clock it returns `-EINVAL`. For a
changed tree, it takes a runtime-PM reference only when `rpm_enabled` at
`core+0x79` is set, and calls the PRE-rate notifier path. A notifier veto
triggers ABORT notifications and returns `-EBUSY`. The actual hardware/tree
change is delegated to `clk_change_rate` (Image VA `0xffffff80086e8c94`).
On success, requested rate is committed at `core+0x50` (`req_rate` in the
active layout); runtime-PM is released on the common return path.

These stages align conceptually with `clk_core_set_rate_nolock()` and
`clk_set_rate()` in the reconstruction. The VDD bookkeeping was first
reconstructed in the separate `kernel6` copy and has now been ported into the
primary `stock-reconstruction` tree for continued Image review.

## Factory VDD transaction list

The global `clk_rate_change_list` is at `0xffffff8009e056f0`. Each participating
clock embeds a list node at `core+0xf0`; the associated VDD class pointer is at
`core+0xe0`. The signed level at `node-8` (`core+0xe8`) is committed
`vdd_class_vote`; the signed level at `node-4` (`core+0xec`) is pending
`new_vdd_class_vote`. This mapping is corroborated by the Xiaomi `clk_core`
layout and by the Image's transfer/rollback operations.

On a pre-change failure, the path unvotes the pending level at `node-4`, then
restores `new_vdd_class_vote` from the committed level at `node-8`. It cleans
the node from the transaction list when the outermost rate-change call
unwinds.

If hardware rate change fails, the Image first emits ABORT rate-change
notifications (event 4), then walks the transaction list. A safety pass
compares old (`node-8`) and pending (`node-4`) levels; where old is higher, it
restores a vote for the old level and removes the lower pending vote. This
ordering follows the retained `631f20..632164` listing and is mirrored by the
current source; the rollback notifications therefore precede the safe-vote
pass.

After a successful rate change (and after nested `clk_set_rate` calls have
completed), the path unvotes the committed old level at `node-8`: it checks
against class level count `+0x30`,
locks the class mutex at `+0x40`, decrements the counter array at `+0x28`,
calls `clk_update_vdd` (`0xffffff80086b05f0`), and restores the counter if the
update fails. A zero counter enters the stock BUG path. This loop is skipped
when the global nesting counter at `0xffffff800a184c7c` is nonzero. Once the
outermost call completes, cleanup commits `new_vdd_class_vote` into
`vdd_class_vote` and removes the list node. An unvote error is accumulated in
the return status while cleanup proceeds.

The implementation exposes class layout already found in the helper review:
counter array `class+0x28`, level count `+0x30`, mutex `+0x40`. This confirms
that VDD changes are transactional and reference-counted across a rate change;
it is not safe to implement this as a simple voltage set around `.set_rate`.
The phases correspond to Xiaomi comparison-source helpers
`clk_unvote_new_rate_vdd`, `clk_vote_safe_vdd`, `clk_unvote_old_rate_vdd`,
and `clk_cleanup_vdd_votes`; this corroborates names but does not replace
BL8000 Image evidence.

## Parity gap and remaining audit

The initial active 4.19.191 source lacked the list, VDD fields, and rollback
passes. Those pieces are now present in the primary tree, including rate-vote
helpers, regulator update/unwind, subtree votes, and outermost transaction
cleanup. The source remains uncompiled and not yet fully audited against each
Image branch. BL8000 provider initializers, startup/handoff vote sources, and
full call-site coverage remain open. No build, test, device action, or flash
was performed.
