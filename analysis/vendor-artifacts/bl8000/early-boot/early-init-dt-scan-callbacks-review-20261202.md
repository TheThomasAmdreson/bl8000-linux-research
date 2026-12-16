# ARM64 early FDT scan callbacks: stock Image/source review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact bounded raw Image listing (file offsets and stock KALLSYMS map):
  `early-init-dt-scan-callbacks-stock-disassembly-20261202.s`.
- Stock config capture: `diagnostics/android-stock-boot-20261130/kernel-config.txt`.
- Reconstruction source: `sources/linux-4.19.191-stock-reconstruction/drivers/of/fdt.c`
  (SHA-256 `5dbecb0a36166d109b28aef8cfb0e0b735f7e5d8900f4239ce8fc7800ebea635`).

## Recovered ABI and behavior

All three scan callbacks use the OF flat-tree callback ABI
`(node_offset, uname, depth, data)` in `x0..x3`.

- `early_init_dt_scan_root` (`0xffffff8009c82540`) returns 0 unless `depth==0`.
  On the root it initializes both global cell counts from the arm64 defaults
  (1 address cell, 1 size cell), reads `#size-cells` then `#address-cells`
  when present, byte-swaps the FDT values, stores them, and returns 1 to stop
  this scan at the root. This matches the candidate in `fdt.c`.
- `dt_mem_next_cell` (`0xffffff8009c8262c`) advances `*cellp` by `s` 32-bit
  cells and folds each big-endian cell into a 64-bit result. With zero cells
  it returns zero and leaves the pointer unchanged. The Image loop and
  `drivers/of/fdt.c` source agree.
- `early_init_dt_scan_memory` (`0xffffff8009c82668`) first requires
  `device_type == "memory"`. It prefers `linux,usable-memory` over `reg`,
  ignores nodes with neither, and walks only complete tuples according to the
  root cell counts. Each tuple is decoded base then size; zero-size ranges are
  skipped. Nonzero ranges call `early_init_dt_add_memory_arch`. Presence of
  `hotpluggable` additionally calls `early_init_dt_mark_hotplug_memory_arch`,
  logging a warning on failure. It returns 0 to continue the scan. The
  reconstruction source has the same ordering and branches.
- `early_init_dt_scan_chosen` (`0xffffff8009c8291c`) accepts only depth 1,
  non-NULL callback data, and names `chosen` or `chosen@0`. It calls
  `early_init_dt_check_for_initrd` before reading `bootargs`; a nonempty
  property is copied with `strlcpy` bounded by `min(length, COMMAND_LINE_SIZE)`.
  Image control flow matches the reconstruction source. The initrd helper's
  decode/store behavior is reviewed separately in
  `early-init-dt-initrd-check-review-20261202.md`.

The exact captured stock config sets `CONFIG_CMDLINE_FROM_BOOTLOADER=y` and
the built-in default string
`console=tty0 console=ttyMT3,921600n1 root=/dev/ram vmalloc=496M slub_max_order=0 slub_debug=O `.
It does not set `CONFIG_CMDLINE_FORCE` or `CONFIG_CMDLINE_EXTEND`. Therefore
the source's ordinary `CONFIG_CMDLINE` branch preserves a nonempty FDT
`bootargs`; it uses the built-in string only when the command-line buffer is
still empty. The default does not unconditionally overwrite LK's bootargs.

## Ordinary factory-boot runtime cross-check

The same retained 2026-11-30 stock capture has a live `/proc/cmdline` in
`diagnostics/android-stock-boot-20261130/cmdline.txt`. It begins
`console=tty0 console=ttyS0,921600n1 root=/dev/ram` and includes
`vmalloc=400M`, `swiotlb=noforce`, LK/Android boot properties, and
`mtk_printk_ctrl.disable_uart=1`. This differs materially from the captured
built-in default (`ttyMT3`, `vmalloc=496M`, `slub_max_order=0`, and
`slub_debug=O`), while the config has neither FORCE nor EXTEND. The LK capture
also logs `g_cmdline size: 1231` and the assembled `cmdline` at
`pl_lk.txt:3149-3159`. This runtime cross-check supports the static conclusion
that the factory boot consumed the bootloader-provided command line through
the FDT `/chosen/bootargs` path; it does not recover the complete final FDT
or prove those bytes were supplied in attempt #103. Captured pstore timing
also bounds UART console availability, so later log output must not be
mistaken for an early-console trace:
`console [ttyS0] disabled` at 0.523017 s, the `11002000.serial` UART
registered at 0.543238 s, and `console [ttyS0] enabled` at 0.545892 s.

Capture SHA-256: `cmdline.txt`
`f23691d3982d449d01184ec8ae046d1547b3691ab89a84061c20d6d21bc63701`;
`pl_lk.txt`
`c107290c702557da73778609480a4cf3ed74af09737b997330fd702960e10ee2`;
`pstore.txt` `e97b71506f3c612237afb77c11810663530bfc58a59d20ee21e708330df3045e`.

## Audit boundary

This closes the bounded callback/cell-decoder source-flow for root cell
selection, memory-node admission, and chosen bootargs/initrd handling in the
reviewed exact Image. The actual property values and memory tuples supplied
to attempt #103 still depend on the unrecovered final LK FDT; no #103 address,
bootargs, or memory map is inferred here. Transitive helper internals beyond
the calls listed above remain covered only where separate reviews exist. No
build, test, boot, flash, or device operation was performed.
