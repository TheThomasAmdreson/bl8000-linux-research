# USB clock CCF runtime-PM registration cross-check — 2026-12-11

## Question and scope

Does the factory MT6877 USB clock supplier registration attach a `struct
device` to its CCF cores and enable CCF runtime-PM bracketing? This is a static
composition of factory Image call-site evidence and active reconstructed CCF
source. It is not proof of provider probe success, successful USB clock use,
or the exact #103 handoff FDT.

## Factory Image evidence

Raw AArch64 disassembly is retained in
`clock-evidence/clock-code.s` (SHA-256
`84ae117e856c9022d2bd7425b9ad723ebda5d9ad85ae8c43dd405955fc694f8f`).

- The MT6877 fixed-factor table loop prepares arguments at `0x63e828`–
  `0x63e838`: descriptor arguments are loaded into `x1`, `x2`, `w4`, `w5`,
  `w3` is set to 4, and `x0` is explicitly zeroed (`mov x0, xzr`) immediately
  before the call to factory `clk_hw_register_fixed_factor` at `0x63b300`.
  The caller then stores/handles the returned clock as its onecell result.
- The MT6877 composite helper at `0x63e9a8` assembles mux/gate/divider hw and
  ops. At `0x63eb38`–`0x63eb5c`, it prepares the composite registration tuple,
  explicitly zeros `x0`, and calls factory `clk_register_composite` at
  `0x63d344`. Its table loop calls the helper at `0x63ec20` / `0x63ec60`.
- Existing bounded Image reviews independently show NULL `dev` at the
  `clk_register()` call sites for MTK PLLs (`mt6877-pll-ops-image-source-
  review-20261211.md`), IFRAO gates and muxes
  (`mt6877-clock-init-and-usb-supplier-audit-20261201.md`), and the fixed
  `clk26m` root (`of-fixed-clk-setup-image-source-review-20261211.md`).
- The selected factory registrations initialize the vendor VDD extension
  fields as NULL/NULL/0, as detailed in
  `clk-vdd-provider-source-gap-20261202.md`.
- The factory `clk_register` body itself is retained as
  `clk-register-rpm-enabled-stock-disassembly-20261202.s`. It allocates and
  zeroes the `0x110`-byte core, saves input `dev` in `x22`, and branches on
  `x22 == 0` at `0x633cc0`. The NULL branch stores zero to `core+0x20` at
  `0x633d00`; the only observed store of 1 to `core+0x79` is at `0x633cd4`
  after non-NULL device/runtime-PM enabled-bit checks. Therefore the factory
  Image itself leaves `rpm_enabled` zero for a NULL-device registration. The
  structure field is observed at `clk_core+0x79` in this registration path
  and the consumer/core exports. This retained listing has SHA-256
  `74083ead7c4415f08490a8ececda817381d359e8bef0787bc37e4b0b6efe37b9`.

The constructor boundaries and the fixed-factor/composite generic helper
behavior are separately reviewed in that VDD source-gap report. The USB
supplier map is in `usb-clock-ccf-vdd-path-crosscheck-20261211.md`.

## CCF consequence in reconstructed source

The active `drivers/clk/clk.c` has SHA-256
`984476566ec133fb7aac3ace37609a4a9bcb1530d1763fd9fc687d0703c1d5bb`.
`clk_register(struct device *dev, struct clk_hw *hw)` assigns
`core->dev = dev` and `core->rpm_enabled = dev && pm_runtime_enabled(dev)`
at lines 3553–3554. Its `clk_hw_register(dev, hw)` wrapper forwards the same
`dev` to `clk_register()` at lines 3637–3639. Thus the Image's explicit NULL
arguments for these selected constructors yield a NULL core device and
`rpm_enabled == false` for those registered clocks. Their CCF runtime-PM
get/put brackets are consequently skipped by the active source guards at
`clk.c` lines 124 and 137.

This conclusion is independently established in the factory Image: the
zero-initialized core takes the NULL-device branch and does not execute the
only `rpm_enabled = 1` store. The active source is a consistency check, not
the sole authority for the factory behavior.

Combined with the supplier mapping in the VDD-path report, this applies to
MTU3's IFRAO gates (`sys_ck` ID 36, `dma_ck` ID 45, `host_ck` ID 51),
`usbpll` (`ref_ck`, APMIXED ID 12), and the selected MT6877 fixed-factor and
mux/composite parents. The fixed `clk26m` root is separately registered with
NULL device and uses fixed-rate ops without prepare/enable callbacks.

## What this closes and what remains open

This closes the *CCF runtime-PM bracketing question for the selected factory
USB supplier clock cores*: they are registered without a device, so the CCF
`rpm_enabled` flag is false. It also confirms that USB CCF prepare does not
enter the selected suppliers' VDD-vote branch because their VDD class pointer
is NULL.

It does not close recursive CCF prepare/enable counts, USBPLL-specific
`ops->prepare`, IFRAO gate `ops->enable`, clock parent/register state, provider
probe/resource/onecell validity, the #103 runtime provider list or final LK
FDT, nor LK watchdog/reset attribution. The broader loading audit remains
open. No build, test, config generation, device, boot, or flash operation was
performed.
