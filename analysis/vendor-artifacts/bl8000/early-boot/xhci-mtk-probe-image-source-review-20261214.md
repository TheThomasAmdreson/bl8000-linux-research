# BL8000 xHCI child probe — Image/source/FDT review

## 2026-12-15 targeted return-path addendum

Rechecked the two `usb_add_hcd()` error edges against the current active
`drivers/usb/host/xhci-mtk.c` (SHA-256
`46a7714e938b06022327b4aaec8f2fa1c2f26ad7f9209986c5ad616740b97fb0`) and
the retained probe listing (SHA-256
`e751f68f9e1a07104177f49cba594bdfe16f7618661904cc05e8aedc6a57ef44`). If
primary HCD add fails, Image skips `usb_remove_hcd()` and releases scheduler,
shared HCD, wakeup, primary HCD, clocks, LDOs and runtime PM, returning the
saved error. If shared HCD add fails, it first removes the already added
primary HCD, then performs that same cleanup. The active source follows these
labels and retains `ret`. This confirms cleanup correspondence for these
edges. It does not imply either failure occurred at runtime. No source patch.

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active source:
`sources/linux-4.19.191-stock-reconstruction/drivers/usb/host/xhci-mtk.c`
SHA-256:
`1b3b96d25c9d3a17dfe166c38210e1516a365dfc2ca380aac58bfd086b2d8fdf`.

## Evidence and export method

- Factory KALLSYMS resolves `xhci_mtk_probe` to VA
  `0xffffff80081176e0`; the next symbol is `xhci_mtk_remove` at
  `0xffffff8008117e04`. The exact function body ends at
  `0xffffff8008117e03`; the decoded symbol range and marker validation are
  retained in `xhci-mtk-probe-kallsyms-range-20261214.txt`.
- Focused evidence is saved in `xhci-mtk-probe-stock-disassembly-20261214.s`
  (457 instructions), `xhci-mtk-probe-ghidra-pseudocode-20261214.c`, and
  `xhci-mtk-probe-ghidra-references-20261214.txt` (131 outgoing references).
  The input string bytes are cross-referenced in the pseudocode and direct
  Image offsets listed below.
- Ghidra 12.2 DEV imported the hashed Image as AArch64 little-endian raw bytes
  with file offset 0 at `0xffffff8008080000`. Automatic whole-Image analysis
  was disabled; the script disassembled only the bounded probe flow, created
  the function in the disposable `/tmp` project, and decompiled it. The saved
  `.gar` project was not modified. Reproducible script:
  `xhci-mtk-probe-targeted-export-script-20261214.java`.
- The installed REA/Ghidra import path timed out twice before returning
  evidence (330000 ms, then 390000 ms); neither failed attempt is used here.
  The mapping base is independently established by the validated factory
  KALLSYMS decoder and prior Image reports. The first attempted base was
  tentative and is discarded.
- Incoming xrefs are **not established** by this bounded import: the saved
  reference export contains no incoming edges because the rest of the Image
  was not disassembled. The outgoing instruction/branch references within the
  function body are retained. No data table is needed for this comparison.

## Factory child and resource inputs

The authenticated merged factory FDT contains enabled child
`/usb0@11201000/xhci0@11200000`, compatible `mediatek,mtk-xhci`. Its resources
are `mac = <0x11200000 0x1000>`, interrupt `<0 0x81 4>`, and one clock
`sys_ck = <0x45 0x33>`. It has no `ippc` resource and no `vbus-supply` or
`vusb33-supply`. The same provider table used by the MTU3 FDT review resolves
`<0x45 0x33>` to `infracfg_ao_clk`, clock ID 51 (`ifrao_ssusb_xhci`). See
`factory-stock-merged-fdt-dtc-20261213.dts` near line 8334 and
`factory-usb-fdt-resource-closure-20261211.md`.

The Image's first resource acquisitions in `xhci_mtk_probe` are regulator
`vbus`, regulator `vusb33`, then the inlined clock-get sequence: mandatory
`sys_ck`, optional `ref_ck`, optional `mcu_ck`, optional `dma_ck`. The exact
Image strings are:

| VA | Image offset | String |
|---|---:|---|
| `0xffffff8009797f70` | `0x1717f70` | `vbus` |
| `0xffffff80099504f4` | `0x18d04f4` | `vusb33` |
| `0xffffff80098439bf` | `0x17c39bf` | `sys_ck` |
| `0xffffff800993d363` | `0x18bd363` | `ref_ck` |
| `0xffffff80098561c5` | `0x17d61c5` | `mcu_ck` |
| `0xffffff800974b1a6` | `0x16cb1a6` | `dma_ck` |

The factory child declares only `sys_ck`, so the optional three clock names
have no child clock specifier on this FDT. The active helper uses
`optional_clk_get()` for those names, matching that shape. The absent regulator
properties do not by themselves prove either regulator lookup's return value:
the generic map/alias/dummy lookup outcome and provider state are separate
facts.

## Checked control flow and source comparison

The complete factory function checks `usb_disabled()` and returns
`-ENODEV`; allocates and zeroes the controller state (`0x88` bytes); stores
the device; requests `vbus` then `vusb33`, returning either error pointer after
logging; obtains clocks in the order above; parses the optional LPM/port-mask
and wakeup properties; then enables runtime PM and async suspend. It enables
the two regulators before clocks, obtains IRQ index 0, sets a 32-bit DMA mask,
creates the primary HCD, swaps platform drvdata, maps required `mac`, and
attempts optional `ippc`. Since the factory FDT has no `ippc`, the source's
absent-resource branch sets `has_ippc = false`. It then enables wakeup,
initializes xHCI fields, creates the shared HCD, adds the primary and shared
HCDs, and returns zero.

The error labels release the same acquired prefix: regulator/clock failures
before PM return directly; LDO failure disables PM; clock-enable failure
disables LDOs then PM; IRQ/DMA/HCD-create failures disable clocks, LDOs and
PM; resource-map failures release the primary HCD first; shared-HCD creation
failure also disables device wakeup; primary-HCD add failure releases the
shared and primary HCDs; shared-HCD add failure first removes the already
added primary HCD, then follows the same cleanup. The saved pseudocode and raw
branches match active `xhci_mtk_probe()` at lines 434–596, including the
ignored return from `pm_runtime_get_sync()` and the optional `ippc` branch. No
confirmed source discrepancy was found; no source patch was made.

## Boot/defer boundary and limits

This child probe is reached only after OF creates the child platform device.
The already reviewed factory `of_platform_populate()` returns zero for the
non-NULL MTU3 root even if child creation or probe fails, so an xHCI defer/error
does not become the MTU3 `ssusb_host_init()` caller error. Driver-core deferred
probe may retry a deferred child, but this export does not establish that the
device was created, the xHCI driver bound, any regulator/clock provider
resolved, or a retry occurred.

The Image/source comparison closes this function's register/acquire/error
control flow only. It does not determine the first xHCI defer on any runtime
attempt, regulator-map/dummy success, provider bind order, or USB enumeration.
No #103 runtime attribution is used. Static only; no build, test, config
generation, device access, boot, or flash.

## Correction addendum — optional-clock error normalization (2026-12-14)

The earlier broad statement that the resource-acquisition path had no source
discrepancy is superseded for the optional-clock error branch. The factory
Image calls `devm_clk_get_optional()` for `ref_ck`, `mcu_ck`, and `dma_ck`;
this preserves all errors except `-ENOENT`, while the then-active custom
`optional_clk_get()` swallowed all errors except `-EPROBE_DEFER`. Replaced the
custom filtering with a direct `devm_clk_get_optional()` call so errors such as
`-ENOMEM` reach the caller as in the Image. Exact evidence and source hashes:
`xhci-optional-clock-error-normalization-image-source-review-20261214.md`.
No build/test was run.
