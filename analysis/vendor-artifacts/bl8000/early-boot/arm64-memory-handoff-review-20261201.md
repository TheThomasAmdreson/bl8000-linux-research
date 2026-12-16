# ARM64 `setup_arch()` and memory handoff review

Scope: compare the reconstructed Linux 4.19.191 ARM64 early-memory source with the exact factory Image. This is a static review only. It does not prove that #103 received the same flattened tree as the saved Android capture.

## Artifact and entry

- Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`
- SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Listing: `early-boot/arch-memory-time-init.s`
- KALLSYMS: `early-boot/setup-arch-kallsyms-20261201.txt`, generated from all 168,096 symbols; marker offsets recompute exactly for this Image.
- `setup_arch`: Image offset `0x01bacf10`, runtime symbol address `0xffffff8009c2cf10`.
- AArch64 C ABI: `x0` is `char **cmdline_p`. The function stores `boot_command_line` through this pointer. Do not treat this entry argument as the FDT: the FDT is held separately in `__fdt_pointer`, installed by the assembly entry path from the preserved boot argument `x0`.

## Observed stock ordering

At `0x1bacf10`, the Image initializes `init_mm` bounds, stores the command-line pointer, then calls the early setup helpers. The visible call sequence in `0x1bacf5c..0x1bad070` is:

1. `0x1bb0f9c`: `early_fixmap_init` (exact KALLSYMS).
2. `0x1bc7b00`: `early_ioremap_setup` (exact KALLSYMS). The separate `early_ioremap_init` symbol at `0x1bb03a8` is a no-argument wrapper that calls this helper; at the `setup_arch` site the compiler emits the direct helper call.
3. `0x1bad0e8`: `setup_machine_fdt` (exact KALLSYMS); x0 is loaded from the global FDT pointer slot before the call.
4. `0x1baa568`: `parse_early_param` (exact KALLSYMS); followed by DAIF restore, `cpu_uninstall_idmap`, and the Xen/EFI setup calls.
5. `0x1bafce4`: `arm64_memblock_init` (exact KALLSYMS).
6. `0x1bb06d4`: `paging_init()` (exact KALLSYMS).
7. `0x1c02d1c`: `unflatten_device_tree()` (exact KALLSYMS).
8. `0x1baffa4`: `bootmem_init()` (exact KALLSYMS).
9. `0x1bad248`: `request_standard_resources` (exact KALLSYMS).

The subsequent `setup_arch()` tail discovers CPUs and warns if preserved `x1-x3` violate the ARM64 boot protocol. Exact symbol rows for `early_ioremap_reset` (`0x1bc7aec`), `smp_init_cpus` (`0x1bae7f4`), `smp_build_mpidr_hash` (`0x1bad42c`), and `psci_dt_init` (`0x1bfff2c`) are in the KALLSYMS extract. In the current reconstruction source, the stock `early_ioremap_reset()` call is now unwrapped by the experimental RAM-log prepare/resume hooks; the hooks and ramoops stop call have been removed from the active source/Kbuild path.

## Memory/reserved-memory boundary

The available stock C source orders the key operations in `arm64_memblock_init()` as follows: apply `linux,usable-memory-range`; remove ranges outside the supported physical/linear map; restore/reserve the loaded kernel and (if enabled/present) initrd; call `early_init_fdt_scan_reserved_mem()`; then reserve crashkernel/elfcorehdr and CMA, and enable memblock resize. `bootmem_init()` derives PFN bounds from memblock, runs early memtest, initializes NUMA/sparse memory/zones, and emits the memblock dump. The KALLSYMS extraction resolves `arm64_memblock_init` exactly to Image offset `0x1bafce4` and `early_init_fdt_scan_reserved_mem` to offset `0x1c01c94` (runtime address `0xffffff8009c81c94`).

Other exact memory-related identities: `fdt_init_reserved_mem=0x1c03cac`, `reserve_memblock_reserved_regions=0x1bacdf0` (with the compiler-generated `.cfi_jt` alias at `0x11f2474`), and `request_standard_resources=0x1bad248`. The latter two are separate from `arm64_memblock_init`: the `arch_initcall`-level-3 function `reserve_memblock_reserved_regions()` later splits `/proc/iomem` standard RAM resources around already-reserved ranges; it does not create the FDT reservations. `setup_machine_fdt(phys_addr_t dt_phys)` takes the FDT physical address in x0. `early_init_fdt_scan_reserved_mem(void)` and `fdt_init_reserved_mem(void)` have no C arguments; the exact binary entries are recorded in `memory-handoff-kallsyms-20261201.txt`.

| Symbol | Image offset | C signature / AArch64 argument | Reconstructed role |
|---|---:|---|---|
| `setup_arch` | `0x01bacf10` | `void setup_arch(char **cmdline_p)`; x0 = `cmdline_p` | Architecture setup and ordered early calls. |
| `setup_machine_fdt` | `0x01bad0e8` | `void setup_machine_fdt(phys_addr_t dt_phys)`; x0 = physical FDT address | Maps/validates the flat tree and establishes early DT state. |
| `arm64_memblock_init` | `0x01bafce4` | `void arm64_memblock_init(void)` | Applies usable-memory cap, architecture limits and fixed early reservations, including FDT reserved-memory scan. |
| `early_init_fdt_scan_reserved_mem` | `0x01c01c94` | `void early_init_fdt_scan_reserved_mem(void)` | Reserves FDT `/memreserve/` entries, scans `/reserved-memory`, then initializes saved regions. |
| `fdt_init_reserved_mem` | `0x01c03cac` | `void fdt_init_reserved_mem(void)` | Checks overlap and initializes each saved node or allocates its `size`-based region. |
| `bootmem_init` | `0x01baffa4` | `void bootmem_init(void)` | Derives PFN range from memblock and initializes early memory zones. |
| `request_standard_resources` | `0x01bad248` | `static void request_standard_resources(void)` | Creates iomem resources from memblock memory regions and nests kernel resources. |
| `reserve_memblock_reserved_regions` | `0x01bacdf0` | `static int reserve_memblock_reserved_regions(void)`; initcall return | Later adds reserved subranges under standard RAM iomem resources. |

The `setup_arch()` function's remaining relevant entries are `paging_init=0x01bb06d4`, `unflatten_device_tree=0x01c02d1c`, `early_ioremap_reset=0x01bc7aec`, `smp_init_cpus=0x01bae7f4`, and `smp_build_mpidr_hash=0x01bad42c`. Every listed offset uses Image base `0xffffff8008080000`; the full exact KALLSYMS output is retained in `setup-arch-kallsyms-20261201.txt`.

### Instruction-level source correspondence

Bounded lists: `arm64-memblock-init.s` (`0x1bafce4..0x1baff40`) and `early-init-fdt-scan-reserved-mem.s` (`0x1c01c94..0x1c01d44`). The stock entry `arm64_memblock_init` directly calls exact KALLSYMS `fdt_enforce_memory_region` at `0x1baff40`, then performs `memblock_remove(1ULL << 48, ULLONG_MAX)` (x0=`0x0001000000000000`, x1=`-1`). It derives the aligned `memstart_addr`, removes uncovered RAM, applies memory-limit/initrd branches, reserves the kernel and initrd, then calls `early_init_fdt_scan_reserved_mem` at `0x1c01c94`. The listing resolves helper calls to `memblock_remove=0x363bac`, `memblock_add=0x363b14`, `memblock_reserve=0x363de8`, `dma_contiguous_reserve=0x1bb8490`, and `memblock_allow_resize=0x1bc68f4` (all Image offsets; see `memory-call-kallsyms-20261201.txt`).

The exact `early_init_fdt_scan_reserved_mem()` body checks the `initial_boot_params` pointer, iterates FDT `/memreserve/` entries and reserves each nonzero range, calls flat-tree scan for `/reserved-memory`, calls `fdt_init_reserved_mem()`, and returns. The matching C source follows this sequence. No changed algorithm was needed in `arch/arm64/mm/init.c`, `drivers/of/fdt.c`, or `drivers/of/of_reserved_mem.c`; only the proven 64-entry table limit differed from the prior reconstruction and is now corrected.

## Reserved-node capacity: candidate runtime versus stock

### Same-capture stock LK allocation versus Linux resources

The current 2026-11-30 stock capture includes both `pl_lk.txt` and `/proc/iomem` (`README.md`/`capture-index.txt` attribute them to the same running `4.19.191+ #1` capture). LK reserves `dtb_kernel_addr_mb` at `0x47c80000` with size `0x80000`, kernel destination at `0x40080000` with size `0x7c00000`, and ramdisk destination at `0x51100000` with size `0x4000000`. It logs real kernel payload size `0x00d4889a` and jumps to the kernel/ramdisk bases.

The matching Linux resource view reports kernel code beginning at `0x40080000`, kernel data later in the same broad LK destination, initrd-reserved memory beginning at `0x51100000`, and a nested reserved range beginning at `0x47c80000` with end `0x47cbefff`. These are Linux's resource extents, not a direct dump of the whole LK reservation/workspace table. This same-capture address match strengthens the normal-stock LK→Linux memory base attribution. It does not identify the producer of the `0x47c80000..0x47cbefff` Linux reservation or supply the final FDT bytes/pointer. It is not a numeric memory map for #103. Full offsets, hashes and caution: `early-boot/stock-lk-linux-memory-crosscheck-20261201.md`.

The same live stock device exposes `/sys/firmware/fdt` metadata as 254,202 bytes. Exact Image `of_fdt_raw_init` (`0x01c02e18`; late-initcall descriptor `0x01cb9e98`) sets this bin-attribute size from `fdt_totalsize(initial_boot_params)` after validating the blob CRC; its raw read function copies directly from `initial_boot_params`. Therefore the current factory FDT totalsize is observed as `0x3e0fa`, even though SELinux denies reading its bytes from the Magisk shell. The separate 2026-11-23 DT snapshot is 254,206 bytes and has matching initrd start/end values; it is not interchangeable with the current `0x3e0fa` blob. Exact listings and shell limitations: `early-boot/stock-lk-linux-memory-crosscheck-20261201.md`, `early-boot/of-fdt-raw-init-stock-image-disassembly-20261201.s`.

The retained #103 `console-ramoops-0` in `diagnostics/pstore-after-independent-boot.txt` (SHA-256 `2713b07868b5bcd3042c384bf029d31e68d14f1818113908dce19b54f321f2cd`) records the exact line `OF: reserved mem: not enough space all defined regions.` eleven times at uptime 0.000 s; `diagnostics/usb103-success-20261126.md` attributes this console to build `4.19.191-bl8000-usb103-force-vbus #103`. The retained experiment-103 baseline source at `sources/linux-4.19.191-kernel103-baseline/linux-4.19.191-kernel70-usb/drivers/of/of_reserved_mem.c` has `MAX_RESERVED_REGIONS=32` (SHA-256 `d5b117d3e9ed944bb39572a7ebaf72fea2d9be1089a369284c56348fef77ebba`); its `fdt_reserved_mem_save_node()` returns without storing each node after the table fills. This baseline + runtime diagnostic supports, but does not prove, that the #103 binary used the 32-entry implementation: the exact flashed kernel payload/source mapping was not retained. Thus #103's Linux run reached memory initialization while its DT caused at least eleven region-save overflows. The likely count is at least 43 save attempts if the table started empty and each node was visited once, but this count is an inference from source + log, not a recovered #103 FDT inventory. This is runtime evidence for #103 only.

The exact factory Image also contains the same diagnostic string and KALLSYMS symbols `fdt_reserved_mem_save_node=0x1c03c5c` and `early_init_fdt_scan_reserved_mem=0x1c01c94`. `fdt_reserved_mem_save_node` ABI is `(unsigned long node, const char *uname, phys_addr_t base, phys_addr_t size)` in `x0-x3`. Its body (`early-boot/fdt-reserved-mem-save-node.s`) loads the 32-bit count from `reserved_mem_count=0xffffff800a865190`, compares it to `0x40`, logs and returns on equality, otherwise computes `reserved_mem + count * 0x38`, stores the four fields, and increments the count. KALLSYMS places `reserved_mem=0xffffff800a864390`; its `0xe00` extent is 64 × 56 bytes and ends exactly at the count variable. This proves the stock limit is **64**. The active reconstruction source `sources/linux-4.19.191-stock-reconstruction/drivers/of/of_reserved_mem.c` now also defines 64 (SHA-256 `26f92db67523f00c6e7561c922491f5da013bdb551f41c123887a36da80e2c4e`). For the same FDT with 43 save attempts, stock would not hit this cap; whether #103 and stock received the same exact tree remains unknown.

## Candidate input tree versus captured runtime tree

The reproducible #103 build script takes its DTB from the USB2-only #88 package. The materialized input `build/independent-kernel103-force-vbus/dtb-usb2-only.fdt` is 189,861 bytes, SHA-256 `356fddc0fad696845234905d74e5858b247eb1209282598f56b19d2b7f463272`, and has 9 children under `/reserved-memory`; all 9 are `size`-based save entries. The package-check DTB is the 64-byte MediaTek wrapper plus that FDT (189,925 bytes; SHA-256 `194ac82b86c2f34058138f03494e539d358e2bd6c3816ce13d0920d0160f9167`). The exact flashed #103 boot image was not retained byte-for-byte in this build directory; the session record gives a different hash than the later equivalent rebuild, so this is a reproducible candidate input, not cryptographic proof of the exact #103 payload.

The separate Android live runtime capture `diagnostics/hardware/device-tree-live.dtb` (SHA-256 `44f29a20fca188932955bf6db6ec6699462e32cd5aaf40ea0cc809b2f254d854`) has 44 `/reserved-memory` children: the same 9 `size`-based nodes, 32 `mblock-*` `reg` nodes, `zone-movable-cma-memory`, and two additional DRAM dummy-read `size` nodes. Of those, exactly 43 have `reg` or `size` and enter the save/registration flow; the lone node with neither is `zone-movable-cma-memory`. This is a different capture, not #103's FDT. The #103 candidate pstore's eleven overflows at capacity 32 imply at least 43 save attempts in that run. The arithmetic matches the live capture exactly: 32 `mblock` + 11 `size` nodes = 43 eligible records; 43 − 32 slots = 11 overflows. That is strong evidence the final #103 tree had this same reserved-memory inventory, but it is still a correlation because the exact #103 final FDT is not available. If so, the stock 64-entry table would accept all 43 records with 21 slots remaining. The 9-node reproducible package alone cannot explain the #103 warnings; if it was the exact input, 34 additional saveable entries would have been introduced before Linux scanned the final tree.

The retained live-DTB inventory has now been decoded field-by-field using the root's `#address-cells=2` and `#size-cells=2`: all 32 fixed `reg` extents (inclusive ends), all 11 dynamic `size`/alignment/alloc-ranges specifications, each `no-map` property, and each compatible string are recorded in `early-boot/reserved-memory-live-dtb-inventory-20261201.md`. No fixed-range overlap was reported by the inventory generation. Dynamic physical addresses are deliberately not assigned: they depend on the final memblock state and allocation order. This gives a reproducible exact map for that retained snapshot while leaving #103 attribution open.

This is a source-level interpretation corroborated by the local stock disassembly slices `reserved-mem-scan.s` and `reserved-mem-init.s`; those slices contain FDT property iteration and range decoding, but their local helper addresses are not sufficient by themselves to establish which runtime nodes or ranges were present. No numeric #103 memory/reservation map is inferred here.

## Exact Image control-flow cross-check — 2026-12-02

The three central early FDT/memory routines were re-extracted from the
SHA-verified factory Image and decoded from a temporary ELF wrapper whose
32,860,160-byte `.data` payload was verified byte-identical to the Image.
The bounded instruction listings are:

- `setup-machine-fdt-stock-disassembly-20261202.s`:
  `setup_machine_fdt`, Image offsets `0x1bad0e8..0x1bad247`.
- `arm64-memblock-init-stock-disassembly-20261202.s`:
  `arm64_memblock_init`, Image offsets `0x1bafce4..0x1baff3c`.
- `early-init-fdt-scan-reserved-mem-stock-disassembly-20261202.s`:
  `early_init_fdt_scan_reserved_mem`, Image offsets `0x1c01c94..0x1c01d40`.

Direct calls and branch structure match the active 4.19.191 candidates:

| Factory Image routine | Observed call/branch map | Active source correspondence |
|---|---|---|
| `setup_machine_fdt(dt_phys)`; `x0=physical FDT` | At `0x1bad14c` calls the Image symbol `fixmap_remap_fdt` with `x0=dt_phys`, `x1=&local_size`, `x2=PAGE_KERNEL_RO`; its null result enters diagnostic + permanent `yield` loop. The caller then explicitly calls `memblock_reserve(dt_phys,local_size)` at `0x1bad160`, followed by `early_init_dt_scan(dt_virt)` at `0x1bad168`; false result takes the same fatal path. On success calls `of_flat_dt_get_machine_name`; absent name returns quietly, otherwise logs model and calls `dump_stack_set_arch_desc`. | `arch/arm64/kernel/setup.c::setup_machine_fdt`; `arch/arm64/mm/mmu.c::__fixmap_remap_fdt` behavior and `fixmap_remap_fdt` wrapper semantics; `drivers/of/fdt.c::early_init_dt_scan`. Exact targets: the KALLSYMS-named `fixmap_remap_fdt` entry is `0xffffff8009c31164`, `memblock_reserve=0xffffff80083e3de8`, `early_init_dt_scan=0xffffff8009c82cf4`, `of_flat_dt_get_machine_name=0xffffff8009c821f4`, and `dump_stack_set_arch_desc=0xffffff8009c9b1c8`. The emitted call ABI/body differs from the source wrapper prototype and is detailed below; do not infer the prototype from this symbol name alone. |
| `arm64_memblock_init()` | Calls `fdt_enforce_memory_region`; removes memory at/above `1<<48`; derives aligned `memstart_addr`; removes inaccessible ranges and conditionally raises the base; processes `memory_limit`, initrd accessibility/re-add/reserve, and `CONFIG_RANDOMIZE_BASE`; reserves the kernel and initrd; calls `early_init_fdt_scan_reserved_mem` at `0x1bafea8`; selects the DMA physical limit, reserves crashkernel/ELF core header, computes `high_memory`, then calls `dma_contiguous_reserve`. A failed initrd accessibility check warns and clears `initrd_start`; it is not a fatal branch. | `arch/arm64/mm/init.c::arm64_memblock_init`. Resolved direct helpers include `fdt_enforce_memory_region=0xffffff8009c2ff40`, `memblock_remove=0xffffff80083e3bac`, `memblock_add=0xffffff80083e3b14`, `memblock_reserve=0xffffff80083e3de8`, `memblock_end_of_DRAM=0xffffff80083e4518`, `memblock_mem_limit_remove_map=0xffffff8009c4681c`, and `dma_contiguous_reserve=0xffffff8009c38490`. The FDT-reserved call target is exact KALLSYMS `0xffffff8009c81c94`. |
| `early_init_fdt_scan_reserved_mem()` | Returns immediately if `initial_boot_params` is null. Otherwise loops over `fdt_get_mem_rsv(blob,n,&base,&size)`; each nonzero size calls `early_init_dt_reserve_memory_arch(base,size,0)`. On the terminating zero-size entry, calls `of_scan_flat_dt(__fdt_scan_reserved_mem,NULL)` and then `fdt_init_reserved_mem`; return values of these void-path calls are not tested here. | `drivers/of/fdt.c::early_init_fdt_scan_reserved_mem`; callback is the exact stock `__fdt_scan_reserved_mem`, and the existing source candidate has the same operation order. `fdt_get_mem_rsv=0xffffff8009226e58`, `early_init_dt_reserve_memory_arch=0xffffff8009c81d44`, `of_scan_flat_dt=0xffffff8009c81d64`, and `fdt_init_reserved_mem=0xffffff8009c83cac`. |

This direct-call and branch review closes the previously listed bounded-CFG
item for these three functions at the raw-instruction level. It does **not**
close their entire transitive dependency trees (including every helper's
internal error behavior), prove exact source/compiler equivalence outside the
reviewed spans, or identify the exact final FDT bytes/pointer used in #103.
The latter remains a runtime-provenance gap, not something static disassembly
can fill in.

### FDT fixmap helper: exact ABI and symbol-name caveat

The bounded listing `fixmap-remap-fdt-stock-disassembly-20261202.s` covers
the Image entry at offset `0x1bb1164..0x1bb1267`. Although exact KALLSYMS names
that entry `fixmap_remap_fdt`, the emitted call from `setup_machine_fdt` passes
three arguments (`dt_phys`, `&size`, `PAGE_KERNEL_RO`), and the body returns a
mapped pointer while writing the FDT total size through its second argument
(`x1`). That ABI
and body match the source-level `__fixmap_remap_fdt(phys_addr_t,int *,pgprot_t)`
helper, not the one-argument source-level `fixmap_remap_fdt(phys_addr_t)`
wrapper. The source-level wrapper's remaining operation—reserve the original
physical FDT range—is emitted in the caller at Image offset `0x1bad160`,
immediately after the mapping call. Thus the source-level effect/order is
mapping (including the inner helper) then `memblock_reserve`, while the
machine-code boundary splits the reserve into `setup_machine_fdt` and labels
the 3-argument mapper as `fixmap_remap_fdt`. This is an observed ABI and
call-site layout; assigning a particular ThinLTO/linker transformation as its
cause remains an inference.

The Image helper's branch map matches `__fixmap_remap_fdt` in active
`arch/arm64/mm/mmu.c`:

- Reject physical address zero and addresses not aligned to 8 bytes; return
  null without touching the output size.
- Compute the within-2-MiB physical offset, align the physical base down to
  2 MiB, and map the first 2-MiB chunk at the fixed FDT virtual base using
  `PAGE_KERNEL_RO` through exact KALLSYMS `__create_pgd_mapping` at VA
  `0xffffff8008223064`. The observed call ABI is
  `x0=init_mm+0x48` (`init_mm.pgd`), `x1=round_down(dt_phys,2 MiB)`,
  `x2=fixed FDT virtual base`, `x3=2 MiB`, `x4=PAGE_KERNEL_RO`,
  `x5=NULL`, `x6=NO_CONT_MAPPINGS (2)`; the extension call keeps the same
  bases/protection/flags and supplies the rounded-up mapping span in `x3`.
- Check the mapped big-endian FDT magic (`0xd00dfeed`); invalid magic returns
  null. Read and byte-swap `totalsize`, store it through the size pointer, and
  reject sizes greater than `0x200000`.
- If physical offset plus total size exceeds 2 MiB, round that span up to the
  next 2-MiB boundary and extend the same mapping; otherwise retain the first
  chunk. Return `fixed_virtual_base + physical_offset`.

This helper performs only the early mapping/header checks. The subsequent
`early_init_dt_scan()` performs the stronger FDT verification and early
chosen/root/memory parsing. No claim is made here about #103's actual physical
FDT address or final blob bytes.

### Early FDT verify and initial node-scan callbacks

Two short exact Image listings close the next layer:
`early-init-dt-verify-stock-disassembly-20261202.s` covers
`early_init_dt_verify` (`0x1c02c54..0x1c02caf`), and
`early-init-dt-scan-nodes-stock-disassembly-20261202.s` covers
`early_init_dt_scan_nodes` (`0x1c02cb0..0x1c02cf3`). Both match
`drivers/of/fdt.c` in the active reconstruction:

- `early_init_dt_verify(params)` returns false for a null pointer or nonzero
  `fdt_check_header(params)`. On a valid header it writes `params` to the
  `initial_boot_params` global at VA `0xffffff800a864380`, reads and byte-swaps
  `fdt_totalsize`, computes `crc32_be(~0, params, totalsize)` through exact
  KALLSYMS `crc32_be=0xffffff80086641d0`, stores `of_fdt_crc32` at
  `0xffffff800a864388`, and returns true. Exact `fdt_check_header` target is
  `0xffffff8009226264`.
- `early_init_dt_scan_nodes()` calls `of_scan_flat_dt` three times without
  checking per-scan return values: callback `early_init_dt_scan_chosen.cfi_jt`
  (`0xffffff8009261f28`) with `x1=&boot_command_line` (global VA
  `0xffffff8009d28271`); then `early_init_dt_scan_root.cfi_jt`
  (`0xffffff8009261f3c`) with null data; then
  `early_init_dt_scan_memory.cfi_jt` (`0xffffff8009261f34`) with null data.
  All calls target exact `of_scan_flat_dt=0xffffff8009c81d64`.

The CFI thunk addresses, callback order and data arguments are direct Image
observations resolved using the exact factory KALLSYMS. This closes the
bounded verification/node-scan sequence; it does not enumerate the final
FDT's actual chosen properties or memory nodes for #103.

### Reserved-memory scan and initialization closure

The next pass decoded the full bounded stock call chain, using the exact Image
KALLSYMS ranges and listings `reserved-memory-callback-and-reg-stock-disassembly-20261202.s`,
`early-init-dt-reserve-memory-arch-stock-disassembly-20261202.s`,
`reserved-memory-init-stock-disassembly-20261202.s`, and
`reserved-memory-alloc-stock-disassembly-20261202.s`:

- `__fdt_scan_reserved_mem` (`0xffffff8009c81e70`, CFI thunk
  `0xffffff8009261f20`) accepts only the depth-1 `reserved-memory` root once.
  It checks that `/reserved-memory` has matching `#address-cells`,
  `#size-cells`, and a `ranges` property. Unsupported root format logs and
  ends this scan. It skips unavailable children. A child with `reg` is passed
  to `__reserved_mem_reserve_reg`; if `reg` is absent and a `size` property
  exists, the node is saved for deferred allocation. Other children are
  ignored.
- `__reserved_mem_reserve_reg` (`0xffffff8009c82f54`) returns `-ENOENT` when
  `reg` is absent, `-EINVAL` for tuple lengths not divisible by
  `(root_addr_cells + root_size_cells) * 4`, and otherwise decodes every
  base/size tuple. Nonzero sizes call
  `early_init_dt_reserve_memory_arch(base,size,no_map)`. It logs each reserve
  result and saves only the first tuple's node/name/base/size for the later
  reserved-memory init pass. The root validator is
  `__reserved_mem_check_root` at `0xffffff8009c82e90`.
- `early_init_dt_reserve_memory_arch` (`0xffffff8009c81d44`) dispatches
  `nomap=true` to `memblock_remove(base,size)` and otherwise to
  `memblock_reserve(base,size)`. The `/memreserve/` loop passes false; a
  reserved-memory child's `no-map` property selects the remove path.
- `fdt_init_reserved_mem` (`0xffffff8009c83cac`) first sorts/checks saved
  regions for overlap, then iterates `reserved_mem` at VA
  `0xffffff800a864390`, with 56-byte records and count at
  `0xffffff800a865190`. Each record reads `phandle`, falling back to
  `linux,phandle`, and converts the FDT cell value. A zero-sized record runs
  `__reserved_mem_alloc_size`; only a successful allocation proceeds to
  `__reserved_mem_init_node`. Fixed-size records proceed directly to node
  initialization. The factory save routine at `0xffffff8009c83c5c` bounds the
  table at 64 entries before indexing; `64 * 56 = 0xe00`, matching the
  observed array/count adjacency. This independently corroborates the
  reconstruction's `MAX_RESERVED_REGIONS=64` correction.
- `__reserved_mem_alloc_size` (`0xffffff8009c83f08`) parses `size`, optional
  `alignment`, `no-map`, and `alloc-ranges`. It rejects malformed property
  lengths, raises alignment for the enabled reusable `shared-dma-pool` CMA
  case, tries each allocation window in order, and returns `-ENOMEM` if no
  nonzero base is obtained. Its architecture allocator at
  `0xffffff8009c83bf0` calls `__memblock_alloc_base`, rejects a result below
  the requested start (freeing that allocation), writes the base output, then
  removes the range for `no-map`. `__reserved_mem_init_node` at
  `0xffffff8009c84208` walks the stock reserved-memory match table in
  0xc8-byte entries, compares each compatible string, and invokes the matching
  init callback indirectly; a zero callback return ends the search.
- `__rmem_check_for_overlap` sorts records by base/end via stock `sort` and
  `__rmem_cmp`; adjacent overlaps are reported, not rewritten here.

Argument/field map recovered from the AArch64 call sites: the scan callback
receives `(node_offset, uname, depth, data)` in `x0..x3`; the `reg` helper
receives `(node_offset, uname)`; `fdt_reserved_mem_save_node` receives
`(node_offset, uname, base, size)`; `__reserved_mem_alloc_size` receives
`(node_offset, uname, &base, &size)`; and its architecture allocator receives
`(size, align, start, end, nomap, &res_base)` in `x0..x5`. The node-init
callback receives the saved `struct reserved_mem *`. Selected KALLSYMS names,
CFI thunk and data globals are retained in
`reserved-memory-kallsyms-20261202.txt`.

The source candidate in `drivers/of/fdt.c` and `drivers/of/of_reserved_mem.c`
has the same scan order and branches in these reviewed functions, including
capacity 64, first-tuple save behavior, `no-map` handling, and deferred
`size` allocation. This is bounded static control-flow parity, not proof of
the actual #103 node set or resulting dynamic physical addresses. The exact
KALLSYMS identity and cross-references were decoded from the SHA-verified
Image with `analysis/scripts/extract_bl8000_kallsyms.py`; the attempted
REA/Ghidra function dossier hit the MCP client's 450-second tool deadline and
returned no dossier, so no Ghidra CFG evidence is claimed for this pass.
The stock config also has `COMPACTION=y`, `CMA=y`, `DMA_CMA=y`, 16 MiB
default CMA, `CMA_ALIGNMENT=8`, and seven CMA areas. These selectors were
missing from the small reconstruction defconfig, which also explicitly
disabled compaction; they have now been restored in
`arch/arm64/configs/bl8000_initramfs_defconfig`. Its generated `.config` has
not been regenerated or checked in this pass.

### Stock reserved-memory init callback table: bounded callback review

The first version of this review left compatible-specific callbacks open.
That status was superseded by
`reserved-memory-cma-dma-callback-review-20261202.md` for the two
`shared-dma-pool` entries and by the vendor callback reviews/recovery map for
the other callback bodies at their documented bounded scopes. The body of
`__reserved_mem_init_node` walks a 14-entry table at VA
`0xffffff8009d35798..0xffffff8009d36287`, with 0xc8-byte
`struct of_device_id` entries; it compares the compatible and indirectly calls
the callback pointer at entry `+0xc0`. Direct byte decoding of the exact Image
table yields:

| Image table compatible | CFI callback pointer | implementation KALLSYMS entry |
|---|---:|---:|
| `shared-dma-pool` (CMA) | `0xffffff80092625b4` | `rmem_cma_setup` `0xffffff8009c38614` |
| `shared-dma-pool` (DMA) | `0xffffff80092625cc` | `rmem_dma_setup` `0xffffff8009c38770` |
| `removed-dma-pool` | `0xffffff80092625ac` | `removed_dma_setup` `0xffffff8009c387dc` |
| `mediatek,reserve-memory-mcupm_share` | `0xffffff80092625d0` | `mcupm_reserve_mem_of_init` `0xffffff8009c60d5c` |
| `mediatek,PICACHU` | `0xffffff80092625c8` | `picachu_reserve_mem_of_init` `0xffffff8009c628cc` |
| `mediatek,reserve-memory-scp_share` | `0xffffff80092625a8` | `scp_reserve_mem_of_init` `0xffffff8008928bc8` |
| `mediatek,reserve-memory-ccci_md1` | `0xffffff80092625bc` | `ccci_reserve_mem_of_init` `0xffffff800893c130` |
| `mediatek,reserve-memory-ccci_md2` | `0xffffff80092625bc` | same CCCI callback |
| `mediatek,reserve-memory-ccci_md3_ccif` | `0xffffff80092625bc` | same CCCI callback |
| `mediatek,reserve-memory-ccci_share` | `0xffffff80092625bc` | same CCCI callback |
| `mediatek,gz-log` | `0xffffff80092625b0` | `gz_log_context_init` `0xffffff8009c693c8` |
| `mediatek,reserve-memory-sspm_share` | `0xffffff80092625b8` | `sspm_reserve_mem_of_init` `0xffffff8009c6b460` |
| `mediatek,minirdump` | `0xffffff80092625c0` | `mini_rdump_reserve_memory` `0xffffff8008a4d608` |
| `mediatek,ion-carveout-heap` | `0xffffff80092625c4` | `ion_reserve_memory_to_camera` `0xffffff8009c843b8` |

The framework's table walk and callback selection are source-reviewed as
above; do not treat this inventory as proof of whole-module Image parity or
of callback success for a runtime FDT. The 2026-12-12 SSMR property spelling
and no-`alloc-ranges` branch are analyzed in
`ssmr-cma-alloc-range-name-image-fdt-review-20261212.md`.

The generic CMA, DMA, and removed-DMA paths plus all vendor callback owners
are now represented in the reconstruction tree;
the SCP and MCUPM callback owners have since been restored as donor subtrees,
and the PICACHU owner is present under base-power/EEM. CCCI is also restored
with its eCCCI consumer tree. GZ log, SSPM, ION and AEE/mrdump owners are also
restored with their factory selector paths. Callback bodies and registration
table reachability have been checked against the Image; this does not establish
whole-module Image parity or transitive compile/runtime dependency closure.
The curated symbol list is `reserved-memory-kallsyms-20261202.txt`; table
contents were decoded from Image file offsets derived from the same base and
verified SHA-256, while the callback body start/end addresses come from exact
KALLSYMS. This is direct stock evidence, not proof each node matched at runtime
in attempt #103.

#### `shared-dma-pool` CMA/DMA callbacks — instruction review 2026-12-02

`rmem_cma_setup(struct reserved_mem *rmem)` at Image `0x1bb8614` and
`rmem_dma_setup(rmem)` at `0x1bb8770` are now compared instruction-by-
instruction with `kernel/dma/contiguous.c` and `kernel/dma/coherent.c`.
The two same-compatible table entries are ordered CMA then DMA. CMA requires
`reusable`, rejects `no-map`, and checks both base/size against the 4 MiB
mask `0x3fffff`; it calls `cma_init_reserved_mem(base,size,0,name,&cma)`,
records the CMA interval through the factory arm64 DMA-MMU fixup table,
optionally selects
`linux,cma-default`, then stores ops/priv and returns 0. Errors match the
source (`-EINVAL` for property/alignment failures, helper error propagated).

The DMA callback rejects `reusable`; its `CONFIG_ARM` no-map/default-pool
branch is absent in the arm64 Image. On the remaining path it stores
`rmem_dma_ops`, logs base/size and returns 0. Since the reserved-memory
dispatcher continues on nonzero and stops on zero, a non-reusable pool
rejected by CMA can fall through to DMA, while a reusable pool accepted by
CMA stops at the first entry. This is path logic only; it does not identify
which nodes appeared in #103's unavailable final FDT.

The factory level-1 `dma_init_reserved_memory` initcall (`0x1cb8060`) is also
reconciled: on arm64, the only source assignment to its default-memory
pointer is inside the excluded `CONFIG_ARM` block, so the Image's body returns
`-ENOMEM` when the pointer is null. The error is an initcall result, not a
fatal early-boot branch; per-device DMA reserved-memory ops remain installed
by `rmem_dma_setup`. Exact listings and args/fields are in
`reserved-memory-cma-dma-callback-review-20261202.md`,
`rmem-cma-setup-stock-disassembly-20261202.s`, and
`rmem-dma-setup-stock-disassembly-20261202.s`. No build/device operation was
performed.

The removed-DMA callback is bounded at instruction level:
`removed_dma_setup(struct reserved_mem *rmem)` (`0xffffff8009c387dc`, CFI
thunk `0xffffff80092625ac`) stores the `removed_mem_ops` pointer to
`rmem->ops` at `+0x18`, logs the region base/size, and returns 0. The exact
listing is `removed-dma-setup-stock-disassembly-20261202.s`. Stock config has
`HAVE_GENERIC_DMA_COHERENT=y`; reconstruction now contains candidate
`kernel/dma/removed.c` and links `removed.o` under that selector, matching the
donor Kbuild. The active `dma_map_ops` declaration now includes the stock
`set_dma_mask`, `remap`, `unremap` and Android KABI-reserve slots; the Image
`removed_dma_ops` object at `0xffffff8009a0e470` has 0xc0-byte stride/size
consistent with that layout. The exact `removed_alloc`/`removed_free` bodies
read `device.removed_mem` at `device+0x2d8`; their region accesses establish
base=0, page_count=8, bitmap=0x10, mutex=0x18. `removed_alloc` follows the
donor's blocking-GFP gate, page rounding, 1 MiB alignment cap, bitmap claim,
`0x2222` no-map/skip-zeroing sentinel, and ioremap/zeroing branches. Raw
allocator/setup/release listings are `removed-dma-allocator-stock-disassembly-20261202.s`,
`removed-dma-setup-stock-disassembly-20261202.s`, and
`removed-dma-release-stock-disassembly-20261202.s`. Every raw function pointer
and slot is decoded in `removed-dma-ops-image-layout-20261202.txt`; this
confirms the exact 24-slot ABI, null optional callbacks/reserves, and the two
removed-pool CFI callbacks in `removed_mem_ops`.

The exact Image has two `rmem_dma_device_release` bodies at
`0xffffff80082c4e34` and `0xffffff80082c5208` (the latter is the removed-pool
callback selected by `removed_mem_ops`). Both store zero at device offset
`+0x2c8` (`device.dma_mem`) and return; neither clears `removed_mem` at
`+0x2d8`. Thus the donor's apparently odd `dev->dma_mem = NULL` release is
confirmed stock behavior. `rmem_dma_device_init` is at
`0xffffff80082c5108`; it assigns `removed_dma_ops` at device `+0x288`, stores
the `removed_region *` at `+0x30`, and conditionally writes `device.removed_mem`
at `+0x2d8`. The remaining `removed_dma_ops` tail was bounded in
`removed-dma-ops-tail-stock-disassembly-20261202.s`, with exact body starts:
`removed_mmap` `0xffffff80082c4ff8`, `removed_free`
`0xffffff80082c5000`, `removed_sync_single_for_device`
`0xffffff80082c5064`, `removed_sync_sg_for_cpu` `0xffffff80082c5068`,
`removed_sync_sg_for_device` `0xffffff80082c506c`, `removed_unremap`
`0xffffff80082c5070`, `removed_map_page` `0xffffff80082c5088`,
`removed_unmap_page` `0xffffff80082c5090`, `removed_map_sg`
`0xffffff80082c5094`, `removed_unmap_sg` `0xffffff80082c509c`,
`removed_sync_single_for_cpu` `0xffffff80082c50a0`, and `removed_remap`
`0xffffff80082c50a4`. Their bodies match donor intent: mmap returns `-ENXIO`;
page-map returns all-ones DMA error; page/SG unmap and syncs return without
action; SG-map returns zero; remap calls `ioremap_wc(handle,size)`; unremap
calls `iounmap`. `removed_free` tests attribute bit 4 before iounmap, then
locks the region mutex, clears the bitmap range derived from
`(handle-base)>>PAGE_SHIFT` and rounded size, and unlocks. This closes the
removed-ops tail at bounded instruction/control-flow level, without claiming
all compiler/source details or running a build. Across vendor callbacks,
all eight distinct bodies (MCUPM, PICACHU, SCP, CCCI, GZ log, SSPM,
minirdump, ION) have now been bounded and compared with donor source; CCCI's
one body is shared by four table rows. The minirdump callback has been
restored as a standalone `drivers/of/` adapter; its AEE/mrdump owner and
consumer tree is absent. The SCP callback owner and full donor subtree have
since been restored and wired through Kconfig/Kbuild; callback parity is
Image-bounded, while whole-module parity and transitive platform dependencies
remain open. The MCUPM callback owner and full donor subtree have also been
restored and wired through Kconfig/Kbuild; its callback is Image-bounded and
the selected `v2/` + `mt6853/` donor path matches the factory selectors, while
whole-module parity and transitive dependencies remain open. The PICACHU
callback owner is restored as part of the base-power/EEM tree, with the
factory `MACH_MT6877`/`MTK_PTPOD` selector path and callback bounded against the
Image; full EEM/base-power parity remains open. The CCCI callback owner and
`ccci_util`/eCCCI consumer tree are restored through stock config selectors;
whole-module parity and modem-platform dependencies remain open. GZ log and
SSPM owner trees and factory Kconfig/Kbuild paths are restored; their callback
bodies are Image-bounded, but full-module parity and transitive dependencies
remain open. ION and AEE/mrdump owner trees and factory selector paths are
restored; their whole-module parity and transitive dependency closure remain
open. No build was run.

The restored AEE/mrdump owner preserves the Image's ordinary-text lifetime
and global linkage: `mini_rdump_reserve_memory` at `0xffffff8008a4d608` lies
below `__init_begin` at `0xffffff8009c20000`, and the donor declaration is
global and lacks `__init`. Its `int(struct reserved_mem *)` callback remains
the sole linked owner of the compatible. The earlier standalone adapter is
retained as unlinked source to avoid duplicate registration.

### First vendor reserved-memory callbacks

Two vendor callbacks were bounded next. Their table ABI is
`int (*)(struct reserved_mem *rmem)`; each compatible's Image callback pointer
is a CFI thunk with the matching reserved-memory init type:

| Compatible | Image function | Donor candidate | Observed behavior |
|---|---|---|---|
| `mediatek,PICACHU` | `picachu_reserve_mem_of_init` at `0xffffff8009c628cc`, end `0xffffff8009c6297c`; CFI thunk `0xffffff80092625c8` | `drivers/misc/mediatek/base/power/eem_v2/mt6877/mtk_picachu.c` | Saves `rmem->base`/`size` globals; logs pool; iterates five 0x20-byte records, sets each physical start to base + accumulated size, logs record ranges; returns 0. |
| `mediatek,reserve-memory-mcupm_share` | `mcupm_reserve_mem_of_init` at `0xffffff8009c60d5c`, end `0xffffff8009c60e84`; CFI thunk `0xffffff80092625d0` | `drivers/misc/mediatek/mcupm/v2/mcupm_driver.c` | Saves base/size globals; iterates four records with 0x20-byte stride; assigns each physical start from accumulated prior sizes; conditional debug logs; returns 0. |

Exact listings are `picachu-reserved-memory-stock-disassembly-20261202.s`
and `mcupm-reserved-memory-stock-disassembly-20261202.s`. At control-flow
level, both match the donor candidates' base/size stores, prefix-sum
initialization and record logging. Loop bounds (PICACHU=5, MCUPM=4), record
strides, and callback addresses are Image-derived; donor strings/constants
are corroborating evidence only. Both owners are now integrated into the active
reconstruction: MCUPM through its selected `v2/` + `mt6853/` path, PICACHU
through `base/power/eem_v2/mt6877/`. Full-module Image parity is still open.
The retained live Android DT includes both compatibles, but it is not the exact
#103 final FDT. Instruction-derived global/table addresses and callback ABI
notes are in `reserved-memory-state-symbols-20261202.md`.

The SCP shared-memory callback is also bounded:
`scp_reserve_mem_of_init(struct reserved_mem *rmem)` at
`0xffffff8008928bc8..0xffffff8008928c1c`, CFI thunk
`0xffffff80092625a8`, receives the single `rmem` pointer, logs `base`/`size`,
stores them in two globals, and returns 0. Its Image loads are from
`rmem+0x20` and `rmem+0x28`; donor candidate
`drivers/misc/mediatek/scp/rv/scp_helper.c` has the same operations and
compatible. Listing: `scp-reserved-memory-stock-disassembly-20261202.s`.
The retained live Android DT contains this compatible as a fixed SCP reserve;
this does not establish #103's exact final tree.

The remaining unique callback body in this table is CCCI. The four compatibles
`mediatek,reserve-memory-ccci_md1`, `_ccci_md2`, `_ccci_md3_ccif`, and
`_ccci_share` all target the same `ccci_reserve_mem_of_init(struct reserved_mem
*rmem)` body at `0xffffff800893c130..0xffffff800893c26c` through CFI thunk
`0xffffff80092625bc`. The Image compares `rmem->name` against the four compiled
keys; the first three select modem IDs 0/1/2, store base and 32-bit size in
per-modem arrays, and OR the corresponding bit into the usage mask. The shared
entry stores base/size in its dedicated shared-memory globals; unknown names
log and return success without assigning a modem slot. The donor candidate at
`drivers/misc/mediatek/ccci_util/ccci_util_lib_fo.c` has the same branch order,
state updates and four registrations. Exact listing:
`ccci-reserved-memory-stock-disassembly-20261202.s`.

This completes bounded review of all distinct non-generic callback bodies in
the stock 14-entry table: removed-DMA plus eight vendor functions (MCUPM,
PICACHU, SCP, CCCI, GZ log, SSPM, minirdump, ION; note CCCI is one function
shared by four table rows). Source restoration/Kconfig/Kbuild integration for
the vendor callbacks remains open; this is a body audit, not source parity.

Two further Image bodies are now compared with the BL8000 donor candidates:

| Compatible | Image body | Candidate/source behavior confirmed |
|---|---|---|
| `mediatek,gz-log` | `gz_log_context_init` `0xffffff8009c693c8..0xffffff8009c6946c`; CFI `0xffffff80092625b0` | Null `rmem` logs and returns `-EFAULT`; otherwise stores base/size globals, queries `no-map` at `rmem->fdt_node`, sets global flag to static-map/static-nomap, logs node/range/flag, returns 0. Matches `drivers/misc/mediatek/geniezone/gz-trusty/gz-log.c`. |
| `mediatek,reserve-memory-sspm_share` | `sspm_reserve_mem_of_init` `0xffffff8009c6b460..0xffffff8009c6b588`; CFI `0xffffff80092625b8` | Stores base/size globals; loops over nine 0x20-byte reserve records, computes physical starts by prefix sum, and emits debug-gated logs. Matches `drivers/misc/mediatek/sspm/v2/sspm_reservedmem.c` at control-flow level. |
| `mediatek,minirdump` | `mini_rdump_reserve_memory` `0xffffff8008a4d608..0xffffff8008a4d638`; CFI `0xffffff80092625c0` | Logs compatible label and range from `rmem+0x20/+0x28`; returns 0. Matches `drivers/misc/mediatek/aee/mrdump/mrdump_mini.c`. |
| `mediatek,ion-carveout-heap` | `ion_reserve_memory_to_camera` `0xffffff8009c843b8..0xffffff8009c8444c`; CFI `0xffffff80092625c4` | Iterates ION platform heap descriptors; for entries with id 2 (carveout), copies `rmem->base` and `rmem->size` into heap base/size; logs the reserved node and returns 0. Matches `drivers/staging/android/mtk_ion/mtk/ion_drv.c`. |

Listings: `gz-log-reserved-memory-stock-disassembly-20261202.s` and
`sspm-reserved-memory-stock-disassembly-20261202.s`, plus
`minirdump-reserved-memory-stock-disassembly-20261202.s` and
`ion-carveout-reserved-memory-stock-disassembly-20261202.s`. The PICACHU/MCUPM
functions also include debug-gated log branches but do not return allocation
errors. These functions initialize vendor globals/record tables; the generic
reserved-memory scanner has already reserved the underlying ranges.

Separate runtime corroboration is available in
`diagnostics/pstore-console-usb117-stock-i2c.txt` (kernel #117, GCC 10.3; not
factory Android and not #103): its console reports successful reserved-node
initialization for SCP share, MCUPM share, SSPM share, GZ log, and PICACHU,
plus the generic shared-DMA/CMA pools. SCP/GZ/PICACHU messages carry values
consistent with the callback behavior above. This supports callback execution
and those compat strings in that #117 run; it does not prove #103's FDT or
that its final tree matched the #117 capture.

The adjacent `setup_arch` body was also re-extracted at Image offsets
`0x1bacf10..0x1bad0e4` into `setup-arch-core-stock-disassembly-20261202.s`.
Its calls resolve in source order to `early_fixmap_init`,
`early_ioremap_setup`, `setup_machine_fdt`, `parse_early_param`, the inlined
`cpu_uninstall_idmap` path (`cpu_do_switch_mm` is conditional),
`arm64_memblock_init`, `paging_init`, `unflatten_device_tree`, `bootmem_init`,
`request_standard_resources`, `early_ioremap_shutdown`, `psci_dt_init`,
`cpu_read_ops`, `smp_init_cpus`, and `smp_build_mpidr_hash`. This matches the
active `setup_arch()` sequence and confirms that the handoff into memory
initialization uses the previously mapped `__fdt_pointer`. The call to
`cpu_read_ops(0)` is the inlined `cpu_read_bootcpu_ops()` wrapper in the active
header.

One implementation detail is now reconciled: the C source calls
`early_ioremap_init()`, while this Image's `setup_arch` calls
`early_ioremap_setup()` directly. The exact out-of-line Image body of
`early_ioremap_init` at `0x1bb03a8` consists only of a call to
`early_ioremap_setup` (`0x1bc7b00`) and return; its listing is
`early-ioremap-init-stock-disassembly-20261202.s`. The captured factory config
identifies Clang 11.0.1 and enables `CONFIG_LTO=y`, `CONFIG_THINLTO=y`, and
`CONFIG_LTO_CLANG=y`. ThinLTO cross-translation-unit integration is therefore
a plausible explanation for bypassing the trivial wrapper at this call site;
that specific optimizer decision is an inference, not directly proven by the
Image. There is no behavioral source gap: both routes execute
`early_ioremap_setup()` before FDT remapping.

## What remains unknown

The generic `memblock_isolate_range` split/removal semantics have since been
bounded against the exact Image; see
`early-boot/memblock-isolate-range-review-20261202.md`. This narrows the
remaining helper-closure item below but does not supply #103's actual FDT or
numeric reservation map.

The Image/source flow for `memblock_mem_limit_remove_map` and
`memblock_cap_memory_range` is also bounded in
`early-boot/memblock-cap-memory-range-review-20261202.md`; whether #103 took
the memory-limit branch and the resulting numeric map remain unknown.

- Which LK DT transformation path produced the pointer passed to the #103 Linux entry, and the exact final FDT bytes/address/lifetime.
- Exact identity of the boot image's packaged #103 DTB versus the retained reproducible package and exact node/property delta from that payload to the final FDT passed to Linux.
- Whether #103's tree already contained LK-generated `mblock-*` children or which LK stage inserted them. The #110 expdb `reserved_memory_conflict_check` failure remains specific to that attempt.
- Exact numeric ranges Linux added to memblock on #103, including overlap handling and ordering against kernel, initrd, ramoops, crashkernel, CMA, and LK-owned reservations.
- Exact #103 final FDT bytes and identity with the separate 43-saveable-node live capture; the numerical match is strong but not proof.
- Full transitive review of helper bodies called by `setup_machine_fdt`, `arm64_memblock_init`, and `early_init_fdt_scan_reserved_mem`, plus source/compiler equivalence outside the bounded spans. Direct-call/branch maps are in `setup-machine-fdt-stock-disassembly-20261202.s`, `arm64-memblock-init-stock-disassembly-20261202.s`, `early-init-fdt-scan-reserved-mem-stock-disassembly-20261202.s`, `fixmap-remap-fdt-stock-disassembly-20261202.s`, `early-init-dt-verify-stock-disassembly-20261202.s`, and `early-init-dt-scan-nodes-stock-disassembly-20261202.s`; the trivial `early_ioremap_init` wrapper and stock ThinLTO config reconcile the direct helper call, with the exact optimization decision remaining inferred. KALLSYMS assigns `fixmap_remap_fdt` to a body whose emitted ABI matches `__fixmap_remap_fdt`; this boundary discrepancy is documented, but its exact LTO/linker cause remains inferred.

## Reconstruction decision

The active reconstruction must preserve the generic 4.19 source order and consume the FDT handed in `__fdt_pointer`; it must not synthesize #110-specific `mblock` reservations or assume that the live Android snapshot is #103's tree. No source change to the generic memblock algorithm is justified by current evidence.

## Same-run LK-final FDT memory/initrd cross-check — 2026-12-08

The retained 2026-11-25 capture contains `diagnostics/alpine-stock-20261125/live.dtb`, described in that capture's README as the DTB after LK fixes. Its SHA-256 is `335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231`. Direct `fdtget` reads establish:

- Final `/memory/reg` is `<0 0x40000000 3 0>`, i.e. start `0x40000000`, size `0x300000000` (12 GiB).
- Final `/chosen/linux,initrd-start` is `0x51100000` and `linux,initrd-end` is `0x5156a30c` (exclusive), matching that run's LK-reported ramdisk placement/length.
- The live tree contains LK-generated `/reserved-memory/mblock-*` entries, including `mblock-16-pstore` at `0x48090000` size `0xe0000`.

The official base-plus-DTBO FDT (`lk-main-dtb-overlay0-20261130.fdt`, SHA-256 `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`) instead has `/memory/reg = <0 0x40000000 0 0x3e605000>` (about 998 MiB), and no initrd start property. Thus this same-device LK boot materially expands the memory range and writes initrd bounds before Linux consumes the tree. The LK core contains the related `/memory` and `fdt_memory_append` string family, but ARM-mode Ghidra xrefs to those strings are empty and the exact Thumb writer/caller is not identified; treat the writer identity as unresolved, not the observed transformation.

This closes the operational question for that ordinary stock LK run: the final Linux FDT had 12 GiB of RAM, initrd bounds, and the pstore reservation. It aligns with #103's direct Linux report of `12228908K` total managed memory and successful external-initrd unpack, but it does not identify #103's exact FDT bytes, branch, or numeric initrd bounds. Candidate packages must continue to rely on LK's final fixups and must not ship the 998-MiB offline FDT as if it were the final Linux tree. No image/package was built and no device operation was performed.

## Correction: dynamic allocation target recovered from the Image (2026-12-12)

The earlier description above that `early_init_dt_alloc_reserved_memory_arch()`
calls `__memblock_alloc_base()` is superseded by the focused Ghidra export
`reserved-memory-dynamic-alloc-image-source-review-20261212.md`. The exact
Image call at `0xffffff8009c83c24` targets KALLSYMS `memblock_find_in_range()`
(`0xffffff80083e326c`), passing the explicit start/end/size/alignment. The
helper then reserves the result itself, or calls `memblock_remove()` for
`no-map`. Its mirror-aware search and fallback match active
`mm/memblock.c::memblock_find_in_range()`. The active OF helper was corrected
to use that Image-confirmed composition; the allocator/GIC row remains open
for other slowpath and dependency closure. No numeric reservation result is
inferred.
