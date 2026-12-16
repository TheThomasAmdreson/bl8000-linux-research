# Attempt #103 memory handoff runtime cross-check — 2026-12-06

## Direct #103 evidence

`diagnostics/pstore-after-independent-boot.txt` contains the retained
`console-ramoops-0` from kernel `4.19.191-bl8000-usb103-force-vbus #103`.
Its early console records eleven identical
`OF: reserved mem: not enough space all defined regions.` warnings at 0 s,
followed by:

```
Memory: 11964452K/12228908K available (... 264456K reserved, 0K cma-reserved)
```

The recorded kernel command line includes `androidboot.dtb_idx=0` and
`androidboot.dtbo_idx=0`; this identifies the selectors, but not the final
post-LK tree bytes or route.

## Comparison with the retained rebuild candidate

The preserved post-run rebuild's packaged DTB inner FDT has
`/memory/reg = <0 0x40000000 0 0x3e605000>` (about 998 MiB) and nine
size-based `/reserved-memory` children. The exact flashed #103 image hash is
`ec21899ae9b148ab6a5f365d941ba94d8353db0f90f1f43354d12a419696e4bb`; the
available rebuild currently hashes to
`03407382e578d566057f8fb30cbc6de78591ff1e429dae8a21a24e78c44f2a6c`, and its
inner FDT hashes to
`356fddc0fad696845234905d74e5858b247eb1209282598f56b19d2b7f463272`. The
base-plus-factory-DTBO candidate FDT hashes to
`f2b49f548f5e9bc904424f0378d08cd54cee071f5fd80e0079468d321d3eaeb1`. Neither
rebuild artifact is cryptographically attributable to the flashed image.

The #103 kernel's reported managed-memory total, 12,228,908 KiB, is far larger
than the roughly 1,022,000 KiB extent encoded in the retained rebuild
candidate FDT. This rules out using that rebuild candidate as proof of the
final #103 handoff. If the flashed kernel used the same base FDT, its memory
description had to be expanded or supplemented before Linux memory
initialization; the exact flashed image is unavailable, so that conditional
cannot be promoted to a #103-specific LK finding. Static LK analysis
identifies a candidate boot-image route in which `FUN_4603e920(r8)` updates
mblock-derived FDT reservations before the same pointer is handed to Linux
x0. Its reviewed body writes fixed `reg` children; it does not by itself
explain the larger Linux memory total or prove the `/memory/reg` update. The
runtime memory figure therefore does not prove that this LK route executed in
#103.

## Relevant function and pointer ledger

| Function / symbol | Address | Argument and role |
|---|---:|---|
| LK `FUN_4603e920` | `0x4603e920..0x4603ec39` | One FDT pointer in `r0`; static candidate helper mutates mblock-derived FDT properties in place. |
| Candidate caller | `0x460299f8` | Passes saved FDT pointer `r8` as `r0` to `FUN_4603e920`; the same saved `r8` is later supplied to the K64 SMC as `x2`, becoming Linux `x0` through BL31. |
| Linux `fdt_reserved_mem_save_node` | `0xffffff8009c83c5c` | `(node, uname, base, size)` in `x0..x3`; 56-byte entry in stock's 64-entry saved-node array. |
| Linux `fdt_init_reserved_mem` | `0xffffff8009c83cac` | `void(void)`; second pass allocates saved size-only entries and initializes callbacks. |
| Linux `__reserved_mem_alloc_size` | `0xffffff8009c83f08` | `(node, uname, &base, &size)`; parses `size`, `alignment`, `no-map`, and `alloc-ranges`. |

The LK caller/dataflow is static candidate evidence, not proof of #103 branch
selection. Symbol addresses and function behavior are also indexed in
`early-boot/lk-handoff-function-map-20261130.md` and
`early-boot/arm64-memory-handoff-review-20261201.md`.
The reviewed LK helper emits mblock rows through `reg`; do not attribute the
two size-only DRAM-rank dummy-read nodes or the `/memory/reg` extent change to
this helper without locating their separate writer(s).

## Reserved-memory count inference and limits

The eleven warning lines mean the #103 kernel attempted at least eleven
`fdt_reserved_mem_save_node()` calls after its 32-entry table was full. If the
retained warning sequence is complete and there were exactly 32 successful
earlier saves, that is 43 total save attempts. That count matches the separate
live stock DT inventory (32 fixed `reg` plus 11 `size` children), but it does
not identify node names or prove the exact #103 final FDT. The nine dynamic
children in the rebuild candidate do not explain all eleven warnings by
themselves. A concrete two-node difference exists in a separate factory-kernel
capture: the 11/25 final live DT has two additional
`reserve-memory-dram_r0_dummy_read` / `reserve-memory-dram_r1_dummy_read`
children, while that run's LK log reports two DRAM ranks. Both exact node-name
strings are also present in the LK core at file offsets `0x0bcdbc` and
`0x0bcde4` (mapped addresses `0x460bcdbc` and `0x460bcde4`). A bounded Ghidra
xref query did not identify a writer; coverage is incomplete, so do not claim
these strings are consumed by `FUN_4603e920` or any other specific function.

If the #103 candidate's nine size-only children, 32 mblock fixed entries, and
these two rank nodes all reached its final scan, they would total 43 save
attempts and produce eleven overflow warnings with a 32-entry table. This is
now a concrete count reconciliation supported by the separate 11/25 tree and
the LK literals, but it is still not proof for #103: its LK log and final FDT
are not retained, and the 11/25 capture is a different boot. Exact #103 node
identity still requires final-FDT evidence. String locations and snapshot:
`early-boot/lk-dram-dummy-read-string-xref-review-20261206.md`.

The reported `0K cma-reserved` is a #103 runtime fact and should not be
confused with the factory-kernel 11/25 CMA pools. The early warning sequence
does not reveal any dynamic node's assigned physical base. Do not copy the
11/25 final DT or the 11/29 static-gate map onto #103.

## Audit consequence

Closed for #103: kernel identity, reported memory total, the DTB/DTBO selector
values, and the reserved-memory table overflow events. The contrast with the
retained rebuild candidate is not exact-image proof. Still open: exact flashed image bytes,
exact FDT passed in Linux x0, LK branch/runtime fixup path, identities of the
overflowed nodes, allocator bases, and numerical memblock state. Evidence is
from #103's retained pstore plus the separately identified rebuild candidate;
the two artifact classes are not being treated as one exact image. No build,
test, reboot, device operation, or flash was performed.

## Factory LK-final memory/initrd extent as a bounded comparator — 2026-12-08

The separate 2026-11-25 same-device stock capture now supplies an observed LK-final FDT: `diagnostics/alpine-stock-20261125/live.dtb` (SHA-256 `335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231`). Its `/memory/reg` is `<0 0x40000000 3 0>` (12 GiB); `/chosen` contains `linux,initrd-start=0x51100000` and exclusive `linux,initrd-end=0x5156a30c`; `/reserved-memory/mblock-16-pstore/reg` is `0x48090000` size `0xe0000`. The official offline base-plus-DTBO FDT instead has a 998-MiB `/memory/reg` and no initrd start property. This directly demonstrates LK's final-tree fixups in that stock run and explains why an offline FDT cannot be compared to Linux's memory report as-is.

The #103 pstore's `12228908K` total managed memory and successful initrd unpack are consistent with that 12-GiB same-device handoff. This narrows the risk: the observed LK path produces adequate memory/initrd/pstore state in the stock control and #103 independently proves a usable external initrd, while #103's exact FDT and numerical bounds remain unavailable. The exact LK `fdt_memory_append` / `/chosen` writer and runtime path are still not assigned from the core; related strings alone are not code-reference evidence. No build, test, reboot, device operation, or flash was performed.
