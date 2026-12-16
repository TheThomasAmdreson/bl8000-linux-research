# Clock-core registration Image/source review

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Comparison source: active `sources/linux-4.19.191-stock-reconstruction/drivers/clk/clk.c`.

## Evidence identity

Read-only Ghidra exports are associated with exact factory KALLSYMS:

| Function | Image address | Export SHA-256 |
|---|---:|---|
| `clk_register` | `0xffffff80086b3c48` | `6bbc820937809b4a57aa6ed6fa81deec8fe64f3a418359f35250854acb450280` |
| `clk_hw_register` | `0xffffff80086b4bb4` | `63f1bc0c4cca12f99ecdcea345c0e09e5c56f1840ec8fc2103eab00ccd4e2803` |
| `clk_set_parent` | `0xffffff80086b27ec` | `2f2aecc7e542ec6996c52436e4b213181dc5f961fd77b47d750cba60f9b40d03` |
| `clk_set_rate` | `0xffffff80086b1b7c` | `b93d78718934056f8d7311d34145685f6d8883f9eeaec23ca0dcff41f3c8a857` |
| `clk_core_set_rate_nolock` | `0xffffff80086b1ca4` | `400fe23fe84b7414943d1b4cec5ca785be62ef8a6cd68d42e393b397d96e247c` |
| `clk_core_set_parent_nolock` | `0xffffff80086b2920` | `7cc2ea9cb68a9c4d199469678f99105563c6e3cafbd114d867e6c9de529a4e48` |
| `clk_calc_new_rates` | `0xffffff80086b8660` | `86585fec3bbb5ba8a9f0c07532c326d058a32dae15d0f46b995c6c66e2bad084` |
| `clk_calc_subtree` | `0xffffff80086b96e4` | `046d59350f1dac8b07acaee13f4c2d3a2eebee87847115a0e5343f8192f70f27` |

All exports sit beside this report. Ghidra presents compiler-inlined
`__clk_core_init()` as part of `clk_register()`; the source identity is
established by control flow and active source correspondence, not by a
standalone Image symbol. Decompiled C types are incomplete, so the comparison
uses ARM64 instructions, constants, call targets and validated symbol names.

## Bounded registration comparison

`clk_register()` matches the active 4.19.191 source path in these observable
stages:

1. Allocate and zero a `clk_core` of `0x110` bytes and copy the name from
   `hw->init->name`.
2. Reject a missing `hw->init->ops`; attach device/runtime-PM/owner/hardware
   state, flags, parent count, rate limits and voltage/rate-max metadata;
   initialize the rate-change list and publish `hw->core`.
3. Allocate and copy the parent-name array, allocate resolved parent pointers,
   initialize the handle list, and create the initial `struct clk`. The Image
   body contains the expected unwind order for failures in these operations.
4. Execute inlined `__clk_core_init()` logic: prepare-lock and runtime-PM
   bracket; duplicate-name and `clk_ops` consistency checks; parent
   resolution and root/orphan insertion; optional `.init`; accuracy, phase,
   duty-cycle and rate initialization; initial enabled-state query; critical
   clock preparation/enable; hold-state processing; orphan reparenting and
   recalculation; reference initialization; runtime-PM release; and failure
   removal from the clock tree.
5. On success, register the clock for debugfs and return its handle. On
   failure, free the handle and allocated parent/name storage before
   returning an encoded error pointer.

The active source has a single `core->ops->init` callback at line 3373. This
was checked in the active tree; a donor tree containing another callback is
not factory evidence. `clk_hw_register()` is the expected wrapper: call
`clk_register()`, then apply `PTR_ERR_OR_ZERO`. Its Image `cmn x0,#0x1,LSL
#12` and conditional select implement the Linux encoded-error-pointer test.

This establishes generic CCF registration parity at bounded semantic scope.
It does not close the MT6877 USB clock supplier chain: individual provider
probes/callbacks, regmap setup and runtime resource success remain open. The
exported `clk_set_parent()` and `clk_set_rate()` bodies have wrapper-level
source parity. Both
Image bodies return success for a NULL clock, acquire the same global
prepare-lock helper, conditionally remove exclusive rate protection using
the clock handle's `exclusive_count`, invoke their matching core helper,
restore protection, unlock and return that helper's result. The parent wrapper
passes `parent->core` or NULL; the rate wrapper forwards the requested rate.
Each call graph matches the active source wrappers at lines 2325-2343 and
2659-2678. The Image helper call targets are `0xffffff80086b1ca4`
(`clk_core_set_rate_nolock`) and `0xffffff80086b2920`
(`clk_core_set_parent_nolock`), validated by KALLSYMS. The lock helper
addresses resolve to the prepare-lock/unlock implementation; owner recursion
and lock internals are not newly audited here.

This closes the public setter wrappers. At that point the inner helpers were
still open; bounded outer-flow comparison now follows below. PM behavior,
notifications, voltage-voting details and provider callbacks remain open.
Those areas and MT6877 provider probes, regmap setup and runtime resource
success remain open.

## Bounded comparison: core setter helpers

Exact KALLSYMS and the new read-only exports identify the two helper bodies;
both exports are retained beside this report. Compared with active `clk.c`,
the outer control flow of `clk_core_set_rate_nolock()` (source line 2230) is
consistent: round requested rate; no-op if it equals current rate; reject a
protected clock; increment nesting; calculate the affected top; acquire
runtime PM; send PRE notifications and ABORT on veto; apply the change; send
ABORT and vote safe voltage on hardware failure; update `req_rate` on
success; then balance nesting, VDD votes/cleanup and runtime PM on the
corresponding paths. Image also contains the active source's nested VDD vote
bookkeeping. Detailed semantics of those vote helpers and the callback-driven
rate-tree helpers are not closed by this wrapper comparison.

The outer control flow of `clk_core_set_parent_nolock()` (source line 2577)
also aligns: NULL/same-parent no-op; multi-parent `.set_parent` capability
check; `CLK_SET_PARENT_GATE`/prepared and rate-protection rejection; parent
index lookup and requested parent rate; runtime-PM acquire; speculative
PRE_RATE_CHANGE notifications with veto handling; parent switch; ABORT or
POST rate recalculation and accuracy update; runtime-PM release. Its larger
Image body also traverses cached/resolved parent entries and invokes the
parent/rate callbacks through indirect ops. Those callback implementations,
their exact field interpretation and every rollback/lock subpath still need
separate closure before claiming full helper parity.

`clk_calc_new_rates()` at Image `0xffffff80086b8660` was exported read-only
and compared to active source line 1917. Observed paths match boundary
acquisition, protected/determine/round callback choice, requested-rate and
best-parent propagation, min/max rejection, passthrough behavior under
`CLK_SET_RATE_PARENT`, parent-change gate check, parent-index lookup,
recursive parent-rate calculation and subtree update. The Image also walks
per-consumer handles and reduces their min/max bounds, corresponding to active
`clk_core_get_boundaries()`. Provider Fmax/VDD selection occurs in the called
`clk_calc_subtree()` path; its matching source reconstruction and historical
offset attribution are discussed below. Exact callback values for each
provider remain open. Raw export:
`clk-calc-new-rates-image-export-20261211.txt`, hash given above.

The exact `clk_calc_subtree()` export was compared with the current active
source at `clk.c` lines 1856-1910. The previously documented reconstruction
is present in the current tree: `new_rate` assignment, prepared-state gate,
`rate_max` ceiling selection with nearest-kHz comparison, mutex-protected
VDD-level vote and counter rollback on `clk_update_vdd()` failure, pending
vote tracking/list insertion, `new_parent`/`new_parent_index`/`new_child`
updates, then child recalc and recursive subtree walk with error propagation.
Image offsets and prior evidence for VDD class/core/list fields are detailed
in `clk-calc-subtree-review-20261202.md`; this new export is retained as
`clk-calc-subtree-image-export-20261211.txt`. This closes the reconstructed
subtree path at bounded semantic scope, including the stock-only VDD path
that the initial generic source lacked. Regulator implementation, exact
provider VDD tables, startup/handoff votes, full error-path parity and runtime
reachability remain open.

This is outer control-flow correspondence, not complete source equivalence.
The USB path can exercise these calls through MT6877 mux/factor ops, so their
ops implementations and caller values remain part of the open supplier audit.

## Resume point and restrictions

Next trace provider round/determine callbacks and the remaining parent-switch
descendants/MT6877 clock ops values, then continue
remaining USB/MTU3 supplier and loading-chain evidence,
exact #103 FDT/bootargs attribution, and LK watchdog path. The full
boot-loading audit is incomplete.
No build, config generation, test, phone operation or flash was performed.
