# MTU3 QMU `dma_pool_create()` — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Factory call chain and export

Factory `mtu3_qmu_init()` at `0xffffff8008cac91c` passes these arguments to
`FUN_ffffff80083ec038` at call address `0xffffff8008cac944`:

- name `QMU_GPD`;
- `mtu->dev` from offset `+0x10`;
- size `0x900`;
- alignment `0x10`;
- boundary `0`.

The saved Ghidra project was opened read-only with analysis disabled. The
previous evidence had only the call target in its xrefs. A targeted export of
the target function supplied its raw instructions, pseudocode and direct
entry references: `mtu3-qmu-pool-callee-ghidra-evidence-20261213.json`, SHA-256
`3e3269f415af58b6d2115a88ee5a1c6e3313e341e3b751f46479be844e518e6b`. The
function has 116 instructions and 18 recorded incoming refs, including the
QMU init call. Split `.s`, `.c`, and xref TSV files are saved alongside it and
indexed.

The body matches `dma_pool_create()` at active `mm/dmapool.c:131–212`:

1. Normalize zero alignment to 1; reject non-power-of-two alignment.
2. Reject size zero; raise sizes below four to four; round size up to alignment.
3. Set per-page allocation to `max(size, PAGE_SIZE)`. For boundary zero, use
   this allocation as boundary; otherwise reject a boundary smaller than the
   element or not a power of two.
4. Allocate the pool metadata with `kmalloc_node(..., GFP_KERNEL,
   dev_to_node(dev))`. A failed allocation returns NULL.
5. Initialize name/device/list/lock/size/boundary/allocation fields and link
   the pool into the device's DMA-pool list under the two pool locks.
6. If it is the first pool for this device, create the `pools` sysfs file. On
   failure, unlink the pool, release locks, free the metadata and return NULL.

For `QMU_GPD`, size `0x900` is less than factory `PAGE_SIZE` (`0x1000`),
alignment is valid, and boundary zero becomes the computed allocation
`0x1000`. Thus the helper's immediate NULL outcomes are metadata allocation
failure or first-pool sysfs-file failure. The function does **not** allocate a
DMA backing page at creation time; that happens later through
`dma_pool_alloc()`. `mtu3_qmu_init()` stores the returned pool at `mtu+0x90` and
translates NULL to `-ENOMEM`; the expanded `ssusb_gadget_init()` call path then
frees the endpoint array and aborts before DMA-mask/IRQ setup. Runtime
success/failure is unknown.

Active source SHA-256: `mm/dmapool.c`
`5b34c5307b4b6f699c09428c553214da9b6baf4faf09a1520f4db543e205a9ef`.
No source discrepancy or patch was found. The conclusion is limited to this
pool-creation helper and the selected QMU caller; later pool-backed DMA
allocation and descriptor operation remain separate audit paths. Static only;
no config generation, build, test, device operation, boot, or flash.
