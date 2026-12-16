# Factory Wi-Fi reserved-memory shared DMA pool: Image/FDT/source review

Date: 2026-12-16. Static audit only.

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
Authenticated merged base+overlay FDT SHA-256:
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.
Decoded DTS SHA-256:
`46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`.

## Factory FDT edge

In `/reserved-memory`, `wifi-reserve-memory` has `compatible = "shared-dma-pool"`,
`no-map`, dynamic `size = 0xf20000`, `alignment = 0x1000000`, and
`alloc-ranges = <0x40000000 0x80000000>`; its phandle is `0x9e`. The factory
`wifi@18000000` node has `compatible = "mediatek,wifi"` and
`memory-region = <0x9e>`. This is a node-to-region reference in the authenticated
base+overlay FDT; it does not identify a runtime allocation address or prove a
Wi-Fi driver bound.

## Factory Image callback selection

The exact Image's `__reserved_mem_of_table` has two ordered
`shared-dma-pool` entries: `rmem_cma_setup` (Image offset `0x1bb8614`)
followed by `rmem_dma_setup` (Image offset `0x1bb8770`; KALLSYMS VA
`0xffffff8009c38770`). The retained raw instruction reviews and KALLSYMS/table
evidence are in `reserved-memory-cma-dma-callback-review-20261202.md` and
`arm64-memory-handoff-review-20261201.md`; no new Ghidra export was required.

For this FDT node, the CMA callback's first eligibility check rejects the
missing `reusable` property with `-EINVAL`. The dispatcher therefore tries the
next same-compatible entry. The DMA callback rejects `reusable`, which is also
absent. In the factory arm64 Image, its `CONFIG_ARM`-guarded `no-map` validation
and `linux,dma-default` assignment are not present, so the remaining path stores
`&rmem_dma_ops` in the reserved-memory record and returns zero. This confirms
which setup callback accepts this node if the generic dynamic allocation has
succeeded; it does not establish that the allocator succeeds at runtime.

## Device attachment path and source comparison

Factory `of_platform_device_create_pdata` at VA `0xffffff8008e72bb8` calls
`of_reserved_mem_device_init_by_idx(&dev->dev, dev->dev.of_node, 0)` at
`0xffffff8008e72c64` after MSI setup and ignores its return before
`of_device_add()`. Factory `of_reserved_mem_device_init_by_idx` at
`0xffffff8008e7a79c` resolves `memory-region`, finds the reserved-memory
record, and invokes its `device_init` operation when present. The exact branch
and argument evidence is retained in
`of-platform-device-create-pdata-image-source-review-20261212.md` and
`of-reserved-mem-device-init-by-idx-image-source-review-20261212.md`.

The active tree matches these reviewed source edges:

- `drivers/of/platform.c:173–206` contains the platform-device reserved-memory
  call; SHA-256 `78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`.
- `drivers/of/of_reserved_mem.c:87–164,183–202,257–283,322–367` contains the
  generic allocation/dispatch and indexed-device attachment paths; SHA-256
  `5806645187142b3f716395dc46b55d8a0892e03ae4ffdfd028b275ee662c7a68`.
- `kernel/dma/contiguous.c:230–281` and `kernel/dma/coherent.c:339–433`
  contain the matching CMA and DMA setup callbacks; their SHA-256 values are
  `2e0a77f453a0660d876b54fbbd4c2d0a069b1ad9f8be09938acd096563ea4813` and
  `f625d789ae39ca554ee8b15d0bb84657fa9e1f1309cfe1d4aa1282e362f3731a`.

No discrepancy or source patch was found in this bounded chain. The
reconstructed tree has no vendor driver source matching `mediatek,wifi`; thus
the available evidence ends at the generic OF device/reserved-memory setup
edge. It does not show how a proprietary Wi-Fi driver consumes the assigned
DMA pool, whether that node is populated and initialized on a given boot, or
whether the dynamic allocation succeeds. The exact final LK-mutated FDT for
attempt #103 is not used as a gate.

No build, test, generated config, device access, boot, or flash was performed.
