# Factory `xhci_gen_setup()` — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/host/xhci.c`,
SHA-256 `4312e211dafc4c4566f029576243261e7e69d4467b35d2b7c499a17874c3dbb8`.

## Evidence

Factory KALLSYMS places `xhci_gen_setup` at
`0xffffff8008cb079c`; `xhci_init_driver` follows at
`0xffffff8008cb0e6c`. Bounded body:
`0xffffff8008cb079c..0xffffff8008cb0e6b` inclusive. A focused Ghidra 12.2 DEV
read-only query against the saved `bl8000-vendor-4.19-corrected` project
exported 436 decoded instructions, pseudocode and direct references; no
re-import or analysis pass occurred. Artifacts are adjacent `.s`, `.c`,
xref, KALLSYMS, and `ExportXhciGenSetup.java` files. The reference manager
records the MTK setup call at `0xffffff8008118a34`, a data ref at
`0xffffff80092ce1d8`, and a CFI call-table ref at `0xffffff800924fc94`;
computed/unrecorded refs may be absent. No data table is consumed by this
function body.

## Checked control-flow against `xhci.c:5064-5219`

The Image and active source match at the function's control-flow and
caller-visible error boundary:

1. The setup flags are initialized for scatter-gather and short-packet
   behavior. `usb_hcd_is_primary_hcd()` selects the primary or shared HCD path.
2. The secondary-HCD path derives the USB 3.x minor revision, fills the
   supported root-hub speed/lane fields, records the shared root hub HCD, and
   returns zero without initializing the primary controller a second time.
3. The primary path initializes the xHCI mutex, capability/operational/run
   register pointers, cached capability registers and HCI version. It reads
   HCCPARAMS2 only for versions above 1.0, merges quirks, invokes the supplied
   `get_quirks` callback, and adds `XHCI_SPURIOUS_SUCCESS` for versions above
   `0x96`.
4. It halts the controller and returns a halt error unchanged; on success it
   zeros the 64-bit registers, resets the controller and returns reset errors
   unchanged.
5. The DMA branch clears AC64 when `XHCI_NO_64BIT_SUPPORT` is set. Otherwise
   it tries a 64-bit streaming mask when HCC advertises 64-bit support. If that
   fails or is unsupported, it requires the 32-bit mask and propagates that
   error. The coherent-mask setter return is ignored in both branches, as in
   active source.
6. It invokes `xhci_init()`, returns its error unchanged, then emits the
   success diagnostics and returns zero.

The lower startup helpers now have separate bounded reviews:
`xhci_halt()` and its timeout correction, `xhci_reset()` and its timeout
correction, `xhci_zero_64b_regs()`, and `xhci_init()` are covered by the
adjacent Image/source reports. Their internal DMA APIs, `xhci_mem_init()` and
the lower register helpers remain separate open branches.

The MTK caller evidence is in
`xhci-mtk-setup-image-source-fdt-review-20261214.md`: for the authenticated
factory xHCI child, the optional IPPC setup returns without IPPC MMIO, then
the callback reaches `xhci_gen_setup`. Runtime HCD role and controller
register values are not inferred from that FDT.

## Conclusion

No source discrepancy was found in the bounded `xhci_gen_setup()` flow; no
patch was warranted. This does not close its lower helper internals, runtime
controller behavior, or historical attempt #103 attribution. No build, test,
config generation, device access, boot, or flash was performed.
