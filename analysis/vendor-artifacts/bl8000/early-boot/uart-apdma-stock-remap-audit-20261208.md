# UART APDMA stock-config remap audit — 2026-12-08

## Compared artifacts

The stock runtime config is `build/stock-config-audit/.config`; the active
candidate config is the resolved
`/tmp/bl8000-audit-config-20261208/.config`. The stock config selects
`DMADEVICES=y`, `SERIAL_8250_DMA=y`, `DMA_VIRTUAL_CHANNELS=y`, and
`MTK_UART_APDMA=y`. The current active resolution has `DMADEVICES` unset and
does not contain `MTK_UART_APDMA`; as a result it also has no active
`SERIAL_8250_DMA` or `DMA_VIRTUAL_CHANNELS`. The row-level stock-name gap is in
`stock-config-kconfig-remap-current-20261208.tsv`.

The factory Image symbol inventory contains `mtk_uart_apdma_probe`,
`mtk_uart_apdma_remove`, DMA callbacks and the initcall descriptor
`__initcall_83_665_mtk_uart_apdma_driver_init6` (Image offset `0x01cb8cf0`).
The independent stock UART review
`stock-mtk8250-dma-probe-review-20261201.md` establishes that factory
`mtk8250_probe` reads `dma-names`, initializes the UART DMA descriptor when
exactly two names exist, and attaches it before registering the port. The
captured stock DT has `dmas`/`dma-names = "tx", "rx"` on UART nodes
`serial@11002000` and `serial@11003000`.

## Boot/log impact boundary

This is a stock-source/config parity gap. The reviewed factory
`mtk8250_startup` explicitly clears the per-port DMA pointer when the UART line
is the selected console. Thus the `ttyS0` printk console path itself does not
depend on APDMA channel allocation; the current omission does not, on the
available static evidence, block kernel entry or polled console output. It
does remove the stock DMA receive/transmit path from other 8250 ports and
changes the stock DMA configuration branch. Do not treat enabled generic DMA
as proof APDMA is restored: the active primary tree lacks the BL8000-reviewed
APDMA implementation and its Kconfig/Kbuild entries. The Xiaomi worktree is
not an authority/source for this target and was not copied.

## Disposition

Classified as a real stock parity/source-closure gap but not currently a
boot-to-printk blocker. Before claiming full UART parity, recover and compare
the Image APDMA probe, channel operations, initcall/provider registration and
Kconfig/Kbuild path; check the UART DMA request/defer/fallback behavior against
the factory DT. The full kernel boot audit remains open. No source was changed;
no build, test, boot, reboot, flash, or device operation was performed.
