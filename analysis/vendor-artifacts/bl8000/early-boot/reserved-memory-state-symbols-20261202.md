# Reserved-memory callback state and ABI notes

Authority: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Addresses below are Image virtual addresses. Distinguish exported KALLSYMS
names from addresses inferred by decoding ADRP/STR instructions; inferred data
locations are labeled as such and are not claimed as symbol-table names.

## Common callback ABI

The `__reserved_mem_init_node` indirect call passes `struct reserved_mem *` in
`x0`. The stock object layout observed in the callback bodies is:

| Field | Offset |
|---|---:|
| `name` | `0x00` |
| `fdt_node` | `0x08` |
| `phandle` | `0x10` |
| `ops` | `0x18` |
| `base` | `0x20` |
| `size` | `0x28` |

The field offsets also match the active `include/linux/of_reserved_mem.h`.
The shared table/callback ABI and all exact callback entries are in
`reserved-memory-kallsyms-20261202.txt`.

## SCP shared pool

| Item | Image location / value | Evidence and interpretation |
|---|---|---|
| Callback | `scp_reserve_mem_of_init`, `0xffffff8008928bc8..0xffffff8008928c1c`; CFI thunk `0xffffff80092625a8` | Exact listing: `scp-reserved-memory-stock-disassembly-20261202.s`. One argument, `x0 = rmem`; body reads `rmem+0x20` and `rmem+0x28`, stores them, returns 0. |
| Compatible | `mediatek,reserve-memory-scp_share` | Matches BL8000 donor declaration in `drivers/misc/mediatek/scp/rv/scp_helper.c`. |
| `scp_mem_base_phys` | `0xffffff800a19e7a8` (instruction-derived data address) | `ADRP x9, 0xffffff800a19e000`; `STR x8, [x9,#0x7a8]` after load from `rmem+0x20`. |
| `scp_mem_size` | `0xffffff800a19e7b0` (instruction-derived data address) | Same page; `STR x8, [x9,#0x7b0]` after load from `rmem+0x28`. |
| Return | integer 0 in `w0` | Set before epilogue; no error path in bounded body. |

These are global 64-bit state slots written by the callback. Donor consumers
read the physical base/size for shared-pool mapping, partition offsets,
logger/parameter memory, and SCP DRAM reserve-register programming. The
callback is early core text (`0x008a8bc8`), before `__init_begin`; the copied
callback is therefore not annotated `__init`. Full SCP module parity remains
open.

## MCUPM shared pool

| Item | Image location / value | Evidence and interpretation |
|---|---|---|
| Callback | `mcupm_reserve_mem_of_init`, `0xffffff8009c60d5c..0xffffff8009c60e84`; CFI thunk `0xffffff80092625d0` | Exact listing: `mcupm-reserved-memory-stock-disassembly-20261202.s`. One argument, `x0 = rmem`; loads base and size as a pair from `rmem+0x20`. |
| Compatible | `mediatek,reserve-memory-mcupm_share` | Matches selected BL8000 `mt6853/` declaration in `drivers/misc/mediatek/mcupm/v2/mcupm_driver.c`. |
| `mcupm_mem_base_phys` | `0xffffff800a198488` (instruction-derived data address) | `ADRP x24, 0xffffff800a198000`; `STR x2, [x24,#0x488]`; `x2` was loaded from `rmem+0x20`. |
| `mcupm_mem_size` | `0xffffff800a198490` (instruction-derived data address) | `ADRP x9, 0xffffff800a198000`; `STR x4, [x9,#0x490]`; `x4` was loaded from `rmem+0x28`. |
| Reserve table | First row begins at `0xffffff8009e3bfd8` (inferred from row-size cursor `0xffffff8009e3bff0`) | `ADRP+ADD` sets `x26=0xffffff8009e3bff0`; loop loads the 64-bit row size at `[x26]`, stores `start_phys` at `[x26-0x10]`, increments cursor by `0x20`, and stops at four rows. With donor struct `{u32 num; u64 start_phys; u64 start_virt; u64 size;}`, cursor addresses the `size` field and first row starts 24 bytes earlier. |
| Image row IDs/sizes | `0:0x100100`, `1:0x400000`, `2:0x1000`, `3:0x1000` | Decoded from the four 0x20-byte records at the inferred address; record order and values match the selected MT6853 donor initializer with factory GMO/MET allocation options unset. |
| Return | integer 0 in `w0` | Normal and debug branches return success after completing the four-row iteration. |

The four-row count and `0x20` stride are direct Image observations. Factory
config has `CONFIG_MTK_TINYSYS_MCUPM_SUPPORT=y`, leaves
`CONFIG_MTK_TINYSYS_MCUPM_PLT_SUPPORT` unset, and retains
`CONFIG_MTK_PLATFORM="mt6853"`; these selectors choose the donor's `v2/` and
`mt6853/` path. The callback sets each row's physical start to pool base plus
the accumulated preceding row sizes. It is in the Image init-text region, so
the donor's `__init` annotation is consistent with the address. Whole-module
parity and actual #103 node/address identity remain open.

## PICACHU/EEM shared pool

| Item | Image location / value | Evidence and interpretation |
|---|---|---|
| Callback | `picachu_reserve_mem_of_init`, `0xffffff8009c628cc..0xffffff8009c6297c`; CFI thunk `0xffffff80092625c8` | Exact listing: `picachu-reserved-memory-stock-disassembly-20261202.s`. `x0 = rmem`; reads base/size at `+0x20/+0x28`; returns 0. |
| `picachu_mem_base_phys` | `0xffffff800a19c2a8` (instruction-derived) | Stores `rmem->base` after `ldp x1,x3,[x0,#0x20]`. |
| `picachu_mem_size` | `0xffffff800a19c2b0` (instruction-derived) | Stores `rmem->size` from the same pair load. |
| Reserve table | Cursor `0xffffff8009e4bc08`; first row inferred at `0xffffff8009e4bbf0` | Five rows, 0x20-byte stride; loop loads size at cursor, stores `start_phys` at cursor-0x10, then advances. |
| Image row IDs/sizes | `0:0x40000`, `1:0x10000`, `2:0x10000`, `3:0x10000`, `4:0x10000` | Values decoded from the inferred five-row Image table and match the selected MT6877 EEM donor layout. |
| Return | integer 0 in `w0` | The bounded callback has no error path. |

The factory `MACH_MT6877=y`/PTPOD path selects the MT6877 PICACHU/EEM source.
The exact Image table state matches its five donor sizes; whole EEM/base-power
module parity and external dependencies remain open.

## CCCI modem and shared pools

| Item | Image location / value | Evidence and interpretation |
|---|---|---|
| Callback | `ccci_reserve_mem_of_init`, `0xffffff800893c130..0xffffff800893c26c`; CFI thunk `0xffffff80092625bc` | Exact listing: `ccci-reserved-memory-stock-disassembly-20261202.s`. `x0 = rmem`; reads name `+0x00`, base `+0x20`, and 32-bit size `+0x28`. Four compatible table rows share this function. |
| Modem physical-base array | `0xffffff800a1a1d00` (instruction-derived) | Callback stores `rmem->base` to `[base + modem_id*8]`; selected BL8000 source names this `md_resv_mem_list`. IDs 0/1/2 map MD1/MD2/MD3. |
| Modem size array | `0xffffff800a1a1d20` (instruction-derived) | Callback stores 32-bit `rmem->size` to `[base + modem_id*4]`; source names this `md_resv_size_list`. |
| Usage mask | `0xffffff800a1a1cd4` (instruction-derived) | Read/OR/write of `1 << modem_id` on the three modem-specific keys; source names `s_g_md_usage_case`. |
| Shared-memory base | `0xffffff800a1a1cf8` (instruction-derived) | The `ccci_share` compatible stores the shared-pool base here; source name `resv_smem_addr`. |
| Key comparison order | MD1 → MD2 → MD3 CCIF → shared | The first three branches set IDs 0, 1, 2 and continue to the common modem-array stores. Shared stores only its base in retained Image instructions. Unknown names log and return 0 without selecting a modem ID. |
| Return | integer 0 in `w0` | All bounded paths return success. |

The callback's shared-size assignment in the BL8000 candidate is not evidenced
as a surviving Image store; the candidate variable is assigned but never read
in that translation unit, so optimization can remove it. The address names
above are source-correlated interpretations of Image memory accesses, not
exported KALLSYMS identities. The complete eCCCI/CCCI consumer tree is now
restored from the donor and wired with factory `CCCI_DEVICES`, `ECCCI_DRIVER`,
`ECCCI_CLDMA`, `NET_CCMNI`, MD1 and MD3 selectors. Full driver Image parity
and remaining modem-platform dependency closure remain open.

## GenieZone/Trusty log pool

| Item | Image location / value | Evidence and interpretation |
|---|---|---|
| Callback | `gz_log_context_init`, `0xffffff8009c693c8..0xffffff8009c6946c`; CFI thunk `0xffffff80092625b0` | Exact listing: `gz-log-reserved-memory-stock-disassembly-20261202.s`. One argument, `x0 = rmem`; null returns `-EFAULT` (`-14`). |
| `glctx` | starts at `0xffffff800a1bfc48` (instruction-derived) | `ADRP x20, 0xffffff800a1bf000`; `ADD #0xc48`; source-correlated to static `struct gz_log_context glctx`. |
| `glctx.paddr` | `glctx+0x00` = `0xffffff800a1bfc48` | Stores `rmem->base` loaded from `rmem+0x20`. |
| `glctx.size` | `glctx+0x18` = `0xffffff800a1bfc60` | Stores `rmem->size` loaded from `rmem+0x28`. |
| `glctx.flag` | `glctx+0x20` = `0xffffff800a1bfc68` | Reads `no-map` from the flat DT using `rmem->fdt_node` at `+0x08`; stores 1 (`STATIC_MAP`) when property is absent and 2 (`STATIC_NOMAP`) when present. |
| Return | `0` after state/log setup; `-14` for null pointer | The Image body has no other error return. |

The active reconstruction now contains the donor GenieZone tree and its
Kconfig/Kbuild selector path (`HAVE_MTK_ENABLE_GENIEZONE`,
`MTK_ENABLE_GENIEZONE`, `HAVE_MTK_GZ_LOG`, `MTK_GZ_LOG`). The callback's
`glctx` state is consumed by the same GZ log implementation. Callback control
flow is Image-bounded; whole Trusty/GenieZone module parity and transitive
platform dependencies remain open.

## SSPM shared pool

| Item | Image location / value | Evidence and interpretation |
|---|---|---|
| Callback | `sspm_reserve_mem_of_init`, `0xffffff8009c6b460..0xffffff8009c6b588`; CFI thunk `0xffffff80092625b8` | Exact listing: `sspm-reserved-memory-stock-disassembly-20261202.s`. `x0 = rmem`; loads base/size pair from `rmem+0x20`; returns 0. |
| `sspm_mem_base_phys` | `0xffffff800a2226e8` (instruction-derived) | `ADRP x24, 0xffffff800a222000`; `STR x2, [x24,#0x6e8]`, where `x2` is loaded from `rmem+0x20`. |
| `sspm_mem_size` | `0xffffff800a2226f0` (instruction-derived) | `ADRP x9, 0xffffff800a222000`; `STR x4, [x9,#0x6f0]`, where `x4` is loaded from `rmem+0x28`. |
| Reserve table | Cursor `0xffffff8009e6cbc8`; first row inferred at `0xffffff8009e6cbb0` | The loop loads row size at cursor `[x26]`, stores `start_phys` at `[x26-0x10]`, advances by `0x20`, and stops after nine records. The address follows donor struct layout (`size` at `+0x18`, `start_phys` at `+0x08`). |
| Image row IDs/sizes | `0:0x100100`, `1:0x300`, `2:0xc00`, `3:0x1800`, `4:0x1000`, `5:0x1800`, `6:0x400000`, `7:0x9000`, `8:0x1000` | Decoded from the nine 0x20-byte records beginning at `0xffffff8009e6cbb0`; the 32-bit IDs and 64-bit size fields match the BL8000 donor initializer. The table is non-exported data, so address is inferred rather than a KALLSYMS symbol. |
| Loop calculation | Prefix sum of nine row sizes; total `0x50f000` | Each row receives `pool_base + accumulated_prior_sizes`; loop bound 9 and record values are direct Image evidence. Debug-string branches do not change state. Donor's trailing source comment says “remaining size = 0x2000”, but these exact nine sizes sum to `0x50f000`; with the separately captured live-DT size `0x510000`, arithmetic remainder is `0x1000`. That DT capture is not proven to be #103's final FDT. |
| Return | integer 0 in `w0` | Both debug and non-debug paths converge on success. |

Factory selectors `MTK_TINYSYS_SSPM_SUPPORT=y`, `MTK_TINYSYS_SSPM_V2=y`,
`MTK_TINYSYS_SSPM_PLT_SUPPORT=n` select the v2 implementation. The complete
BL8000 donor SSPM subtree is now present in the active reconstruction and is
entered by parent Kconfig/Kbuild. Its v2 `sspm_reservedmem.c` SHA-256 is
`60e2152752e51b27d7590671571bc4e2ef1cf394a6bac97dcd7241d20a2ad5bf`, matching
both `sources/bl8000-linux-4.19` and the kernel110 platform-base donor. The
callback body is bounded and control-flow matched; Image parity for the full
SSPM module and transitive dependencies remains open.

## ION carveout heap

| Item | Image location / value | Evidence and interpretation |
|---|---|---|
| Callback | `ion_reserve_memory_to_camera`, `0xffffff8009c843b8..0xffffff8009c8444c`; CFI thunk `0xffffff80092625c4` | Exact listing: `ion-carveout-reserved-memory-stock-disassembly-20261202.s`. `x0 = rmem`; returns 0. |
| Heap count | `0xffffff8009f1c0858` (instruction-derived) | 32-bit count; if below 1, skip descriptor loop. |
| Heap descriptor pointer | `0xffffff8009f1c0860` (instruction-derived) | Pointer to descriptors; callback iterates count entries with 0x30-byte stride. |
| Carveout descriptor fields | entry `+0x04`: id; `+0x10`: base; `+0x18`: size | For id 2 (`ION_HEAP_TYPE_CARVEOUT`), stores `rmem->base` and `rmem->size` into these fields. Other heap IDs are unchanged. |
| Logging arguments | `rmem->name` at `+0x00`, `base` at `+0x20`, `size` at `+0x28` | Loaded after descriptor loop for the registration log; these reads do not alter the heap state. |

The complete BL8000 `mtk_ion/` subtree and `uapi/mtk_ion/` headers are now
restored in the active reconstruction. The parent Android staging Makefile
selects MediaTek ION instead of upstream ION when `CONFIG_MTK_ION=y`; the
factory `ION=y` and `MTK_ION=y` selectors are reflected in the defconfig.
`ion_drv.c` matches the BL8000 donor byte-for-byte (SHA-256
`6bde8d71bedc12b5a27c608da83c189e7caf7ea91e375a511f17f08bb2755739`). This
supports source provenance, while full ION Image parity and dependencies
remain open.

## AEE minidump reservation

| Item | Image location / value | Evidence and interpretation |
|---|---|---|
| Callback | `mini_rdump_reserve_memory`, `0xffffff8008a4d608`; CFI thunk `0xffffff80092625c0` | Exact listing: `minirdump-reserved-memory-stock-disassembly-20261202.s`. ABI is `int(struct reserved_mem *rmem)` with `rmem` in `x0`. |
| Reads | `rmem->name` `+0x00`, `base` `+0x20`, `size` `+0x28` | Used only to format the `[memblock]mediatek,minirdump` range log. No state store or other callback is made. |
| Return | integer 0 in `w0` | Returns success after logging. |
| Lifetime/linkage | ordinary `.text`, below `__init_begin=0xffffff8009c20000` | Image keeps this function in core text; donor declaration is global and lacks `__init`. |

The callback is in the restored BL8000 `drivers/misc/mediatek/aee/mrdump/`
owner, selected by factory `MTK_AEE_FEATURE=y` and `MTK_AEE_IPANIC=y`. The
previous standalone `drivers/of/` adapter remains unlinked to avoid a second
`mediatek,minirdump` registration. AEE's wider source/dependency parity remains
open. Active/donor `mrdump_mini.c` SHA-256:
`273fb5263d9974f45ba623e46268e3e00f9fc74c660ae57a2fb209f74620db2c`.

