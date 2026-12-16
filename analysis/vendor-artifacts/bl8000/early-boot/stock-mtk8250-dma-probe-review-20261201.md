# Stock MTK8250 probe: DMA metadata and reconstructed structure

Date: 2026-12-01  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Exact Image observations

- `mtk8250_probe` begins at Image offset `0x44b34` (runtime `0xffffff80080c4b34`); its bounded disassembly is `early-boot/stock-mtk8250-probe-disassembly-20261201.s`.
- The probe gets memory and IRQ resources with type selectors `0x200` and `0x400`, maps the memory resource, allocates/uses a `0x98`-byte `mtk8250_data`, requires `pdev->dev.of_node`, then gets clocks named `baud` and `bus` with the unnamed-clock fallback when `baud` fails.
- In the OF path, the Image reads the `dma-names` string count. When the result equals 2, it allocates a `0xf0`-byte DMA descriptor, sets `fn` to `mtk8250_dma_filter`, sets RX size and RX/TX burst values, and later attaches that descriptor to the stack `uart_8250_port` passed to `serial8250_register_8250_port` at runtime `0xffffff80087154ac`.
- The relevant static symbols are `mtk8250_dma_filter` at Image offset `0x45054` / runtime `0xffffff80080c5054`, `mtk8250_handle_irq` at `0x46100` / `0xffffff80080c6100`, `mtk8250_rx_dma` at `0x462e4` / `0xffffff80080c62e4`, and `mtk8250_dma_rx_complete` at `0x46484` / `0xffffff80080c6484`. The filter body is exact and simple: `mov w0, wzr; ret`, i.e. it rejects every channel candidate.
- The data-layout evidence is internally consistent: Image reads the clock pointers at offsets `+0x10` and `+0x18`, reads/stores the DMA pointer at `+0x88`, and allocates `0x98` bytes. This agrees with the recovered 25-word `mtk8250_reg` layout between the clocks and DMA pointer, plus the optional DMA receive state at the structure tail.
- Factory config has `CONFIG_SERIAL_8250_DMA=y` (captured `kernel-config.txt`, line 2648), enabling this implementation branch.
- The captured stock config also has `CONFIG_CC_IS_CLANG=y`, `CONFIG_LTO_CLANG=y`, `CONFIG_CFI=y`, `CONFIG_CFI_CLANG=y`, and `CONFIG_CFI_CLANG_SHADOW=y` (lines 10 and 600–609). This explains the repeated CFI indirect-call guards/slowpaths around serial callbacks in these functions. Source-level callbacks alone will not reproduce the factory call sequence without the matching LLVM LTO/CFI build configuration.
- The captured stock runtime DT (`diagnostics/hardware/device-tree-live.dts`) resolves both matching UART nodes: `serial@11002000` and `serial@11003000` each have `dmas` and `dma-names = "tx", "rx"`. Thus both satisfy the exact driver's count-equals-2 setup branch in that stock capture.

## Reconstruction change

`drivers/tty/serial/8250/8250_mtk.c` restores the observed data fields/layout, DMA constants/filter, OF `dma-names` count branch and descriptor initialization/attachment. It now also supplies the stock callback implementations for startup, shutdown, IRQ handling, divisor programming and DMA RX submission/completion, and installs the four `uart.port` callbacks seen in the probe setup. The instruction evidence for the callbacks is:

- `mtk8250_shutdown` at `0x450d0`: if the port's DMA descriptor is present, store receive state `2` at data offset `+0x90`; then call generic 8250 shutdown.
- `mtk8250_startup` at `0x450f8`: compare the console index with the port line and null the per-port DMA pointer for the console; if DMA remains, set receive state `0`, clear the TX circular buffer and `icount`, then call generic startup. The additional two zero stores are `state.xmit.head/tail` at offsets `+0x180/+0x184`, exactly represented by `uart_circ_clear()`.
- `mtk8250_handle_irq` at `0x46100`: RPM get, read IIR through `serial_in`, call generic `serial8250_handle_irq`, RPM put, return its result. The stock CFI guard around indirect callback calls is compiler-generated and will be recreated by compiling with matching CFI settings.
- `mtk8250_set_divisor` at `0x46188`: select MTK feature bank 1, write divisor low/high bytes at register indices `0x24`/`0x25`, then restore bank 0. The exact call path uses the port's serial-out callback.
- `mtk8250_rx_dma` at `0x462e4` and `mtk8250_dma_rx_complete` at `0x46484`: build a DMA-to-memory single-buffer transfer, attach completion callback and UART-port context, submit and issue it; completion exits when receive state is `2`, queries residue, inserts the newly completed ring segments into the TTY flip buffer (including wrap), updates RX count, pushes the buffer and rearms RX. Full raw listing is saved in `early-boot/stock-mtk8250-dma-rx-disassembly-20261201.s`.

The probe's local `uart_8250_port` callback initializers are CFI jump-table pointers, not direct function addresses. Decoding each table entry's unconditional branch resolves the callbacks exactly: `0x11ddc38 -> 0x450d0 mtk8250_shutdown`; `0x11dcfa0 -> 0x450f8 mtk8250_startup`; `0x11dcfa4 -> 0x46100 mtk8250_handle_irq`; `0x11d8efc -> 0x4505c mtk8250_do_pm`; `0x11ecbe0 -> 0x45158 mtk8250_set_termios`; `0x11d1edc -> 0x46188 mtk8250_set_divisor`. The probe stack stores these in the matching `uart_port` callback slots. This independently confirms the source bindings already restored. Image-relative callback stub addresses use base runtime `0xffffff8008080000`. The five raw branch instructions are preserved in `early-boot/stock-mtk8250-cfi-callback-stubs-20261201.s`.

The `uart_8250_dma` field layout is also reconciled against Image offsets and 4.19 `8250.h`: allocation size `0xf0`; `rxconf=+0x28`, `txconf=+0x60`; `rxchan=+0x98`, `txchan=+0xa0`; `rx_addr=+0xb8`, `tx_addr=+0xc0`; `rx_cookie=+0xc8`; `rx_buf=+0xd0`; `rx_size=+0xd8`. Probe initialization's `src_maxburst` at `+0x48` and `dst_maxburst` at `+0x84` then line up with the corresponding config fields. The reconstructed per-port data has `reg` at `+0x20`, DMA pointer `+0x88`, receive state `+0x90`, and total allocation `0x98`.

### Runtime PM / clock callbacks

The previous simple clock toggling in the reconstruction did not match the stock Image and has been replaced. The exact callback sequence now recovered is:

- `mtk8250_runtime_suspend` (`0x44ea8`): resolve port by `data->line`, repeatedly read UART register index `0x18` through `serial_in` until it is zero. If `data->clk_count` is zero, emit the dynamic-debug message `"%s clock count is 0"` (`0x18a9983`, function name at `0x18e306c`); otherwise disable and unprepare `data->bus_clk` exactly once and decrement the count.
- `mtk8250_runtime_resume` (`0x44f98`): if count is already nonzero, return success (with the dynamic-debug message `"%s clock count is %d"` at `0x1789a95` when enabled). Otherwise `clk_prepare(bus_clk)`, `clk_enable(bus_clk)`, increment count on success; on enable failure unprepare, then warn with exact string `"Can't enable bus clock"` at `0x16caad4` and return the error. The factory code does not enable/disable `uart_clk` here; that clock supplies `uartclk` for baud calculations.
- `mtk8250_do_pm` (`0x4505c`): for state 0, runtime-resume first and only then call `pm_runtime_get_sync` on success; call `serial8250_do_pm`; for nonzero state, `pm_runtime_put_sync_suspend` after generic PM and invoke the explicit runtime-suspend callback only when that returns zero.
- `mtk8250_probe` (`0x44b34`): after driver data is stored, call `pm_runtime_enable`, then runtime-resume, then register the 8250 port. The previously inserted `pm_runtime_set_active` and post-registration enable order were wrong and have been removed.
- `mtk8250_remove` (`0x44dd0`): PM get, unregister port, PM disable, PM put-noidle, then explicit runtime suspend only if PM status is not already suspended. The reconstructed cleanup order now follows that sequence.

The bounded full disassembly of remove, PM, DMA filter and callbacks is saved in `early-boot/stock-mtk8250-remove-pm-disassembly-20261201.s`. Register index `0x18` is exact from the call argument; the label `DEBUG0` is a candidate name from both the donor MTK header and the same 8250 MTK driver variant, not a BL8000 symbol, so the register name remains inferred. The decrement loop visible in `mtk8250_remove` is PM usage-count balancing, not the `clk_count` body of `mtk8250_runtime_suspend`; the latter performs a single clock disable/decrement.

The stock config has `CONFIG_DYNAMIC_DEBUG=y` (captured config line 5663), matching the two dynamic-debug descriptor paths seen in the callbacks; `CONFIG_DEBUG_FS` is off, so the binary's presence of these `dev_dbg` callsites does not establish that they emitted messages in the captured boot.

The exact Image supplies the addresses, allocation sizes, property string, branch condition, field offsets and filter behavior. Xiaomi Ruby was consulted only for candidate C spelling and field intent; it is not treated as evidence that BL8000 had this configuration. Startup's high-level sequence agrees with the donor, while the console predicate and field stores above come from the BL8000 instructions.

## Still open

`mtk8250_set_termios` is restored in the reconstruction with the MTK fractional-divider, sample-count/sample-point and flow-control paths, plus RX DMA setup. The exact listing establishes the 115200 boundary (`0x1c1ff` last low-speed value), high-speed register values 0/3, high-speed divisor `ceil(uartclk/(baud*256))`, sample count `uartclk/(baud*quot)-1`, sample point `(sample_count >> 1)-1`, fractional index `round(((uartclk*100/baud/quot)%100)/10)`, then the per-register flow-control sequences. The two fraction tables were read directly from Image offsets `0x1962bc0` and `0x1962bd6`; they exactly match the values now in source. The DMA configuration and message strings are reconciled against the listing/Image. A complete instruction-by-instruction source/compiler parity pass is still open for CFI slowpath veneers, exact exceptional paths and a final read-through of every data-field access.

The mode selector at `0x455c4..0x45660` yields 0 when neither CTS/RTS bit is set, 1 when the software-flow selection bit is set, and 2 when hardware CRTSCTS is selected. The inlined register sequence matches the reconstruction helper: software mode programs escape and XON/XOFF registers and interrupt mask `0x20`; hardware mode sets MCR RTS, EFR RTS/CTS and interrupt mask `0xc0`; none clears escape/flow bits and masks `0xe0`. The exact branch reads c_iflag/c_cflag from ktermios offsets 0/8.

Stock error strings were checked in the exact Image and match the reconstructed DMA messages: `failed to configure rx dma channel` at `0x1789ab5`, `failed to configure tx dma channel` at `0x17e9090`, and `failed to prepare rx slave single` at `0x191c025`.

The two startup stores are identified: the loaded pointer is `uart_port.state`; offsets `+0x180/+0x184` are `state.xmit.head/tail` in this 4.19 source layout, matching `uart_circ_clear()`. This closes that specific field-mapping question.

No build, test, device write, flash or reboot was performed.
