# `struct device` offsets — discrepancy corrected and closed

> **Correction / closure (2026-12-12):** the initial comparison below used an
> earlier, superseded candidate layout dump. The later saved dump
> `ufs-hba-layout-clang11-after-kobject-kabi-ufs-gap-20261205.txt` matches the
> factory offsets examined here. No struct-layout source change is indicated.

## Scope and evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

This report preserves the original false alarm and records its closure. The
factory config is available from the rooted stock Android capture at
`diagnostics/android-stock-boot-20261130/kernel-config.txt`, SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`; its
README identifies the running kernel as stock `4.19.191+ #1`. The relevant
layout switches match the candidate config: `CONFIG_MUTEX_SPIN_ON_OWNER=y`,
`CONFIG_DEBUG_MUTEXES=n`, `CONFIG_DEBUG_LOCK_ALLOC=n`, `CONFIG_NUMA=n`,
`CONFIG_GENERIC_MSI_IRQ_DOMAIN=y`, `CONFIG_PINCTRL=y`,
`CONFIG_GENERIC_MSI_IRQ=y`, `CONFIG_DMA_CMA=y`, and `CONFIG_SRCU=y` (the last
also explains the Image's `sizeof(struct device_link) == 0x78` allocation).

## Observations

| Factory evidence | Superseded candidate dump (`after-gap-trim`) | Corrected later dump (`after-kobject-kabi-ufs-gap`) |
|---|---|---|
| `device_add` at `0x7ffad0` accesses `fwnode +0x300`, `id +0x30c`; `of_device_alloc` at `0xdf28b0` writes the fwnode pointer at `dev+0x300` | Reports `fwnode +0x2d0`, `devt +0x2d8`; `links +0xa0`; `power +0x108` | `fwnode +0x300`, `devt +0x308`, `id +0x30c`; `links +0xc0`; `power +0x128` |
| `device_add` links subfields are at `+0xc0`, `+0xd0`, `+0xe0`, `+0xf0`, flag byte `+0x100`; `device_link_add` reads readiness byte at `supplier+0x12c` | These differ by 0x20 in the superseded dump | `links` at `+0xc0`; power's `in_dpm_list` bit 2 is at `+0x12c` |

The earlier conclusion that offsets diverged was caused by selecting a stale
layout dump generated before the Android KABI reserves were restored in
`struct kobject`. The later dump hash is recorded below. Image `dev+0x30c` in
the reviewed name path is `id`, not `devt`: the current candidate places
`devt` at `+0x308` and `id` at `+0x30c`, consistent with the access context.

## Bounded interpretation

- Confirmed: the saved Image instructions access the listed offsets.
- Confirmed: the later candidate Clang dump reports `links+0xc0`,
  `power+0x128` (`in_dpm_list` at `+0x12c`), `fwnode+0x300`, `devt+0x308`,
  and `id+0x30c`.
- Independently corroborated: factory `of_device_alloc` stores the fwnode
  pointer at `dev+0x300`; factory `device_add` reads the `id` field at
  `dev+0x30c` in the bus-name path.
- The saved factory config is from the live stock `4.19.191+ #1` capture, not
  the archived experiment config. No layout-affecting option checked here
  explains the earlier difference; the later dump's KABI reserves do.
- No `struct device`/layout patch is warranted by this audit.

## Next evidence required

1. Resume the remaining `device_link_add()` function branches and compare the
   saved Image listing against active `drivers/base/core.c`.
2. Continue the OF population supplier/resource path after that function.
3. If an unresolved branch requires more binary evidence, request only the
   specific missing Ghidra export.

Evidence hashes: earlier dump
`ufs-hba-layout-clang11-after-gap-trim-20261205.txt`:
`8c6fc3875a3178e5470f4ec4299ad7ff47359c4a9689a50cdd6eb6463a8f5370`;
later dump `ufs-hba-layout-clang11-after-kobject-kabi-ufs-gap-20261205.txt`:
`056e19d1ca535f8393492317c070c84b030fea10bb4c78b9207242675c07566f`;
factory `of_device_alloc` listing SHA-256
`d4099be3df1a8b29466650848fb55773c99a42c89522a53a51201e83c964c3a5`.
Current source header SHA-256: `include/linux/device.h`
`a582740d693b4992bd86ca6072573f9b91602e0c3d10e909b21644fbc96da4cb`;
`include/linux/kobject.h`
`5a6855ac27c53fd9d4cb681e188c0304be7865a8997d03a920c506681f811017`.

Static audit only. No source edit, config generation, build, test, device
operation, boot or flash was performed for this finding.
