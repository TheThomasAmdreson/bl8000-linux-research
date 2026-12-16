# GICv3 successful factory-kernel run cross-check — 2026-12-06

## Runtime artifact identity

Use the 2026-11-25 capture only: `diagnostics/alpine-stock-20261125/README.md`
identifies the booted image as
`build/usb-probe-powerkey/bl8000-usb-probe.img` (SHA-256
`3d97c3a2df2c73372937d7450826c026dc87fc8d852148991f785abc594cf8fd`), with
factory Linux 4.19.191+ and factory DTB plus an external Alpine initramfs.
The paired final `live.dtb` SHA-256 is
`335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231` and the
paired interrupt snapshot is
`diagnostics/alpine-stock-20261125/interrupts.txt` (SHA-256
`a952aa1d9b0be5a0e845793e9d6543f05f1cd94a3080d55e3acece5805d734a5`).

## FDT and IRQ observations

The final live tree's `interrupt-controller` node declares
`compatible = "arm,gic-v3"`, distributor range `0x0c000000/0x40000`,
redistributor range `0x0c040000/0x200000`, and one redistributor region. The
same run's `/proc/interrupts` snapshot has a GICv3 domain and nonzero
`arch_timer` interrupt counts on all eight CPUs: 3427, 3203, 3196, 3277, 3070,
3089, 3755, and 3752. The same domain also backs observed SoC interrupt rows;
for example, the MTU3 interrupt is Linux IRQ 196 / GIC INTID 160 in the capture
README. A separate GICv3 IRQ 309 is `sys_timer@10017000`, not the ARM
architected timer. Factory config selects `ARM_GIC`, `ARM_GIC_V3`,
`ARM_GIC_V3_ITS`, and `ARM_ARCH_TIMER`.

## Assessment

This establishes that the GIC interrupt domain was operational in this
specific factory-kernel test run: the timer PPIs and SoC interrupts were
delivered and counted. Together with the source/argument map for Image
`gic_of_init` in `analysis/vendor-artifacts/bl8000/reconstruction-notes.md`,
it closes the previously open successful-run GIC runtime attribution for
2026-11-25. This is runtime behavior evidence, not proof of byte-identical
GIC object code, not a register trace of the `gic_of_init` callback, and not
evidence for the separate #119 GIC/I2C panic or attempt #103.

No source or device state was changed; no build, test, reboot, or flash was
performed.
