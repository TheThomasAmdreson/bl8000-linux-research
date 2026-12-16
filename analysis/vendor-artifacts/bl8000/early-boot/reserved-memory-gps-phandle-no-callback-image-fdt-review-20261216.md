# Factory GPS reserved-memory phandle with no callback ops: Image/FDT/source review

Date: 2026-12-16. Static audit only.

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
Authenticated merged base+overlay FDT SHA-256:
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.
Decoded DTS SHA-256:
`46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`.

## Factory FDT relation

`/reserved-memory/gps-reserve-memory` has compatible
`mediatek,gps-reserve-memory`, `no-map`, dynamic size `0x100000`, alignment
`0x100000`, allocation range `[0x40000000,0xc0000000)`, and phandle `0x9f`.
It has no `reg`. `/gps@18c00000` has compatible `mediatek,mt6877-gps` and
`memory-region = <0x9f>`. Thus the authenticated FDT explicitly links the
device node to this dynamic reservation.

## Factory Image path and checked branches

The exact Image's `__reserved_mem_of_table` has 14 records and no
`mediatek,gps-reserve-memory` entry. The Image still processes a size-only
node through generic dynamic allocation before callback lookup. If allocation
succeeds, the reserved-memory record exists; with no compatible callback, no
vendor initializer stores `rmem->ops` for this node.

The exact Image `of_platform_device_create_pdata` (`0xffffff8008e72bb8`)
calls `of_reserved_mem_device_init_by_idx` (`0xffffff8008e7a79c`) with
`(&dev->dev, dev->dev.of_node, 0)`, ignores its result, and continues to
`of_device_add`. The helper resolves `memory-region` and the target reserved
record. Its factory branch for a missing record, missing ops, or missing
`device_init` returns `-EINVAL`; in this static FDT/table path the GPS record
has no Image-compatible callback to populate those ops. Therefore, conditional
on this platform-device creation path and successful generic allocation, the
helper returns `-EINVAL` at the missing-ops gate and its caller proceeds
without the standard reserved-memory device-init assignment. This does not
prove the GPS driver cannot access the region through some separate mechanism.

The retained exact Image listings, pseudocode and xrefs for the platform
creator and helper are cross-linked in `image-export-index.json` and the
reports `of-platform-device-create-pdata-image-source-review-20261212.md`,
`of-platform-device-create-pdata-pseudocode-xref-review-20261215.md`, and
`of-reserved-mem-device-init-by-idx-image-source-review-20261212.md`. Callback
table and generic allocator evidence is in
`arm64-memory-handoff-review-20261201.md`,
`fdt-init-reserved-mem-image-source-review-20261214.md`, and
`reserved-memory-consys-gps-generic-allocation-image-fdt-review-20261216.md`.
No new Ghidra export was needed.

## Active-source comparison and limits

Active `drivers/of/platform.c:173–206` matches the factory call order and
ignored return. Active `drivers/of/of_reserved_mem.c:183–202,257–283,322–367`
matches compatible dispatch, generic allocation sequencing and the helper's
missing-ops error branch. The active source tree contains no `RESERVEDMEM_OF_DECLARE`
for `mediatek,gps-reserve-memory` and no source matching
`mediatek,mt6877-gps`; this is an unresolved vendor-source/consumer gap, not a
factory-Image versus active generic-core mismatch. No patch is justified from
these facts alone.

No runtime allocation address/success, device creation, GPS driver binding,
hardware use, or attempt-#103 final-FDT state is established. The exact final
LK-mutated FDT remains outside this bounded conclusion. No build, test,
generated config, device access, boot, or flash was performed.
