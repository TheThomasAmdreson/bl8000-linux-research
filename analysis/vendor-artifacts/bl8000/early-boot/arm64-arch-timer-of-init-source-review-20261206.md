# ARM64 architected timer early-init review — 2026-12-06

## Factory Image identity and interface

Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`,
SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The exact KALLSYMS inventory identifies
`arch_timer_of_init$81706d81114cf1ccb7eb42c2758e0d10` at Image offset
`0x01c00d74` / VA `0xffffff8009c80d74`, with CFI thunk at
`0xffffff800925ddf4`. The saved raw listing is
`arch-timer-of-init.s`; the bounded function begins at `0x1c00d74` and its
control-flow paths converge on the shared return tail before the next function
prologue at `0x1c00ed0`. AArch64 argument x0 is the timer `device_node *np`.

## Image-to-source control-flow map

The active candidate is
`sources/linux-4.19.191-stock-reconstruction/drivers/clocksource/arm_arch_timer.c::arch_timer_of_init()`
(source lines 1258–1310). Comparing the Image sequence at `0x1c00d74..0x1c00ecc`
with that function and its local helpers confirms this order:

1. If `ARCH_TIMER_TYPE_CP15` is already set, emit the multiple-node warning
   and return 0; otherwise set the bit.
2. Call `irq_of_parse_and_map(np, i)` for timer interrupt indices 0 through 3
   and store each result in the four PPI slots; copy the virtual PPI into the
   KVM info.
3. Read `CNTFRQ_EL0`, configure the counter rate from this frequency and the
   node, derive `arch_timer_c3stop` from `always-on`, and run the global
   workaround check.
4. Choose the active PPI based on current EL / hyp availability and the
   available virtual PPI. Reject a zero IRQ with `-EINVAL`.
5. Read `arm,no-tick-in-suspend`, call `arch_timer_register()`, return its
   error if nonzero, return 0 when OF probing is deferred, otherwise call
   `arch_timer_common_init()`.

The generated Image contains the same duplicate-node branch, four-entry
mapping loop, counter-frequency read, property-check sequence, PPI selection
and nonzero guard, then register/probe/common-init tail as the active source.
No semantic control-flow discrepancy was identified in this bounded callback.
This is a source-semantic match, not a byte-for-byte object comparison.

## Same-run DT and runtime evidence

In `diagnostics/alpine-stock-20261125/live.dtb`, the final timer node has
`compatible = "arm,armv8-timer"`, `clock-frequency = 0x00c65d40` (13 MHz), and
four PPI tuples: `<1,13,4>`, `<1,14,4>`, `<1,11,4>`, and `<1,10,4>`. The
factory config selects `CONFIG_ARM_ARCH_TIMER=y`, `CONFIG_ARM_GIC_V3=y`, and
`CONFIG_HIGH_RES_TIMERS=y`.

The paired same-run `interrupts.txt` reports the GICv3 `arch_timer` interrupt
on all eight CPUs with nonzero counts (CPU0–CPU7: 3427, 3203, 3196, 3277,
3070, 3089, 3755, 3752). A separate GICv3 IRQ is listed as
`sys_timer@10017000`; it must not be mistaken for the architected timer.
This is direct evidence that the delivered DT, GIC interrupt plumbing, and
architected-timer IRQ path were operational in that factory-kernel test run.

## Limits

This closes only the ARM architected-timer OF callback's bounded source flow
and its operation in the 2026-11-25 factory-kernel run. It does not establish
that the same final DT or timer IRQ selection was delivered in #103, prove
GICv3 source/object parity, or prove that the entire reconstructed Image has
matching compiler output. No source was modified; no build, test, reboot, or
flash was performed.
