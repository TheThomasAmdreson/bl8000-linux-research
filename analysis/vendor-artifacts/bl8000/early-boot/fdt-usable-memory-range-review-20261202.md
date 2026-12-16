# ARM64 `linux,usable-memory-range` early-memory path review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `fdt_enforce_memory_region`: Image VA `0xffffff8009c2ff40..0xffffff8009c2ffa4`.
- `early_init_dt_scan_usablemem`: Image VA
  `0xffffff8009c302d0..0xffffff8009c303a8`; CFI thunk
  `0xffffff8009261f48`.
- Bounded raw instructions:
  `fdt-usable-memory-range-stock-disassembly-20261202.s`.
- Candidate source: `arch/arm64/mm/init.c::fdt_enforce_memory_region()` and
  its local `early_init_dt_scan_usablemem()` callback.

## Image-derived callback contract

The callback receives `(node_offset, uname, depth, data)` in `x0..x3`; `data`
points to a zero-initialized stack `struct memblock_region`. It ignores nodes
unless `depth==1` and `uname` equals exactly `chosen` (it does not accept
`chosen@0`). On the chosen node it looks up `linux,usable-memory-range`. A
missing property or a property length smaller than the sum of root address
and size cell counts returns 1, ending this flat-tree scan without setting
`reg.size`. Otherwise it decodes base using `dt_root_addr_cells`, then size
using `dt_root_size_cells`, stores them to the supplied region, and returns 1.
The length comparison in both Image and source is bytes-versus-cell-count as
written (`len < addr_cells + size_cells`); it is not silently normalized to a
byte count here.

`fdt_enforce_memory_region` zeroes the temporary region, calls
`of_scan_flat_dt(early_init_dt_scan_usablemem, &reg)`, and invokes
`memblock_cap_memory_range(reg.base, reg.size)` only when `reg.size != 0`.
Therefore an absent property or zero decoded size leaves the initial memory
map unchanged at this stage. A nonzero range caps the memory/reserved map
using the separately reviewed exact Image implementation in
`memblock-cap-memory-range-review-20261202.md`. This path runs at the start
of `arm64_memblock_init`, before physical-address-size trimming, memstart
selection, initrd accessibility checks, and kernel/initrd reservations.

The active 4.19.191 source follows the same callback guards, property read,
field writes, scan termination and conditional cap operation. No source
mismatch was identified in this bounded path.

## #103 attribution limit

The archived #103 build-output FDT
(`build/independent-kernel103-force-vbus/dtb-usb2-only.fdt`, SHA-256
`356fddc0fad696845234905d74e5858b247eb1209282598f56b19d2b7f463272`) returns
`FDT_ERR_NOTFOUND` for `/chosen/linux,usable-memory-range`; the retained
Android live DT also has no such property. However, that candidate FDT is not
byte-attributed to the flashed #103 image/final LK handoff, so the absence
cannot be promoted to a #103 runtime fact. No numeric #103 cap range or
resulting memblock map can be claimed. This review closes only the exact stock
parser/control-flow contract. No build, test, boot, flash, or device operation
was performed.
