# `ssusb_gadget_init()` source review (BL8000 factory Image)

## Evidence boundary

- Factory `vendor-4.19.Image` SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS function: `ssusb_gadget_init`, VA `0xffffff8008ca67dc`, bounded by next symbol `mtu3_irq` at `0xffffff8008ca70b8`.
- Listing: `ssusb-gadget-init-stock-disassembly-20261202.s`.
- Candidate source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_core.c`, `ssusb_gadget_init()`.
- This is static comparison only; no build, boot, flash, or device operation was performed.

## Recovered flow and correspondence

1. Allocates a zeroed `struct mtu3`-sized object (`0x5c0` bytes) with the device-managed allocator. Gets platform IRQ index 0, logs and returns its negative error; then gets the named `mac` memory resource and maps it. Mapping failure returns `PTR_ERR`. These match the candidate's initial allocation/IRQ/resource path.
2. Initializes the controller lock and links `mtu`, `ssusb`, `dev`, `ippc_base`, `mac_base`, and the maximum-speed value. The speed-validation path accepts FULL/HIGH/SUPER/SUPER_PLUS, logs an invalid value, and defaults UNKNOWN/invalid values to SUPER_PLUS, matching the source switch.
3. The compiler-expanded body covers the source's `mtu3_hw_init()` work: reads IP version and device capability, determines whether the IP has a USB3 port, performs device reset/enable, reads endpoint capabilities, allocates endpoint/QMU-related storage and initializes the register/interrupt state. The endpoint count is `min(tx, rx) + 1`. Correction from the raw listing: `0x1b0` is the allocation size for both IN and OUT endpoint arrays per endpoint number, not one `struct mtu3_ep` stride. The Image uses `0xd8` pointer steps and sets `out_eps = ep_array + num_eps`; therefore each directional array has `0xd8`-byte entries and the combined allocation is `num_eps * 2 * 0xd8 == num_eps * 0x1b0`. This agrees with the active `mtu3_mem_alloc()` expression `kcalloc(mtu->num_eps * 2, sizeof(*ep_array), ...)` at the source-semantic level. Exact compiler record-layout validation remains open; field names and QMU allocation ownership continue to be checked in the separate helpers.
4. The DMA-capability path reads the 36-bit capability bit, attempts a 36-bit coherent mask when present, falls back to 32-bit if that attempt fails, emits the `32/36 bits` diagnostic, and returns any final mask error. This matches `mtu3_set_dma_mask()` in the candidate.
5. On successful hardware/DMA setup it requests the IRQ, enables device wakeup, and calls `mtu3_gadget_setup()`. Gadget-setup failure disables wakeup and enters hardware cleanup. IRQ and DMA-mask failures also enter `mtu3_hw_exit()`; the error path clears `ssusb->u3d`, logs failure, and returns the original error. Earlier allocation/IRQ/resource errors return directly before hardware is initialized, matching the candidate's label structure.
6. After gadget setup, `dr_mode == USB_DR_MODE_OTG` calls `mtu3_stop()` to power down the device IP while OTG initializes in host mode. Otherwise it returns success with gadget hardware initialized. This is a significant boot-path fact: registration/setup does not imply the device controller remains started in OTG mode; role-switch code later controls activation.

## Remaining uncertainty in this function

- Many helper bodies are compiler-expanded into this symbol, so exact source correspondence must be closed helper-by-helper (especially device reset/enable, endpoint capability decoding/allocation, register init, and DMA-mask calls). This note establishes control-flow and key constants, not byte-for-byte parity.
- The stock bounds contain several CFI indirect-call checks/thunks in the expanded body. Their associated callbacks and object-field meanings should be tied to the corresponding KALLSYMS/CFI tables before declaring this function fully reviewed.
- The successful UDC setup and later role-switch activation are binary paths; this function alone does not prove the #103 attempt's runtime role, ACM bind, USB enumeration, or watchdog outcome.

## Audit status

This bounded function review finds no confirmed semantic mismatch with the current `ssusb_gadget_init()` source. It is not closure of the broader USB/MTU3 startup audit; the listed helper, callback, config/dependency, and Image-to-source parity work remains open.

## 2026-12-13 Ghidra export and DMA-mask branch addendum

The missing function-level facets have now been exported from the saved Ghidra
project in read-only/no-analysis mode. `ssusb_gadget_init` at
`0xffffff8008ca67dc` has 567 instructions, three recorded entry references,
and full pseudocode in `ssusb-gadget-init-ghidra-evidence-20261213.json`
(SHA-256 `c9d0c11f3882331ebf5e9bc0b36f670b9ae2f9c45cb735945b78087d425cf19e`),
with split `.s`, `.c`, and xref TSV files indexed beside this report.

The expanded body confirms the DMA-mask input and branch after hardware
initialization: it reads the MAC register at `mac_base + 0x0c84`, corresponding
to `U3D_MISC_CTRL`. If bit 31 (`DMA_ADDR_36BIT`) is clear, the path keeps the
initialized 32-bit mask and logs `32 bits`. If set, it tries a 36-bit mask
(`0xfffffffff`); on failure it falls back to 32-bit (`0xffffffff`) and returns
a nonzero final error through `mtu3_hw_exit()` cleanup. This matches active
`drivers/usb/mtu3/mtu3_core.c:850–868` and
`drivers/usb/mtu3/mtu3_hw_regs.h:90,227–228` (source SHA-256 values
`32c3a7910342f12375fe8095f4cc0e6eb77da3f0d579dac02b7ddb51404ded70` and
`39eee406ee646021bb66e6cab218d6576d61e8f638e51e975b35c2d8c13d479f`). The
actual runtime value of this hardware capability bit is not available from the
static FDT or Image, so neither the 36-bit nor 32-bit branch is claimed as the
branch taken on a boot. This closes only the DMA-mask function-level parity
slice; `ssusb_gadget_init` and broader MTU3 startup remain open for other
helpers, CFI/object layout, and runtime outcomes. No source discrepancy or
patch.

The full Ghidra export also closes the caller-side `mtu3_mem_alloc()`/QMU
failure edge. After endpoint/FIFO initialization, the factory body calls
KALLSYMS `mtu3_qmu_init` at `0xffffff8008cac91c`. A zero result continues to
`mtu3_regs_init`; a nonzero result releases the endpoint-array allocation,
normalizes to `-ENOMEM`, and exits the hardware-init stage before DMA-mask and
IRQ setup. Endpoint-array allocation failure also returns `-ENOMEM`. This
matches active `drivers/usb/mtu3/mtu3_core.c:505–550,810–837` and
`drivers/usb/mtu3/mtu3_qmu.c:595–609`; the helper's 0x900-byte QMU pool
allocation and `-ENOMEM` behavior were separately reviewed in
`mtu3-qmu-init-source-review-20261202.md`. This closes the selected caller
error/unwind edge only; it does not assert runtime allocation success.

## 2026-12-13 follow-up — IRQ-request error unwind

Reused the retained raw listing and pseudocode for the exact factory
`ssusb_gadget_init()` at `0xffffff8008ca67dc` (Image SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`). The
`devm_request_irq()` call is at `0xffffff8008ca6cc4`; its nonzero result takes
the request-IRQ diagnostic and joins cleanup at `0xffffff8008ca6d6c`. That
path calls `mtu3_device_disable()`, frees the QMU pool and endpoint array,
clears the parent `ssusb->u3d` pointer, emits the failure diagnostic, and
returns the original request error. It does not disable device wakeup,
because wakeup is enabled only after a successful IRQ request.

Active `ssusb_gadget_init()` in `drivers/usb/mtu3/mtu3_core.c` follows the
same ordering: `irq_err` falls through to `mtu3_hw_exit(mtu)`, clears
`ssusb->u3d`, logs failure, and returns `ret`; the IRQ-error path does not
call `device_init_wakeup(dev, false)`. Factory `mtu3_hw_exit()` and the active
helper/source mapping are already covered by the retained device-disable and
QMU-allocation reviews. No discrepancy or source patch was indicated. This
closes only the selected IRQ-request failure edge, not broad MTU3 startup or
the USB audit; no runtime IRQ failure is asserted. Static only; no build,
test, config generation, device action, boot, or flash.
