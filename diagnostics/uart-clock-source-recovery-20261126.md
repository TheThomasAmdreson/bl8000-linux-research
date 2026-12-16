# BL8000 UART clock provider recovery

## Evidence from the BL8000 itself

- `sources/bl8000-linux-4.19/device/blackview/bl8000/reference/vendor-live.dts` declares UART0 (`serial@11002000`) with clock IDs `0x45` and `0x0f`, and UART1 (`serial@11003000`) with IDs `0x45` and `0x10`. The providers resolve to topckgen and infracfg_ao. In the MT6877 binding, `0x45` is `CLK_TOP_OSC` (decimal 69), while `0x0f/0x10` are `CLK_IFRAO_UART0/1`.
- Independent-kernel pstore captures repeatedly report `could not get clock ...:bus(1)` for both UART nodes and the `mt6577-uart` driver fails probe with `-2`.
- Stock boot logs show the stock topckgen clock provider initializes and list `uart_sel` in the clock checker. This confirms the relevant clock exists in the stock runtime.

## Source implementation

`sources/linux-4.19.191-kernel70-usb/drivers/clk/mediatek/clk-mt6877-usb.c` now registers the `CLK_TOP_OSC` factor (ID 69, parent `ulposc`, 1:1), the UART mux (`CLK_TOP_UART_SEL`, ID 143), its `fuart_ck` factor (ID 90), and infracfg gates UART0/1 (IDs 15/16). `ulposc` is already a fixed-clock root in the BL8000 live DT at 260 MHz. The UART mux is read-only so Linux preserves the rate/source selected by LK, matching the port's existing approach to shared clocks.

The stock binary's `clk_mt6877_top_probe` registers 118 factors, 63 muxes, and 21 composites; `clk_mt6877_ifrao_probe` registers 63 gates. Those provider paths were decompiled into `diagnostics/vendor-clock-probes-ghidra-20261126.txt`. Exact names and CCF register layouts for the UART mux/gates are matched to the common MT6877 reference and live BL8000 DT; the Xiaomi tree is not BL8000 source, so those register details remain a reference-based reconstruction rather than a byte-for-byte proof from the binary. The source comments retain this distinction.

The modified clock-provider object and full kernel compiled. Packaged image:
`build/independent-kernel92-from86-usb2-watchdog/boot/bl8000-independent-usb92-from86-usb2-watchdog.img`
(5,666,816 bytes, SHA-256 `fb06d8c21735011959fa1f38e25e8a0c322aaae3808ccde0441237f299d3adf7`). The packaged kernel, ramdisk and DTB were unpacked and byte-compared with their build inputs. The kernel contains `osc_ck`, `uart_sel`, `ifrao_uart0`, and `ifrao_uart1`, and reports release `4.19.191-bl8000-usb92-from86-usb2-watchdog`. The image has not been flashed or booted; device-side clock-probe behavior remains to be confirmed from the next boot log.
