# USB #103 clock-provider runtime cross-check

Date: 2026-12-11. This report separates the reconstructed #103 runtime from
the factory Image callback audit. It does not claim #103 was built from the
current stock-reconstruction tree.

## Retained runtime evidence

`diagnostics/pstore-after-independent-boot.txt` is a full retained ramoops
console, not the truncated live ACM capture. SHA-256:
`2713b07868b5bcd3042c384bf029d31e68d14f1818113908dce19b54f321f2cd`.
It identifies `4.19.191-bl8000-usb103-force-vbus #103` at uptime 0, records the
kernel command line, and shows:

| Time | Runtime record | What it establishes |
|---:|---|---|
| 0.021292 | `calling mt6877_usb_clock_init` | Candidate USB clock platform driver initcall ran. |
| 0.021305 | initcall returned 0 | Driver registration returned success. |
| 0.023057 | `probe of 10000000.syscon returned 1` | The topckgen-address device probe bound successfully. |
| 0.023201 | `probe of 10001000.syscon returned 1` | The infracfg-address device probe bound successfully. |
| 0.025681 | `mt6877-usb-clocks 1000c000.syscon: USB clock subset, dram_type=8, LK rates preserved` | The candidate APMIXED/PLL provider reached its post-registration log. |
| 0.025701 | `probe of 1000c000.syscon returned 1` | The provider probe completed successfully. |
| 0.734927 | MTU3 reports xHCI platform device registration success | Later USB host/controller setup progressed. |
| 2.201799 | ConfigFS gadget reaches high-speed configuration | The #103 USB2 gadget path completed enumeration. |

The full pstore begins at 0.000 s; only `usb103-acm-live-capture.txt` begins at
0.688 s. This corrects the earlier note that described the retained capture as
starting after provider initcalls. The pstore command line is the kernel's
observed input, but its exact construction by LK/boot-image/DT `/chosen` is
still unknown; preserve its raw line in the pstore rather than normalizing the
duplicated ramoops arguments or trailing token.

For quick comparison, that observed line contains `console=tty0`,
`console=ttyS0,921600n1`, `root=/dev/ram`, `init=/init`, `vmalloc=400M`,
`swiotlb=noforce`, `initcall_debug=1`, Android boot-device metadata,
`androidboot.slot_suffix=_a`, and `androidboot.slot=a`. It repeats the
`ramoops.mem_address`, `ramoops.mem_size`, `ramoops.pmsg_size`, and
`ramoops.console_size` arguments; the printed line ends with an additional
`a` token. This is #103 runtime command-line evidence, not proof of the
factory command line or the LK writer/path that assembled it.

## Source and probe-path cross-check

The retained #103 build script names
`sources/linux-4.19.191-kernel70-usb` as its source tree and enables
`COMMON_CLK_MT6877_USB=y`. The current source file
`drivers/clk/mediatek/clk-mt6877-usb.c` has SHA-256
`1146e965bdbd5f444c3dffbed0e53310aae7807121fe3b47c495c091c0281ebe`; its
`mt6877_usb_clock_probe()` matches `mediatek,mt6877-topckgen`,
`mediatek,mt6877-infracfg_ao`, and `mediatek,mt6877-apmixedsys`. It registers
factors and top muxes for TOP, gates 36/45/51 plus ancillary gates for IFRAO,
and three PLL clocks for APMIXED. Each path returns an error on an individual
`devm_clk_register()` failure or provider-add failure; only successful paths
reach provider publication and driver-core probe success. The candidate gate
callbacks directly use `writel()`; they are not the factory
`mtk_clk_gate_ops_setclr` callbacks reviewed in
`mt6877-ifrao-usb-gate-callbacks-image-source-review-20261211.md`.

The pstore's three probe addresses agree with the corresponding TOP,
IFRAO and APMIXED regions in the authenticated factory DT inventory; the
`1000c000` message directly names the custom driver. This is strong
cross-evidence that the #103 USB-subset provider probes completed and the
candidate's provider-registration functions returned success. Given that
source's fail-fast registration loop, successful TOP/IFRAO probes imply its
listed mux/factor/gate clock objects were registered for those probes. It is
not a byte-for-byte proof of the flashed #103 binary: the recorded flashed
boot-image hash is `ec21899ae9b148ab6a5f365d941ba94d8353db0f90f1f43354d12a419696e4bb`,
while the only retained rebuilt image has a different hash, and no flashed
copy was found. The exact final LK FDT for #103 is also not retained.

## Audit consequence and limits

This closes a useful historical runtime slice for the *#103 custom USB clock
subset*: driver initcall and the TOP/IFRAO/APMIXED probe sequence succeeded;
that subset was sufficient to get through later MTU3/xHCI and high-speed ACM
operation. It does not validate the full reconstructed factory clock driver,
its exact CCF ancestry/rates, factory gate callbacks, or every MTU3 consumer
handle on the #103 FDT. It does not identify which final FDT/bootargs LK handed
to #103, prove the exact flashed source/binary, or attribute its later reset.
Factory Image/config/DT remain authoritative for the target reconstruction.
No build, test, config generation, phone operation, boot, or flash was done.
