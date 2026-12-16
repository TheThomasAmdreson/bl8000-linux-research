# MTU3 USB supplier CCF prepare/enable chain — bounded review

Date: 2026-12-11  
Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Consumer entry

`ssusb_clks_enable()` in active `drivers/usb/mtu3/mtu3_plat.c` prepares and
enables these five handles in order: `sys_clk`, `ref_clk`, optional `mcu_clk`,
`dma_clk`, `host_clk`. For each handle it calls the public prepare API first,
then the public enable API. On prepare error it unwinds prior clocks in
reverse order; on enable error it first unprepares the current clock and then
unwinds prior clocks in reverse order. Factory Image function
`ssusb_clks_enable` at `0xffffff8008ca2880` has the same field offsets, call
order and rollback edges; see
`ssusb-clks-enable-image-source-review-20261211.md`.

## Generic CCF enable edge

The saved exact Image export `clk-enable-image-export-20261211.txt` identifies
the public wrapper at `0xffffff80086b10c0`; it enters the enable-lock protocol
and calls `clk_core_enable` at `0xffffff80086b72b0` with the original core.
The bounded `clk_core_enable` instruction path and current active
`drivers/clk/clk.c::clk_core_enable()` agree on the relevant transitions:

1. A NULL core succeeds. A non-NULL core with `prepare_count == 0` enters the
   unprepared-clock invariant path. Factory Image logs and executes `BRK
   #0x800`; active ARM64 4.19 source emits the same BRK through `WARN()` and
   records it as `BUGFLAG_WARNING`. `arch/arm64/kernel/traps.c::bug_handler()`
   skips a recognized warning BRK and resumes after it. The C expression then
   returns `-ESHUTDOWN`, unless `panic_on_warn` caused `kernel/panic.c::__warn()`
   to panic first. Thus the Image trap is expected WARN machinery, not by
   itself a source mismatch. The exact #103 runtime `panic_on_warn` value is
   not known because the final LK bootargs were not captured.
2. With `enable_count == 0`, enable the parent recursively first. A parent
   error returns without attempting this core's callback.
3. Call this core's optional `.enable` op, then the completion trace hook.
   If the callback fails, disable the already-enabled parent and return that
   callback error. Otherwise increment this core's enable count.
4. A nonzero enable count skips the callback/parent recursion and increments
   only the reference count.

This is the generic rollback that surrounds the MT6877 callbacks: the
consumer-level rollback in `ssusb_clks_enable()` then disables/unprepares
previously completed handles. The factory export includes tracing/RCU and
lock-owner details not expanded here; this review only closes the supplier
call/return semantics above, not every synchronization primitive's parity.

## Prepare phase and selected USB core metadata

The paired factory Image `clk_core_prepare` is at
`0xffffff80086b6bdc`; the active 4.19 source follows the same parent-first
prepare order, optional provider `.prepare`, and parent rollback on callback
failure. `clk_core_prepare()` checks `rpm_enabled` before runtime-PM calls,
and the selected supplier cores are registered with `dev == NULL`, hence
`rpm_enabled == false`. Their `vdd_class` is also NULL, making
`clk_vote_rate_vdd()` a no-op success. Therefore the selected supplier prepare
path does not take runtime-PM or rate-vote error branches. For `ref_ck`,
parent preparation reaches the fixed 26-MHz root, then the `usbpll` prepare
callback performs power/isolation/enable writes; its enable callback is
absent. For gate and mux cores the prepare stage is framework bookkeeping;
their hardware operations occur in enable. This conclusion composes the
registration, VDD and PLL reports and remains limited to the exact selected
factory descriptors; it proves no runtime probe or register state.

## USB callback composition

- `sys_ck` and `host_ck` are IFRAO gates 36 and 51. Their gate enable callback
  writes the clear register; if the parent mux has not already been enabled,
  parent recursion reaches the corresponding USB/XHCI top mux and its
  set/clear gate callback first. The exact IFRAO descriptors and callbacks
  are in `mt6877-ifrao-usb-gate-callbacks-image-source-review-20261211.md`;
  mux data and callbacks are in
  `mt6877-usb-mux-image-source-review-20261211.md`.
- `dma_ck` is IFRAO gate 45; its enable callback writes the clear register
  after recursively enabling its parent. The full upstream runtime parent
  register state is not established by this static chain.
- `ref_ck` is APMIXED `usbpll` ID 12. Its hardware power/enable sequence is
  performed in the PLL `.prepare` callback; its `.enable` slot is absent, so
  the enable phase contributes only CCF reference counting. See
  `mt6877-pll-ops-image-source-review-20261211.md`.
- The selected factory USB supplier registrations pass NULL device pointers;
  CCF therefore marks those cores as not runtime-PM-enabled. Their selected
  descriptors also have no VDD class, so the first-prepare voltage vote is a
  no-op. See `usb-clock-ccf-runtime-pm-registration-crosscheck-20261211.md`
  and `usb-clock-ccf-vdd-path-crosscheck-20261211.md`.

## Limits / open items

This connects the consumer helper, generic CCF enable recursion and selected
USB gate/PLL callback families at bounded source/Image scope. The warning
trap's static source semantics are reconciled. The retained #103 pstore
command line contains no `panic_on_warn` parameter; the `panic_on_warn`
integer is BSS-zero by default, and this driver initcall precedes userspace
sysctl access, so the experimental #103 run had no enabled panic-on-warning
setting at this stage. This does not establish the factory boot's exact LK
bootargs. It does not
prove that the factory TOP/IFRAO/APMIXED mappings and providers successfully
registered for #103, which mux parents/register values were live, whether
each runtime callback ran, or the exact final LK FDT. Provider-slot state,
parent rate/state, exact #103 handoff and generated-object parity remain open.
The reconstruction is not built or tested; no device, boot or flash action
was performed.

## Source identity

Active source SHA-256: `drivers/clk/clk.c`
`984476566ec133fb7aac3ace37609a4a9bcb1530d1763fd9fc687d0703c1d5bb`,
`drivers/clk/mediatek/clk-gate.c`
`c4f7cb871fe9808724ea07422fd45f59e380d3f4b1aade5feb11adc784e9e303`,
`drivers/clk/mediatek/clk-mux.c`
`43418d95fcfb466080f8aad85e732dd6024824c3261b8f00bcb48f1dc414367c`, and
`drivers/usb/mtu3/mtu3_plat.c`
`956944f0b1b1b9f8b65ac09a9becb38cf69ceba2dbaa69498ccfd200dfce3953`.

Warning/init-order evidence hashes: retained #103 pstore
`2713b07868b5bcd3042c384bf029d31e68d14f1818113908dce19b54f321f2cd`,
`init/main.c` `a495024bbd4499b3a21ce1dab4adb37ea03d555b74d38b1d493e36c62800af80`,
`arch/arm64/kernel/traps.c`
`c408d0c700fb0f26339d5fbf783c9253c04d172a720ea9d0052a16b25bd72cf3`, and
`kernel/panic.c`
`19f5395232817dac1e343fad1710b9d0fbf170a70ebc55ca7411ca1310e68da1`.
The pstore's full `Kernel command line:` record is at line 43; it contains no
`panic_on_warn=` token. `mtu3_plat.c:689` uses `module_platform_driver()`, whose
built-in init runs through `do_initcalls()` from `kernel_init_freeable()`;
this precedes `run_init_process()` and any userspace sysctl write.
