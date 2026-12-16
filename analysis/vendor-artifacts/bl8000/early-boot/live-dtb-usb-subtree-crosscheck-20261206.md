# Successful-run live DTB vs LK base+overlay: USB subtree cross-check — 2026-12-06

## Scope and artifact provenance

This compares the final live DTB captured on 2026-11-25 in
`diagnostics/alpine-stock-20261125/live.dtb` with the retained LK base DTB plus
overlay-0 candidate
`analysis/vendor-artifacts/bl8000/lk-main-dtb-overlay0-20261130.fdt`.
The capture README identifies the booted image as
`build/usb-probe-powerkey/bl8000-usb-probe.img`, SHA-256
`3d97c3a2df2c73372937d7450826c026dc87fc8d852148991f785abc594cf8fd`; this
image used the factory Linux 4.19.191+ kernel and DTB with an external Alpine
initramfs. The LK log records overlay index 0, successful AVB, reservation of
`dtb_kernel_addr_mb` at `0x47c80000` for `0x80000` bytes, kernel at
`0x40080000`, ramdisk at `0x51100000`, and the K64 jump. The live DTB SHA-256
is `335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231`;
the retained merged candidate SHA-256 is
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.

## Reproducible comparison

Both DTBs were rendered with `dtc -s -I dtb -O dts` and the complete named
subtrees were compared as normalized text. The `u3phy: usb-phy0@11e40000`
subtree is byte-for-byte identical in those normalized dumps (SHA-256
`e1cadf899a05409f69ef1bdc7ece46d0d4b9b1214c14ac45c62a55edc5a3436e`). The
`ssusb: usb0@11201000` subtree is also identical
(`2c9aa9e7b181e6f974c5237add24bb93fe944f454c6b6913bb366344a7f07d0f`). This
covers the MTU3 controller's compatible, MMIO ranges, interrupts, clocks,
OTG mode, PHY phandles, host child, and both T-PHY child nodes and their
calibration properties.

## Interpretation and limits

For this successful test boot, the static USB controller and PHY description
used by the kernel matches the retained base+overlay candidate exactly after
normalizing the DT representation. This is strong evidence for those USB
nodes and their overlay-0 provenance; it removes the need to infer their
values from Xiaomi sources.

The whole live DTB is **not** identical to the candidate. LK/runtime additions
and mutations include `/chosen` bootargs, initrd addresses, boot tags, device
and memory metadata, and the memory `reg` (live `0x00 0x40000000 0x03 0x00`,
candidate `0x00 0x40000000 0x00 0x3e605000`). With two address and size cells,
the live extent is base `0x40000000`, size `0x300000000` (12 GiB), ending at
`0x340000000`; the candidate size is only `0x3e605000` (about 998 MiB). Thus
the candidate is not the final Linux input and cannot replace a live capture.
The paired LK log and live DT additionally match all 32 fixed
`/reserved-memory/reg` ranges; see
`lk-final-mblock-reserved-memory-dtb-crosscheck-20261206.md`. The 2026-11-25
run uses a test ramdisk and test boot image, so its `/chosen` contents are not
the ordinary Android stock values. This cross-check does not capture ARM `x0`
directly and does not identify the exact FDT bytes used in experiment #103.

No kernel source, Ghidra database, device state, or boot image was modified;
no build, test, reboot, or flash was performed.
