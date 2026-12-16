# QMU DMA-pool coherent-memory branch — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Factory evidence

The saved Ghidra 12.2 project `vendor-4.19.Image` was queried once with
`-readOnly -noanalysis`; no import, auto-analysis, or project write was
requested. The batch JSON
`dma-pool-coherent-backend-ghidra-evidence-20261213.json` has SHA-256
`53ee6542970d9e16e9d4c928908d2f7c70b88b48a5b64ea59a513472d87c638a` and
contains the factory body at VA `0xffffff80082c4b04`, Image offset `0x244b04`:
61 instructions and 36 recorded incoming references. Split raw, pseudocode,
and xref TSV files are adjacent. Ghidra's auto-label is
`FUN_ffffff80082c4b04`; a targeted decode of all factory KALLSYMS names
confirms the exact symbol `dma_alloc_from_dev_coherent` at that address and
its CFI thunk `dma_alloc_from_dev_coherent.cfi_jt` at `0xffffff800925a2a8`.
The lookup is retained in `qmu-dma-allocator-kallsyms-lookup-20261213.txt`.

The call at `0xffffff80083ec520` in factory `dma_pool_alloc()` passes the DMA
device, requested allocation size, DMA-handle output, and CPU-address output.
The callee reads the device's coherent-memory pointer at `dev+0x2c8`; a null
device or null pointer returns zero to tell the caller to continue with the
generic DMA allocator. If a pool exists, the body checks capacity, searches its
bitmap under the pool lock, writes device and CPU addresses, zeroes the
requested bytes, and returns handled. If allocation fails, the pool's
exclusive flag decides whether generic allocation may continue. This matches
active `kernel/dma/coherent.c:163–225` and the call contract in
`include/linux/dma-mapping.h:522–545`.

For the already reviewed QMU path, the requested backing allocation is
`0x1000`. The authenticated merged factory FDT's `/usb0@11201000` has no
`memory-region` property, so the standard OF reserved-memory attachment has no
node input for declaring a per-device coherent pool. That supports the
ordinary no-pool route, but this report does not claim the runtime value of
`dev->dma_mem` or exclude every non-DT writer. When the helper returns zero,
`dma_alloc_attrs()` continues to the selected `dma_map_ops->alloc`; that
architecture/backend dispatch and its allocation outcome remain the next
unclosed edge.

The active implementation matches the factory branch semantics; no source
discrepancy or patch was found. Relevant active source hashes:
`kernel/dma/coherent.c`
`f625d789ae39ca554ee8b15d0bb84657fa9e1f1309cfe1d4aa1282e362f3731a`,
`include/linux/dma-mapping.h`
`8bb5a7826e921f5fb29d4c09c79dd521e9361c4b29a50fde8993d30def9218ee`, and
QMU source `drivers/usb/mtu3/mtu3_qmu.c`
`18c08f0fee1779161dcf961f4b5d3d3e27d3bb2c8f6a89f933817fce75179eb5`.
Static analysis only; no build, test, config generation, device operation,
boot, or flash.
