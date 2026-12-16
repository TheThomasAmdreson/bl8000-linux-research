# MTU3 QMU pool initialization source review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `mtu3_qmu_init`: Image VA `0xffffff8008cac91c`, bounded by `mtu3_qmu_exit` at `0xffffff8008cac968`.
- Raw listing: `mtu3-qmu-init-stock-disassembly-20261202.s`.
- Source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_qmu.c`.

## Image/source comparison

The function receives `struct mtu3 *` in `x0`, loads its `dev` pointer at `mtu+0x10`, and calls `dma_pool_create()` with:

- name `QMU_GPD`;
- element size `0x900` bytes;
- alignment `0x10` bytes;
- allocation boundary `0`.

It stores the result at `mtu+0x90`, returns `-ENOMEM` (`-12`) for NULL and zero otherwise. The Image arguments establish a 0x900-byte element size and 16-byte alignment. **Correction (2026-12-04):** the then-active source expression did not match: `MAX_GPD_NUM` was 64, producing a 0x400-byte pool element. The GPD ring allocation listing independently establishes `end = start + 0x8f0`, or 144 16-byte descriptors. `MAX_GPD_NUM` is now 144 in `mtu3_qmu.h`, so `QMU_GPD_RING_SIZE` resolves to the observed 0x900 bytes. The caller is inside the stock `ssusb_gadget_init()` expanded allocation path; its source counterpart calls `mtu3_mem_alloc()`, which prepares endpoint arrays/FIFO state and then invokes this helper.

This closes only the QMU pool initializer's bounded source comparison. GPD/BD queue operations, DMA descriptor programming, callback/interrupt behavior and complete MTU3 object parity remain separate audit items. Static only; no build or device operation.

## 2026-12-13 targeted Ghidra facets

The prior evidence had raw instructions but no saved pseudocode/xrefs. A single
read-only/no-analysis query against the saved Ghidra project filled those
missing facets for `mtu3_qmu_init` at `0xffffff8008cac91c`: 19 instructions,
two recorded entry references (direct call from `ssusb_gadget_init` at
`0xffffff8008ca6c1c`, plus one data reference). JSON, raw `.s`, pseudocode
`.c`, and xref TSV are saved as `mtu3-qmu-init-ghidra-evidence-20261213.*`
and indexed.

The body calls the DMA-pool allocator with name `QMU_GPD`, `mtu->dev` at
`+0x10`, size `0x900`, alignment `0x10`, boundary `0`; stores the returned
pointer at `mtu+0x90`; and returns `-ENOMEM` (`-12`) on NULL, otherwise zero.
This matches active `drivers/usb/mtu3/mtu3_qmu.c:595–609`. The factory
`ssusb_gadget_init` pseudocode shows a nonzero result freeing the endpoint
array and aborting hardware init before DMA-mask and IRQ setup. The helper
result remains unknown at runtime. This closes the selected helper and caller
error edge, not the complete MTU3 QMU/GPD operation path.

The callee is now independently source-mapped as `dma_pool_create()`: factory
`FUN_ffffff80083ec038` receives `QMU_GPD`, device, `0x900`, `0x10`, and zero
boundary. Its body initializes pool metadata and per-device list/sysfs
registration; it does not allocate a DMA backing page. Metadata kmalloc or
first-pool `device_create_file()` failure returns NULL and becomes `-ENOMEM`
in this caller. See `mtu3-qmu-dma-pool-create-image-source-review-20261213.md`
for the function export and bounded source comparison. Runtime allocation and
sysfs outcomes remain unknown.
