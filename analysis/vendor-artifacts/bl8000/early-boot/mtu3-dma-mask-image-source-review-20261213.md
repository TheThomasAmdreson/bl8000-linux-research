# MTU3 32-bit DMA-mask gate — factory Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
KALLSYMS function: `mtu3_probe`, VA `0xffffff8008ca2b8c` (Image offset
`0xc22b8c`).  
Active source: `drivers/usb/mtu3/mtu3_plat.c` and
`include/linux/dma-mapping.h`.

## Evidence inventory

The caller's raw instructions were already retained in `mtu3-probe.s`,
SHA-256 `f993ea37dc75de5623361ac4fb948022a6acc7f039c2eea7e15b1dc6b43df07d`;
the same bounded function is in `mtu3-probe-stock-disassembly-20261202.s`.
The address index showed raw instructions present, but standalone xrefs partial
and pseudocode missing. Reused the existing Ghidra 12.2 project
`bl8000-vendor-4.19-corrected` in one `-readOnly -noanalysis` batch-script
query for only those missing facets at `0xffffff8008ca2b8c`; no raw listing
re-export, Image import, or reanalysis was requested. The selected-function
script supports multiple addresses; only this address was needed for the
selected caller edge. Export:
`mtu3-probe-image-refs-pseudo-20261213.json`, SHA-256
`a48cf974f0ab773b9444c2a8b0e4f92256efd227dcdc3fbca3e0570107b5581b`.
The saved ReferenceManager export has two recorded incoming references (one
call at `0xffffff800926f470`, one data reference at
`0xffffff80092cdd50`); computed/unrecorded references are not excluded.
Ghidra labels the analyzed function `FUN_ffffff8008ca2b8c`; the exact
`mtu3_probe` identity is from factory KALLSYMS.

## Checked branch

In the Image, `mtu3_probe()` first zero-allocates its state and then applies a
32-bit streaming/coherent DMA mask before renaming the device or requesting
`vusb33`, clocks, PHYs, or MMIO resources. The inlined Image branch spans
offsets `0xc22bc8..0xc22d3c` (VA `0xffffff8008ca2bc8..0xffffff8008ca2d3c`).
It passes `0xffffffff` to the device's DMA operation path. A nonzero result
from the streaming-mask setup reaches the `No suitable DMA config available`
diagnostic and exits `mtu3_probe()` with `-524` (`-ENOTSUPP`), rather than
propagating the operation's original error. The fallback path checks the
device DMA-mask/support state before writing the 32-bit mask. After streaming
mask success, the Image attempts the coherent-mask operation; its result does
not replace the caller's return status, matching the documented helper
contract in the active header.

Active `mtu3_plat.c` calls
`dma_set_mask_and_coherent(dev, DMA_BIT_MASK(32))`, emits the same diagnostic
on failure, and returns `-ENOTSUPP` before `device_rename()` and
`get_ssusb_rscs()`. Active `include/linux/dma-mapping.h` implements the
streaming `set_dma_mask`/`dma_supported` fallback and the coherent-mask update
at lines 614–695; the helper explicitly returns the streaming-mask result and
does not check the coherent-mask result. This matches the checked Image branch
at bounded source-semantic scope. No source discrepancy or patch is indicated.

## Limits

This establishes the factory gate's argument, ordering, error normalization,
and source correspondence. It does not establish which DMA operation callback
or fallback ran for a particular device instance, whether the 32-bit mask was
accepted on a boot, or compiler/object identity. No runtime, #103 pstore,
build, test, config generation, device action, boot, or flash evidence was
used.
