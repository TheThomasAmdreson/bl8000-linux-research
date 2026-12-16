# Boot-critical source closure checklist — 2026-12-11

## Audit boundary

This checklist tracks the static path required for a reconstructed 4.19.191
kernel to accept the factory LK handoff, reach init/persistent logs, and expose
USB ACM through the BL8000 MTU3 path while servicing the inherited watchdog.
It is a loading-path audit, not a declaration that all factory peripherals or
all 1,030 initcall targets have been reconstructed. Nonfatal device-function
parity (for example touchscreen input) remains separate. Factory/decompiled
Image, captured factory config/DT and LK evidence remain authoritative;
other-device trees are corroboration only.

Current table tally is 41 segments: 30 bounded-closed, 9 Partial, and 2
historical/non-gating. Count by the static-audit scope above, not by searching
for words such as “partial” or “unproven” inside a disposition caveat: the
external initramfs package and exact runtime ACM composition are follow-up
package/runtime work; the candidate/runtime-attribution row is historical.
This tally does not claim either follow-up artifact or runtime state is
complete.

Per the user scope update (2026-12-12), reconstructing exact events in attempt #103 is not a completion requirement. Its observed ACM response is historical context only. Do not gate static source closure on #103 exact x0/FDT, provider-list membership/first errno, or watchdog reset attribution. Establish the intended stock path from the factory Image, factory-provenance config/FDT/DTBO, LK code and active reconstruction.

Closure requires source/control-flow and structure parity for each required
path, config/Kconfig source closure, DT resource/binding closure, initcall
registration/order, and any relevant probe/defer edges. “Present in Image” or
“enabled in defconfig” alone is not closure. No generated candidate `.config`,
build, phone boot, or flash is allowed before this audit is complete.

**Scope clarification (2026-12-16):** Device-specific reserved-memory checks
for GPS, ADSP, and Wi-Fi are supporting evidence about generic FDT/memblock
handling, not standalone requirements to reconstruct those peripherals. Keep
the boot-global memory handoff and any reservation that changes available RAM
in scope. Do not spend further audit time on those consumers unless a concrete
link to the boot handoff, the MTU3/xHCI USB path, or a global memory-map
constraint is established. The Wi-Fi coherent-pool callback review is retained
as framework evidence; Wi-Fi driver consumption is non-gating for USB ACM.
Prioritize the MTU3 gadget/device role, USB clock/PHY suppliers, driver
probe/defer flow, initramfs entry path, and inherited watchdog.

## Static chain inventory

| Segment | Current disposition | Evidence already recorded | Remaining static work / caveat |
|---|---|---|---|
| Factory compiler / ThinLTO / CFI source support | Partial; CFI runtime/module hooks and generic Android 4.19 build-source candidate restored, exact factory source/toolchain parity remains open | `factory-clang-lto-cfi-source-closure-gap-20261215.md`; `cfi-module-lifecycle-image-source-gap-review-20261215.md`; `factory-image-ikconfig-embedded-20261215.config`; exact factory Image and active `extract-ikconfig` provenance | Active tree now has CFI runtime/module hooks, LTO/ThinLTO/CFI Kconfig and compiler flags, LTO module/modpost path, and a page-aligning CFI module linker script. These generic build pieces came from Xiaomi Ruby comparison, not authenticated BL8000 source. Factory config/Image corroborate selected features and checker alignment, but exact Android Clang 11.0.1/LLD artifacts, every CFI/LTO exception and compiled parity remain unverified. Keep Partial; no build/config generation or boot-failure inference. |

**2026-12-15 CFI checker identity/failure-edge closure (compiler/source-support row remains Partial):** Exact factory KALLSYMS maps `0xffffff8008194000` to `__cfi_check`; saved Ghidra body `0xffffff8008194000..0xffffff80081fff77` dispatches on the incoming type ID (x0), checks the target (x1) at selected leaves, returns for allowed targets, and routes mismatches to `__cfi_check_fail` at `0xffffff8008372d08`, which logs then executes `brk #0x800`. The slowpath computed-call xref is at `0xffffff8008372cd8`; export and limitations are documented in `factory-cfi-slowpath-image-source-review-20261215.md`. Whole-function pseudocode failed Ghidra's maximum-instruction-flow limit, so individual MTU3/xHCI type IDs and all leaves are not closed. This maps generated Image behavior only; active Android 4.19 CFI source/compiler integration is still absent and requires authenticated provenance. No source patch or runtime failure claim.

**2026-12-15 CFI module-shadow callback bodies (compiler/source-support row remains Partial):** A batched read-only/no-analysis Listing and xref query recovered the two callback ranges that had no Function objects in the saved Ghidra project. `add_module_to_shadow` at `0xffffff8008372ab8..0xffffff8008372b4b` maps each representable page of module core text to the page index of `mod+0x108` CFI checker; it traps on unaligned checker/occupied shadow entry. `remove_module_from_shadow` at `0xffffff8008372b68..0xffffff8008372bc7` writes `0xffff` to each representable core-text slot. `update_shadow` passes `(new_shadow,module)` through x0/x1 and calls the selected callback indirectly; add/remove wrappers and load/free callsites select the respective callbacks. The algorithms match local Xiaomi Ruby `kernel/cfi.c` lines 133–177 only as generic comparison; Xiaomi is not BL8000 provenance. Active tree still lacks CFI runtime/module integration, so no implementation patch is justified from this slice. Raw/xref/log artifacts and limits: `cfi-shadow-callbacks-image-source-review-20261215.md`. This is static control flow, not a runtime module event.

**2026-12-15 CFI module lifecycle source gap (compiler/source-support row remains Partial):** Retained full `load_module` pseudocode and raw instructions show the factory scans module symbols for `__cfi_check`, stores its value at `mod+0x108` (or zero), then calls `update_shadow()` with `add_module_to_shadow`; `free_module` selects `remove_module_from_shadow`. The apparent load-side gate is preemption control, not a shadow-registration bypass: `sp_el0` is current task, `+0x18` is `preempt_count` with factory `CONFIG_ARM64_SW_TTBR0_PAN=y`, bit 1 is `TIF_NEED_RESCHED`, and exact target `0xffffff800923c868` is `preempt_schedule`; its return rejoins at `update_shadow()`. Active `preempt_enable()` under `CONFIG_PREEMPT=y` matches the decrement/reschedule condition. Active `kernel/module.c` and `struct module` still lack CFI integration and the corresponding checker field. Xiaomi Ruby remains generic comparison only. No isolated patch because the CFI runtime/build support and matching module layout remain missing. Report: `cfi-module-lifecycle-image-source-gap-review-20261215.md`. No runtime module event is inferred.

**2026-12-15 reserved-memory save-table capacity (FDT/memory row remains Partial):** Read-only Ghidra export of exact factory `fdt_reserved_mem_save_node` at `0xffffff8009c83c5c` confirms a 64-entry count gate, 56-byte record stride, four field stores, and no increment when full. Active `of_reserved_mem.c` declares `MAX_RESERVED_REGIONS=64` and matches the branch. The retained same-run 2026-11-25 final DT inventory has 43 saveable children, so that captured FDT fits with 21 entries spare; this is capture-specific and is not generalized to another LK-final FDT. Report/raw/pseudocode/xrefs: `reserved-memory-save-capacity-image-source-review-20261215.md` and adjacent exports. No source patch; wider reserved-memory callback/dependency and final-FDT closure remain open.

**2026-12-15 SCP reserved-memory callback (FDT/memory row remains Partial):** Factory `scp_reserve_mem_of_init` at `0xffffff8008928bc8` logs base/size from `reserved_mem+0x20/+0x28`, stores those values to its two SCP globals, and returns zero. Active `scp_helper.c:1243–1253` performs the same field copies and registers the same `mediatek,reserve-memory-scp_share` compatible; the authenticated base+overlay FDT contains the node with size `0x320000`. This checks source semantics and the request input, not final LK allocation address or callback runtime. Report and focused Ghidra export: `scp-reserved-memory-callback-image-source-review-20261215.md`. No mismatch/source patch; other vendor reserved-memory callbacks remain open.

**2026-12-15 MCUPM reserved-memory callback (FDT/memory row remains Partial):** The saved-project read-only Ghidra export of exact KALLSYMS `mcupm_reserve_mem_of_init` (`0xffffff8009c60d5c`) shows four sub-block iterations, base-plus-cumulative-offset assignments and return zero. The conditional branches only guard debug logging. Compare with active `mcupm/v2/mcupm_driver.c:78–132` and `mt6853/mcupm_driver.h`: the embedded factory config has both `CONFIG_MTK_GMO_RAM_OPTIMIZE` and `CONFIG_MTK_MET_MEM_ALLOC` unset, so the v2 table has four entries matching the Image loop and row sizes. The v1 callback is not the matching variant. Their total size `0x502100` fits the authenticated base+overlay FDT request `0x610000`; no final LK allocation address or callback runtime is inferred. Ghidra raw/pseudocode/xrefs and source/FDT/config report: `mcupm-reserved-memory-callback-image-source-review-20261215.md`; adjacent files are listed in `image-export-index.json`. Two direct refs are retained (CFI callback thunk and data ref), not a full indirect caller inventory. No source patch. Static only.

**2026-12-15 PICACHU reserved-memory callback (FDT/memory row remains Partial):** Reused the retained raw Image listing for exact KALLSYMS `picachu_reserve_mem_of_init` (`0xffffff8009c628cc`) and compared its `rmem+0x20/+0x28` pool stores, five-record prefix-sum loop, 0x20-byte stride, row sizes and zero return with active `eem_v2/mt6877/mtk_picachu.c` and `inc/mtk_picachu_reservedmem.h`. The embedded config selects `MACH_MT6877`, base power and PTPOD; the active Kconfig/Kbuild selects the matching `mt6877` implementation. The authenticated merged base+overlay FDT contains no `mediatek,PICACHU` compatible, so this captured tree does not select the callback through the reserved-memory dispatcher. No new Ghidra export was needed: raw instructions covered the checked branches; pseudocode and complete xrefs were not required and are explicitly marked so in the address index. No source mismatch or patch. Report: `picachu-reserved-memory-callback-image-source-review-20261215.md`. Whole EEM/base-power parity, final LK FDT selection and runtime remain open. Static only.

**2026-12-15 CCCI reserved-memory callback (FDT/memory row remains Partial):** Reused the retained raw listing for exact factory `ccci_reserve_mem_of_init` (`0xffffff800893c130`) and checked name/base/size field reads, MD1→MD2→MD3-CCIF→shared selection, ID-scaled stores, usage-mask update, unknown-name return and common success result against active `ccci_util_lib_fo.c`. Exact embedded config enables CCCI/eCCCI. The active source's shared-size assignment has no corresponding Image store, but the variable is static and has no source read; no behavior change is justified. The authenticated merged FDT contains none of the four callback compatibles, so this capture does not select the callback. Report: `ccci-reserved-memory-callback-image-source-review-20261215.md`; raw listing was sufficient, pseudocode/xrefs not required. Whole CCCI/eCCCI parity, dependencies, other final FDTs and runtime remain open. Static only.

**2026-12-15 SSPM reserved-memory callback + FDT edge (FDT/memory row remains Partial):** Compared retained exact-Image `sspm_reserve_mem_of_init` (`0xffffff8009c6b460`) instructions with active v2 source/header under the embedded config (`MTK_TINYSYS_SSPM_SUPPORT=y`, `MTK_TINYSYS_SSPM_V2=y`, GMO/MET allocator selectors unset). The nine-record loop, base/size stores, `0x20` stride, row sizes, prefix-sum starts and conditional logs match. The authenticated merged FDT has enabled `/reserved-memory/reserve-memory-sspm_share` with matching compatible, `no-map`, size `0x510000`, alignment `0x10000`, and a bounded allocation range; the selected records total `0x50f000`. This establishes static callback eligibility conditional on allocation success, not execution or physical placement. Report: `sspm-reserved-memory-callback-image-source-fdt-review-20261215.md`; no new Ghidra export or source patch. Whole SSPM parity/dependencies and runtime allocation remain open. Static only.

**2026-12-15 ION carveout callback + FDT edge (FDT/memory row remains Partial):** Reused the retained factory `ion_reserve_memory_to_camera` listing (`0xffffff8009c843b8`) and checked its descriptor count/`0x30` stride, ID-2 filter, base/size field stores, log and zero return against active `ion_drv.c`. Embedded config enables the staging Android MTK ION path. The authenticated merged FDT contains the matching `mediatek,ion-carveout-heap` node with `no-map`, size `0xc000`, alignment `0x1000` and an allocation range. Static callback route is conditional on successful size allocation; no selected base or callback execution is inferred. Report: `ion-carveout-reserved-memory-callback-image-source-fdt-review-20261215.md`; no new Ghidra export or patch. Whole ION parity/dependencies remain open. Static only.

**2026-12-15 reserved-memory callback dispatcher/caller (FDT/memory row remains Partial):** Read-only Ghidra export of `__reserved_mem_init_node` (`0xffffff8009c84208..0xffffff8009c8428f`) verifies the 14-row table walk, compatible test, callback dispatch, zero-return stop/log and nonzero-return retry to later rows. Its factory caller `fdt_init_reserved_mem` calls it only when dynamic allocation did not fail and ignores its return before advancing the region loop. Active `drivers/of/of_reserved_mem.c:183–202,257–281` matches; no source patch. This establishes local callback-error handling, not which entry final LK data selects or whether any callback/runtime allocation succeeded. Report and focused raw/pseudocode/xrefs: `reserved-mem-init-node-image-source-review-20261215.md`. Static only.

**2026-12-15 MTU3 probe CFI type-id edge closed; corrects the prior false mismatch candidate (CFI source/build row remains Partial):** Factory `platform_drv_probe` passes type ID `0xcaa8ce70472f848f` and static `mtu3_probe.cfi_jt` pointer `0xffffff800926f470`; the exact `__cfi_check` leaf for that ID correctly decodes to base `0xffffff800926f0ac` and accepts the pointer at entry index 241 of its `0x1c8` range. The earlier `0xffffff80086150ac` base resulted from reversing ADRP `immhi`/`immlo` bits and is withdrawn. A batched read-only export also traced factory module-shadow add/remove/update and `__cfi_slowpath`'s module lookup → kernel-check fallback. Details, hashes, exact branches and limits: `mtu3-probe-cfi-typeid-image-source-review-20261215.md`. This closes the static MTU3 callback CFI branch only; it does not prove a runtime probe. No source patch. The broader Android 4.19 CFI/ThinLTO implementation and build support still need authenticated provenance.
| LK → ARM64 Image entry | Closed at bounded ordinary-stock static handoff scope | `lk-to-arm64-entry-bounded-closure-20261212.md`; `arm64-entry-fdt-pointer-review-20261203.md`; `setup-arch-fdt-source-review-20261202.md`; `lk-fdt-output-slot-writer-audit-20261201.md`; `lk-boot-item-cache-and-avb-loop-20261201.md`; `lk-mblock-fdt-writer-image-review-20261212.md`; `lk-mt-boot-state-gate-review-20261201.md` | The normal-stock candidate's merged FDT pointer is statically traced through the LK mblock fixup and SMC x2 to Linux x0, then through `x21`/`__fdt_pointer` into `setup_machine_fdt()`. The 2026-11-30 same-capture logs corroborate the ordinary route. Exact #103 x0/final-FDT attribution is outside scope; broader FDT contents, memory map and reserved-memory closure remain in their separate partial row. The 2026-11-25 initrd-to-memblock subpath is separately closed at bounded scope. |
| Factory LK-final initrd → ARM64 memblock reserve | Closed at bounded FDT-input/Image/source scope for the 2026-11-25 stock capture | `arm64-initrd-final-fdt-to-memblock-review-20261212.md`; `early-init-dt-initrd-check-review-20261202.md`; `arm64-memory-handoff-review-20261201.md`; same-run post-LK `diagnostics/alpine-stock-20261125/live.dtb` | The post-LK FDT's `<start=0x51100000,end=0x5156a30c>` enters the Image's arm64 chosen callback and memblock path. For the 12-GiB captured memory base, the Image retains, re-adds/reserves and converts the initrd range; active source matches at bounded scope. This does not identify LK's Thumb writer or establish #103 values. Other FDT memory/reserved-memory closure remains partial. |
| FDT, memory, initrd, ramoops reservations | Partial | `arm64-memory-handoff-review-20261201.md`; `reserved-memory-cma-dma-callback-review-20261202.md`; `reserved-memory-source-recovery-map-20261202.md`; `stock-fdt-address-handoff-crosscheck-20261205.md`; `fdt-usable-memory-range-review-20261202.md`; `usable-memory-range-official-factory-fdt-crosscheck-20261212.md`; `lk-mblock-fdt-writer-image-review-20261212.md`; `ssmr-cma-alloc-range-name-image-fdt-review-20261212.md`; dynamic reserved-memory evidence; `reserved-memory-dynamic-alloc-image-source-review-20261212.md`; `fdt-init-reserved-mem-image-source-review-20261214.md`; `reserved-mem-init-node-image-return-review-20261214.md` | ARM64 entry pointer, Image parser/control flow and active-source branch match are bounded-closed. Authenticated official base+DTBO and same-run post-LK `live.dtb` from the 2026-11-25 factory-kernel capture both lack `/chosen/linux,usable-memory-range`, closing the no-cap branch for that captured ordinary stock handoff. LK mblock → `/reserved-memory` writer is mapped at `FUN_4603e920`, corroborating the 32/32 fixed-range join. The normal-stock coordinator→AVB→FDT preparation→mblock writer→K64 pointer route is supported by saved Thumb evidence and same-capture 2026-11-30 logs. The same-run FDT's SSMR CMA node uses singular `alloc-range`; Image/source query only plural `alloc-ranges`, selecting the no-property allocator branch for that node. The same node reaches CMA first; if CMA init fails, the fallback DMA callback rejects `reusable`, while the FDT pass ignores the init return. These are bounded static branches, not runtime allocation results. No kernel patch because active parser matches factory Image. Remaining: wider reserved vendor-module parity/dependencies and other final-FDT reservation/resource closure. Exact #103 final FDT/runtime bases are not required. Dynamic size allocation now has a focused Image/source review: factory `early_init_dt_alloc_reserved_memory_arch()` searches the explicit range with mirror-aware `memblock_find_in_range()` then reserves or removes; the active weak implementation was corrected accordingly. The actual mirrored-memory flag and physical placement remain unknown; the `fdt_init_reserved_mem()` coordinator has now also been compared at bounded scope: phandle fallback, zero-size allocation gate, success-only init callback, ignored callback return, and loop order match active source; see `fdt-init-reserved-mem-image-source-review-20261214.md`; `reserved-mem-init-node-image-return-review-20261214.md`. Wider vendor reserved-memory dependencies remain open. |
| ARM64 early setup and generic initcall dispatcher | Static source/control-flow closed | entry/FDT reviews; `initcall-reconstruction-review-20261201.md`; 1,030-record `initcall-descriptor-callbacks-20261201.md` | Generated candidate link order and freshly resolved post-edit config are intentionally unverified; do not infer them from source ordering. |
| Cgroup v2 freezer source parity (adjacent core path) | Partial; core and task-integration source restored from factory-checked paths; compiler layout/object parity remains open | `cgroup-v2-freezer-source-reconstruction-20261212.md`; `cgroup-v2-freezer-image-source-gap-review-20261212.md`; `cgroup-freezer-callbacks-and-vendor-hooks-image-review-20261212.md`; `cgroup-v2-freezer-interface-exports-20261212.txt`; `cgroup-v2-freezer-core-exports-20261212.txt`; `cgroup-freezer-task-integration-callers-20261212.txt`; cgroup freezer KALLSYMS/xrefs | Active tree now has v2 transition/accounting implementation, `cgroup.freeze`, migration/exit hooks, and signal/vfork callsites. Image offsets infer fields at `+0x88c/+0x890/+0x894/+0x898`; exact compiled `struct cgroup` offsets and object parity are not claimed because builds are prohibited at this stage. |
| External initramfs → PID 1 and initial console | Mechanism/historical run closed; active-tree package unproven | `log-capture-init-acm-pstore-watchdog-review-20261208.md`; `initramfs-active-package-provenance-20261211.md`; `factory-stock-usb-route-runtime-crosscheck-20261205.md` | The packer contains the `/dev/console` 5:1 fix, but the Nov-30 package defaults to the Xiaomi comparison worktree; the Dec-08 active-tree output has an empty built-in CPIO and no retained Image/package. Do not treat either as the latest active external initramfs package. Keep open until static audit closure permits a properly attributed package. |
| Persistent logs / ramoops | Config/source intent mostly closed | `boot-critical-config-source-closure-20261211.md`; ramoops/pstore portions of log-capture review | `PSTORE_PMSG=y` is restored; runtime `/dev/pmsg0` on a reconstructed candidate is unproven. |
| Inherited LK watchdog | Static control-path and source/config requirement closed | `watchdog-inherited-handoff-20261201.md`; `watchdog-initcall-static-registration-review-20261202.md`; #104 controlled contrast | Static LK handoff/refresh and Linux service paths are the audit target. Exact #103 refresh/takeover/reset attribution is historical runtime detail, not a gate. |
| MT6877 USB clock suppliers | Partial | `mt6877-clock-init-and-usb-supplier-audit-20261201.md`; `mt6877-pll-ops-image-source-review-20261211.md`; `clock-consumer-provider-lookup-image-source-review-20261211.md`; `clock-of-provider-image-source-review-20261211.md`; `clk-core-register-image-source-review-20261211.md`; `clk-core-prepare-callback-rate-protect-image-source-review-20261214.md`; `clk-speculative-vdd-subtree-failure-cleanup-image-source-review-20261214.md`; `of-clk-set-defaults-image-source-review-20261211.md`; `of-iomap-image-source-review-20261211.md`; `of-address-to-resource-image-source-review-20261211.md`; `of-get-address-image-source-review-20261211.md`; `of-translate-address-image-source-review-20261211.md`; `of-bus-logic-pio-image-source-review-20261211.md`; `resource-android-kabi-reserve-image-review-20261211.md`; syscon reviews; clock table parity reports; `usb-clock-phy-init-order-review-20261202.md`; active `bl8000_initramfs_defconfig` | Active defconfig/Kconfig/Kbuild select and route MT6877 clocks; exact-Image early fixed-clock setup and level-3/3s registration ordering are reviewed. Table parity is verified for 63 IFRAO gates, 118 top factors, 63 top muxes, 21 top composites, 26 PLL descriptors, and all 163 records across 12 peripheral clock providers; current peripheral source hashes still match the report, as do the 13-object/initcall order and wiring. The four root/APMIXED/IFRAO/TOP provider-dispatch/probe bodies, seven PLL ops callbacks including the selected `usbpll` reset/power/isolation/enable behavior, bounded PLL wrapper/per-entry registration path, `of_clk_add_provider()`/rollback path, onecell getter, `of_clk_set_defaults()` outer control flow, `of_iomap()` wrapper/protection selection, syscon phandle/cache/registration control flow, `of_address_to_resource()` flag/address/name control flow plus PCI-disabled hostless-IO behavior, `of_get_address()` record/count/size/flags wrapper logic, `__of_translate_address()` parent/ranges walk plus ISA/default callbacks, `find_io_range_by_fwnode()`/`logic_pio_trans_hwaddr()` control flow and field offsets, and 0x60-byte resource ABI with four trailing Android KABI reserves are source-closed at bounded semantic scope. Exact Image `__request_region` allocation/zeroing and `allocate_resource` tail-preservation behavior corroborate those reserved slots. The resource source edit has not been compiled. `clk_register()`/`clk_hw_register()` now have bounded Image/active-source parity review; `clk_set_parent()`/`clk_set_rate()` wrappers also match at bounded scope. `clk_core_prepare()` first-prepare rate-level lookup, optional provider prepare callback, callback-failure unwind, prepare-count increment, and `CLK_SET_RATE_GATE` protection now have bounded Image/source parity; no mismatch was found (`clk-core-prepare-callback-rate-protect-image-source-review-20261214.md`). This generic CCF slice does not identify a selected USB provider callback or establish runtime execution. A speculative subtree VDD-update failure now also has bounded Image/source parity for counter rollback, propagation to the rate setter, outermost vote-list rollback and cleanup; this is a generic set-rate error path, not runtime evidence. `clk-speculative-vdd-subtree-failure-cleanup-image-source-review-20261214.md`. `regmap_init_mmio()`, syscon `__regmap_init()` and selected read/write callback path now have bounded reviews for saved-DT/config inputs. Remaining peripheral probe/helper parity outside the reviewed root dispatch/probes and USB-selected IFRAO path; inner parent/rate helper algorithm parity, lower alloc_vmap_area tree/purge and vmalloc-tree helpers, page-table unmap/cache/TLB helpers, other regmap bus/cache/range variants, runtime resource/map/provider/gate success, factory LK/FDT/bootargs source closure and generated-object order proof remain open; #103-specific runtime attribution is out of scope. |
| Generic PHY + MTK T-PHY factory USB2/USB3 path | Closed at bounded static source-semantic scope | `factory-usb-tphy-static-source-closure-20261212.md`; `generic-phy-core-callback-review-20261201.md`; `mtk-tphy-mode-callbacks.s`; `mtk-tphy-init-control-flow-analysis-20261201.md`; `mtk-tphy-probe-review-20261201.md`; `mtk-tphy-xlate-bank-mapping-image-source-review-20261211.md`; `mtk-tphy-usb2-property-parser-image-source-review-20261211.md`; `tphy-device-property-helper-image-source-review-20261211.md`; `of-fwnode-ops-callback-address-image-source-review-20261211.md`; `of-tree-property-helpers-image-source-review-20261211.md`; `of-count-phandle-with-args-image-source-review-20261212.md`; `of-phandle-iterator-next-image-source-review-20261212.md`; `of-phy-get-provider-lookup-image-source-review-20261212.md`; `of-phy-provider-registration-image-source-review-20261212.md`; `devm-of-phy-provider-register-image-source-review-20261212.md`; `usb-driver-registration-sync-probe-order-image-source-review-20261212.md`; `mtk-tphy-nvmem-trim-analysis-20261201.md`; `mtu3-phy-lookup-call-edge-review-20261212.md`; `mtu3-phy-provider-defer-retry-chain-image-source-review-20261214.md`; `devm-of-phy-get-by-index-image-source-review-20261212.md`; `tphy-phy-create-optional-supply-image-source-review-20261212.md`; active `bl8000_initramfs_defconfig` | Factory FDT's USB2/type-3 and USB3/type-4 child path is source-closed at bounded scope across T-PHY probe/provider publication, MTU3 lookup/defer, child creation/supply, xlate/property parsing, generic lifecycle, both USB PHY init/power callbacks, trim slots and unwind order. Exact provider bind success is runtime state and is not required for static closure. Non-USB2/USB3 T-PHY types, generic lower device/sysfs callees and compiled-object parity remain outside this row. |
| `__device_attach()` driver iteration caller | Closed at bounded semantic scope | `device-attach-iteration-image-source-review-20261212.md`; `double-underscore-device-attach-stock-disassembly-20261201.s`; `device-initial-probe-stock-disassembly-20261201.s` | Dead/already-bound branches, bus iteration setup, async eligibility/scheduling, parent PM release and return match active `drivers/base/dd.c`. |
| `__device_attach_driver()` generic match/defer/async callback | Closed at bounded semantic scope | `device-attach-driver-image-source-review-20261212.md`; `device-attach-driver-ghidra-readonly-export-20261212.txt`; `device-attach-driver-stock-kallsyms-lookup-20261212.txt`; `device-attach-driver-call-targets-kallsyms-20261212.txt`; `double-underscore-device-attach-stock-disassembly-20261201.s` | Factory KALLSYMS resolves exact entry and CFI thunk. Match/no-match/defer, deferred-list insertion, async policy/filter and `driver_probe_device()` edge match active source. Next distinct edge is bus-specific matching, including `platform_match()` for the MTU3 platform driver. |
| Platform bus matching and `platform_drv_probe()` → MTU3 callback | Closed statically for factory MTU3 node | `platform-match-image-source-review-20261212.md`; `platform-drv-probe-image-source-review-20261212.md`; `platform-drv-probe-ghidra-readonly-export-20261212.txt`; `platform-drv-probe-stock-kallsyms-lookup-20261212.txt`; `mtu3-platform-driver-defer-flag-image-bytes-20261212.hex`; `platform-match-stock-disassembly-20261201.s`; `platform-match-of-call-kallsyms-20261212.txt`; `mtu3-system-pm-callback-registration-image-data-crosscheck-20261211.md`; `mtu3-of-match-stock-image-bytes-20261212.hex`; `factory-usb-fdt-resource-closure-20261211.md`; `deferred-probe-worker-image-source-review-20261213.md`; `mtu3-deferred-probe-devres-unwind-image-source-review-20261213.md` | `platform_match()` and wrapper branch order agree with active source. Factory `mtu3_driver` points to the exact `mtu3_of_match` table; its `mediatek,mtu3` entry matches `/usb0@11201000`. `prevent_deferred_probe` is zero in the factory MTU3 object and registration leaves it unchanged, so the wrapper preserves MTU3's `-EPROBE_DEFER`; the driver-core queues deferred devices and the factory `deferred_probe_work_func()` retries each active entry through `bus_probe_device()` with matching active-source order. On a probe error, factory `really_probe()` releases devres before its defer/requeue branch, matching active source. This is static control flow, not proof which supplier success triggered the retry or a claim about a particular runtime attempt. The optional generic `driver_deferred_probe_check_state()` helper also matches factory Image at bounded scope: `initcalls_done` selects `-EPROBE_DEFER`; after initcalls, zero timeout warns/returns `-ETIMEDOUT`, otherwise it warns/returns `-ENODEV`. Its recorded callers are pinctrl, IOMMU and genpd; no direct MTU3 caller/runtime invocation is established. See `driver-deferred-probe-check-state-image-source-review-20261214.md`. |
| Platform probe PM-domain gate on MTU3/T-PHY | Closed for authenticated factory FDT | `dev-pm-domain-attach-image-source-review-20261212.md`; `dev-pm-domain-attach-ghidra-readonly-export-20261212.txt`; `genpd-dev-pm-attach-ghidra-readonly-export-20261212.txt`; `pm-domain-attach-stock-kallsyms-lookup-20261212.txt`; `factory-usb-fdt-resource-closure-20261211.md`; `of-count-phandle-with-args-image-source-review-20261212.md` | Image/source branches match. Neither `/usb0@11201000` nor `/usb-phy0@11e40000` has `power-domains`; `genpd_dev_pm_attach()` only enters provider attachment when the property count is exactly one, so this stock path returns zero and introduces no PM-domain defer. This closes only these two FDT nodes, not generic PM-domain behavior. |
| Factory T-PHY/MTU3 driver registration, async policy and attach order | Closed statically at bounded scope | `usb-driver-registration-sync-probe-order-image-source-review-20261212.md`; `usb-driver-registration-async-chain-ghidra-readonly-export-20261212.txt`; `bus-register-ghidra-readonly-export-20261212.txt`; `driver-async-policy-stock-kallsyms-lookup-20261212.txt`; `usb-driver-sync-probe-object-bytes-20261212.hex`; `initcall-descriptor-callbacks-20261201.md` | Factory `bus_register()` enables autoprobe. Both built-in USB drivers have NULL owner and default `probe_type=0`, selecting synchronous attach; OF population precedes level-6 driver registration, T-PHY registration precedes MTU3. This establishes ordering opportunity, not T-PHY probe success/provider-list state. Deferred retry remains a separate workqueue pass. |
| MTU3 first regulator request (`vusb33`) | Closed at bounded static lookup and init-path parity; runtime registration success remains unknown | `mtu3-vusb33-regulator-dummy-image-source-review-20261212.md`; `mtu3-vusb33-regulator-chain-ghidra-readonly-export-20261212.txt`; `regulator-core-initcall-body-ghidra-export-20261212.txt`; `regulator-core-initcall-address-details-20261212.txt`; `regulator-dummy-driver-callback-addresses-20261212.txt`; `dummy-regulator-probe-ghidra-range-20261212.txt`; `factory-usb-fdt-resource-closure-20261211.md` | Factory MTU3 calls `devm_regulator_get("vusb33")` as `NORMAL_GET`; stock FDT lacks `vusb33-supply`. Image/source maps absence to `-ENODEV`, then dummy fallback with full constraints. Level-1 core-initcall descriptor → CFI thunk → `regulator_init` body → dummy init is confirmed. Dummy driver object callback thunk points to probe code which calls `regulator_register()` and stores the result globally. This closes static init wiring only, not runtime registration success. The following mandatory `sys_ck` request and ordered `ref_ck`, `mcu_ck`, `dma_ck`, and `host_ck` requests are reviewed in the adjacent rows; the remaining MTU3 probe and provider/runtime gates remain Partial. |
| MTU3 mandatory clock request (`sys_ck`) | Closed at bounded Image/source/FDT-provider lookup scope; actual provider binding/registration remains unknown | `mtu3-sys-ck-clock-lookup-image-source-review-20261212.md`; `devm-clk-get-ghidra-readonly-export-20261212.txt`; `clock-consumer-provider-lookup-image-source-review-20261211.md`; `factory-usb-fdt-resource-closure-20261211.md`; `mt6877-clock-init-and-usb-supplier-audit-20261201.md`; `clock-of-provider-image-source-review-20261211.md`; `mtu3-stock-resource-provider-defer-graph-20261211.md`; `mt6877-ifrao-gate-onecell-slot-error-image-source-review-20261214.md` | MTU3 requests `sys_ck` after `vusb33` and before optional clocks/PHYs. It is the first missing-clock-provider edge that can defer this probe; later named optional clocks (`ref_ck`, `dma_ck`, `host_ck`) can also propagate provider defer, while absent `mcu_ck` maps `-ENOENT` to NULL. Image `devm_clk_get` preserves `clk_get` errors; OF lookup keeps `-EPROBE_DEFER` when no provider entry matches. Factory FDT maps phandle `0x45`, ID 36 to `infracfg_ao_clk` / `ifrao_ssusb`; initcall ordering gives that provider an earlier registration opportunity, not runtime success. Because IFRAO's 63-entry allocator initializes slots to `ERR_PTR(-ENOENT)`, a failed gate constructor does not make ID 36 NULL; mandatory `sys_ck` returns the error if that provider is published. |
| MTU3 optional clock request (`ref_ck`) | Closed at bounded Image/source/FDT-provider lookup scope; actual provider binding/slot remains unknown | `mtu3-ref-ck-clock-lookup-image-source-review-20261212.md`; `devm-clk-get-optional-stock-20261201.s`; `mtu3-probe-stock-disassembly-20261202.s`; `ssusb-otg-layout-provenance-image-export-20261211.txt`; `factory-usb-fdt-resource-closure-20261211.md`; `clock-consumer-provider-lookup-image-source-review-20261211.md` | Image requests `ref_ck` after `sys_ck`, stores result at `ssusb+0x40`, and propagates errors at `0xffffff8008ca2d84`. `devm_clk_get_optional()` converts only `-ENOENT` to NULL; `-EPROBE_DEFER` propagates. Factory FDT maps phandle `0x7a`, ID 12 to APMIXED `usbpll`. Provider registration/slot population and runtime defer are unproven. |
| MTU3 optional clock request (`mcu_ck`) | Closed at bounded Image/source/FDT lookup scope; runtime lookup state remains unknown | `mtu3-mcu-ck-clock-lookup-image-source-review-20261212.md`; `devm-clk-get-optional-stock-20261201.s`; `mtu3-probe-stock-disassembly-20261202.s`; `factory-usb-fdt-resource-closure-20261211.md` | Image requests optional `mcu_ck` at `0xffffff8008ca2d9c`, stores result at `ssusb+0x48`, and propagates errors at `0xffffff8008ca2da8`. Factory FDT has no `mcu_ck` name/specifier; named lookup's `-ENOENT` becomes NULL, so the static path continues to `dma_ck`. No runtime result or FDT-on-boot identity is inferred. |
| MTU3 optional clock request (`dma_ck`) | Closed at bounded Image/source/FDT-provider lookup scope; actual provider binding/slot remains unknown | `mtu3-dma-ck-clock-lookup-image-source-review-20261212.md`; `devm-clk-get-optional-stock-20261201.s`; `mtu3-probe-stock-disassembly-20261202.s`; `factory-usb-fdt-resource-closure-20261211.md` | Image requests optional `dma_ck` at `0xffffff8008ca2db8`, stores at `ssusb+0x50`, and propagates errors at `0xffffff8008ca2dbc`. Factory FDT maps `<0x45 0x2d>` to `infracfg_ao_clk` ID 45 / `ifrao_apdma`. Optional API preserves provider defer. Runtime bind/slot remains unknown; next request is `host_ck`. |
| MTU3 optional clock request (`host_ck`) | Closed at bounded Image/source/FDT-provider lookup scope; actual provider binding/registration remains unknown | `mtu3-host-ck-clock-lookup-image-source-review-20261212.md`; `devm-clk-get-optional-stock-20261201.s`; `mtu3-probe-stock-disassembly-20261202.s`; `factory-usb-fdt-resource-closure-20261211.md`; `xhci-sys-ck-onecell-slot-image-source-correction-20261215.md` | Image requests optional `host_ck` at `0xffffff8008ca2dd4`, stores at `ssusb+0x58`, and propagates errors at `0xffffff8008ca2de0`. Factory FDT maps `<0x45 0x33>` to `infracfg_ao_clk` ID 51 / `ifrao_ssusb_xhci`. The IFRAO allocator leaves a failed ID 51 gate as `ERR_PTR(-ENOENT)`; the optional-clock wrapper may translate that error to NULL, while provider defer propagates. Runtime provider bind/registration remains unknown. |
| Factory `struct device` layout offsets used by fw_devlink gate | Closed at reviewed fields using the later candidate layout dump; no source patch indicated. | `device-struct-layout-image-vs-source-open-20261212.md`; Image listings `device-add-stock-disassembly-20261201.s`, `device-link-add-stock-image-disassembly-20261201.s`, `of-device-alloc-stock-disassembly-20261202.s`; candidate dump `ufs-hba-layout-clang11-after-kobject-kabi-ufs-gap-20261205.txt`; factory config `diagnostics/android-stock-boot-20261130/kernel-config.txt` | Initial apparent mismatch came from superseded pre-kobject-KABI dump `...after-gap-trim...`. Later dump maps `links +0xc0`, `power.in_dpm_list +0x12c`, `fwnode +0x300`, `devt +0x308`, `id +0x30c`, matching factory accesses. `of_device_alloc()` independently stores the fwnode at `+0x300`. Factory config hash and relevant layout options are recorded in the focused report. This closes only the reviewed field offsets; it is not full object or compiled-code parity. |
| Device supplier ordering (`device_reorder_to_tail`) | Closed at bounded Image/source-semantic scope | `device-reorder-to-tail-image-source-review-20261212.md`; `device-reorder-to-tail-image-export-20261212.json`; `device-reorder-to-tail-stock-disassembly-20261212.s`; `device-reorder-to-tail-stock-xrefs-20261212.tsv`; `device-reorder-to-tail-stock-pseudocode-20261212.c`; `device-link-add-existing-new-links-image-source-review-20261212.md` | Factory Image VA `0xffffff800887db60` matches active `drivers/base/core.c:203–221`: move registered devices and PM-initialized devices to list tails, recurse through children and non-sync-only consumers. Direct xref export records 6 incoming references. Outlined list/PM/klist callees and compiled-object parity remain outside this row. No source discrepancy found.
| `device_add()` private initialization and name gate | Closed at bounded factory Image/source scope | `device-add-private-name-image-source-review-20261213.md`; `device-add-image-evidence-20261213.json`; `device-add-private-name-kallsyms-lookup-20261213.txt`; `device-add-stock-disassembly-20261201.s`; `of-device-allocation-review-20261202.md` | Factory `device_add()` at VA `0xffffff800887fad0` matches active `drivers/base/core.c:2479–2488,2513–2548`: null-device/reference `-EINVAL`, missing private-object allocation `-ENOMEM`, `p->device`/klist/deferred-list initialization, `init_name` conversion, bus-name fallback, and missing-name cleanup. The factory MTU3 OF allocator supplies an already named, zero-allocated platform device, so this route initializes `dev->p`, skips `init_name`, and continues with the existing kobject name. No source discrepancy. Broader `device_add()` registration/error paths remain separately open.
| Device parent kobject selection (`get_device_parent`) | Closed at bounded Image/source-semantic scope | `get-device-parent-image-source-review-20261212.md`; `get-device-parent-image-export-20261212.json`; `get-device-parent-stock-disassembly-20261212.s`; `get-device-parent-stock-xrefs-20261212.tsv`; `get-device-parent-stock-pseudocode-20261212.c`; `of-device-allocation-review-20261202.md` | Factory Image VA `0xffffff8008880528`, called by `device_add()` at `0xffffff800887fc30`, matches active `drivers/base/core.c:2201–2258`: classless parent/bus-root path and class glue-directory lookup/create/error paths. Factory config disables `SYSFS_DEPRECATED`, matching the absent legacy block branch. MTU3 OF allocation uses a zeroed platform device and supplied parent or `platform_bus`; this closes parent-kobject selection only, not the later `kobject_add()`/device registration helpers. No source discrepancy found.
| Device kobject registration (`kobject_add` / `kobject_add_internal`) | Closed at bounded Image/source-semantic control-flow scope; other ktypes and global sysfs/kernfs lifecycle paths remain open | `kobject-add-image-source-review-20261212.md`; `kobject-add-internal-image-source-review-20261212.md`; `sysfs-create-dir-kernfs-image-source-review-20261213.md`; `platform-bus-sysfs-attributes-image-source-review-20261213.md`; `device-ktype-image-bytes-20261213.txt`; corresponding function exports/xrefs; `device-add-stock-disassembly-20261201.s`; `idr-alloc-cyclic-image-source-review-20261214.md`; `idr-alloc-cyclic-image-evidence-20261214.json`; `idr-alloc-cyclic-kallsyms-targets-20261214.txt`; `kernfs-find-ns-name-hash-compare-image-source-review-20261214.md`; `kernfs-name-helper-call-targets-20261214.txt` | Factory `device_add()` reaches wrapper VA `0xffffff800922c60c` at callsite `0xffffff800887fcb0`; `kobject_add_internal()` VA `0xffffff800922d2fc` matches null/name guards, parent ref and kset join, sysfs creation/default-attribute path, success `state_in_sysfs` write, and error rollback/return in active `lib/kobject.c:83–134,217–264`. The nested `sysfs_create_dir_ns()` (`0xffffff80084b2bb4`), `kobject_get_ownership()` (`0xffffff800922c2ac`) and `kernfs_create_dir_ns()` (`0xffffff80084af044`) now also match their active helpers at bounded scope. Factory `device_ktype.default_attrs` is null, so the MTU3 `populate_dir()` loop is empty. Factory platform `dev_groups` selects one unnamed group with exactly `modalias` (`0444`) and `driver_override` (`0644`); `internal_create_group()` (`0xffffff80084b337c`), `sysfs_add_file_mode_ns()` (`0xffffff80084b1d24`) and `__kernfs_create_file()` (`0xffffff80084b1348`) match active source for iteration, file-op selection, allocation and insertion-error unwind. No source discrepancy found. Other ktypes/group tables, global sysfs/kernfs initialization, runtime allocation success and lower allocator/refcount/locking parity remain outside this bounded closure. The kernfs inode `idr_alloc_cyclic()` helper now has a focused Image/source comparison; its WARN/BRK recovery detail and allocator internals remain limited as documented in `idr-alloc-cyclic-image-source-review-20261214.md`. The `kernfs_find_ns()` namespace check, inlined name hash, and hash/namespace/strcmp node comparator are also checked against `dir.c` and `stringhash.h`; see `kernfs-find-ns-name-hash-compare-image-source-review-20261214.md`. Its exact warning record resolves to BRK `0xffffff80084aecbc` with flags `0x0901` (`BUGFLAG_WARNING`, taint 9), matching the active formatted `WARN()`; the 0x0903 adjacent record resolves to another VA and is not attributed here.
| `device_add()` platform callback gate and initial uevent file | Closed at bounded BSS/direct-reference/caller scope; computed-address aliases remain outside proof | `device-add-platform-notify-and-uevent-image-source-review-20261213.md`; `device-add-image-evidence-20261213.json`; `sysfs-create-file-ns-image-evidence-20261213.json`; `sysfs-create-file-ns-image-source-review-20261213.md`; `platform-notify-global-image-evidence-20261213.txt`; `platform-notify-bss-boundary-kallsyms-lookup-20261213.txt`; `platform-notify-defined-adrp-instructions-20261213.txt`; `platform-notify-page-reference-scan-20261213.txt`; `platform-notify-acpi-writer-kallsyms-lookup-20261213.txt` | Factory `platform_notify` lies inside the BSS interval cleared to zero in `__primary_switched`. Ghidra and raw Image page scans found only the `device_add()` read at offset `+0xb48` and no direct store; the conditional CFI callback precedes the `uevent` file call and `attrError` branch. The helper body matches active `sysfs_create_file_ns()` and its ownership/mode arguments. Computed-address aliases remain outside proof. |
| `device_add()` MTU3 OF class/type/group/offline attribute gates | Closed at bounded factory construction/table/control-flow scope; runtime creation remains unknown | `device-add-mtu3-class-and-attribute-gates-image-source-review-20261213.md`; `mtu3-device-add-attrs-allocation-image-evidence-20261213.json`; `platform-bus-type-image-bytes-full-20261213.txt`; `device-add-image-evidence-20261213.json`; `device-struct-layout-image-vs-source-open-20261212.md` | Factory `platform_device_alloc()` calls `__kmalloc` with `__GFP_ZERO`, then `device_initialize()`; active OF setters do not assign `class`, `type` or `groups`. Factory `device_add()` gates at `dev+0x348`, `+0x78`, `+0x350` skip class/type/dev groups. The exact platform bus has NULL `online`/`offline` slots at `+0x60/+0x68`, so the offline sysfs attribute is skipped. No source discrepancy; allocation/sysfs success is not inferred. |
| `device_add()` bus-probe dispatch and interface callbacks | Closed at bounded Image/source dispatch scope; probe success and interface membership remain runtime state | `bus-probe-device-image-source-review-20261213.md`; `bus-probe-device-image-evidence-20261213.json`; `bus-probe-device-kallsyms-lookup-20261213.txt`; `device-add-bus-probe-kallsyms-lookup-20261213.txt`; `usb-driver-registration-sync-probe-order-image-source-review-20261212.md` | Factory `device_add()` calls `bus_probe_device()` at `0xffffff8008880360`. The callee checks bus, honors `drivers_autoprobe` and forwards to `__device_attach(dev,1)`, then walks interfaces under the bus mutex and invokes non-NULL add callbacks. Factory `bus_register()` sets autoprobe to 1. This closes static dispatch/order only; an individual device probe result is unknown. |
| `device_add()` parent-child klist insertion | Closed at bounded caller, helper-body and captured-config scope; runtime parent membership/result and raw spinlock internals remain open | `device-add-parent-child-klist-image-source-review-20261213.md`; `klist-add-tail-image-evidence-20261213.json`; `klist-add-tail-kallsyms-targets-20261213.txt`; `device-add-image-evidence-20261213.json`; `bus-add-device-kallsyms-targets-20261213.txt`; `device-add-stock-disassembly-20261201.s`; captured `diagnostics/android-stock-boot-20261130/kernel-config.txt` | Factory `device_add()` passes child `knode_parent` and parent `klist_children` to exact KALLSYMS `klist_add_tail()` at `0xffffff800922b948`. Its body initializes node links/refcount/owner, calls the parent list's `get` callback, brackets tail insertion with raw spin lock/unlock, and runs exact `__list_add_valid` checks; the callback pointer thunks and validator/lock symbols match factory KALLSYMS. Active `lib/klist.c`, `include/linux/list.h`, `lib/list_debug.c` match at bounded semantic scope. Factory config has `CONFIG_DEBUG_LIST=y`; restored that selector in active defconfig. No runtime membership/result or compiled object/layout parity is claimed. |
| `device_add()` devt sysfs link and failure edge | Closed at bounded Image/source-semantic scope; MTU3 OF path skips this conditional block | `device-add-devt-sysfs-link-image-source-review-20261212.md`; `android-sync-state-driver-core-source-gap-20261201.md`; `device-add-stock-disassembly-20261201.s`; `of-device-allocation-review-20261202.md` | Image `0x80013c–0x800188` expands `device_to_dev_kobj()`/`device_create_sys_dev_entry()`, selects class or `/sys/dev/char`, formats major/minor, calls `sysfs_create_link`, and follows `SysEntryError` cleanup. Active `platform_device_alloc()` kzalloc plus `device_initialize()` and `of_device_alloc()` leave `devt` zero, so MTU3 OF creation skips the major-dependent branch. No source discrepancy. Teardown-side link removal remains a distinct path.
| `device_add()` PM sysfs and PM-list registration gates | Partial; no-PM consumers/producers, wakeup class initialization, PM attribute tables and show callbacks, and the `dpm_sysfs_add()` merge/rollback helpers `sysfs_merge_group()` and `sysfs_unmerge_group()` plus its `kernfs_find_and_get_ns()` and direct kernfs lookup/removal/put callees are source-checked; the factory base `power` group creation path and its temporary kernfs reference are also compared; broader registration details remain open | `dpm-sysfs-no-pm-image-source-review-20261213.md`; `dpm-sysfs-attribute-groups-image-source-review-20261214.md`; `sysfs-unmerge-group-image-source-review-20261214.md`; `kernfs-find-and-get-ns-image-source-review-20261214.md`; `kernfs-unmerge-kernfs-helper-image-source-review-20261214.md`; `sysfs-merge-group-image-source-review-20261214.md`; `dpm-sysfs-base-group-create-image-source-review-20261214.md`; `kernfs-get-image-source-review-20261214.md`; `device-pm-check-callbacks-image-source-review-20261214.md`; `wakeup-class-create-image-source-review-20261213.md`; `wakeup-class-registration-chain-full-image-evidence-20261213.json`; `class-ktype-image-data-evidence-20261213.txt`; `class-sysfs-ops-image-data-evidence-20261213.txt`; `class-ktype-callback-targets-kallsyms-lookup-20261213.txt`; `class-sysfs-ops-call-targets-kallsyms-lookup-20261213.txt`; `class-register-call-targets-kallsyms-lookup-20261213.txt`; `kobject-set-name-kallsyms-lookup-20261213.txt`; `kobject-set-name-call-targets-kallsyms-lookup-20261213.txt`; `kobject-uevent-image-source-review-20261213.md`; `kobject-uevent-chain-image-evidence-20261213.json`; `device-add-class-klist-callback-image-source-review-20261213.md`; `class-klist-callback-image-evidence-20261213.json`; `class-klist-get-cfi-thunk-20261213.s`; `class-klist-put-cfi-thunk-20261213.s`; `kobject-actions-image-data-evidence-20261213.txt`; `diagnostics/android-stock-boot-20261130/kernel-config.txt`; `diagnostics/android-stock-boot-20261130/identity.txt`; `kobject-uevent-call-targets-kallsyms-lookup-20261213.txt`; `class-release-image-evidence-20261213.json`; `class-release-ns-callbacks-address-range-20261213.txt`; `class-child-ns-address-ref-evidence-20261213.txt`; `kset-register-call-targets-kallsyms-lookup-20261213.txt`; `wakeup-sysfs-tables-image-20261213.tsv`; `wakeup-show-functions-image-evidence-20261213.json`; `wakeup-show-thunks-image-20261213.txt`; `platform-bus-sysfs-attributes-image-source-review-20261213.md`; `sysfs-create-dir-kernfs-image-source-review-20261213.md`; `device-add-devtmpfs-disabled-image-config-review-20261214.md`; `device-add-devtmpfs-kallsyms-lookup-20261214.txt`; `device-pm-add-list-registration-image-source-review-20261214.md`| The four factory PM `attribute_group` objects now have a read-only table export: base power attrs are empty for the captured `PM_ADVANCED_DEBUG=n`, runtime/wakeup/latency-tolerance attribute names and modes match active source and captured `PM_AUTOSLEEP=n`; the base pointer is in startup-cleared BSS. See `dpm-sysfs-attribute-groups-image-source-review-20261214.md`. Factory `device_pm_check_callbacks()` also has a focused raw/pseudocode/xref export and matches active `main.c:2138–2165` for bus/class/type/PM-domain/driver callback-presence checks and `no_pm_callbacks` update; see `device-pm-check-callbacks-image-source-review-20261214.md`. Factory `dpm_sysfs_add()`, `device_pm_add()` and `device_pm_remove()` all test bit 7 at `dev+0x12c`; the active tree restores the `no_pm` field/API and matching early returns. The wakeup-source wrapper/device-create branch, CPU-device flag producer, and wakeup class init→`__class_create()`→`__class_register()`→`kset_register()` path now match active source at bounded scope. Factory data confirms one NULL-terminated `wakeup_source_group`, ten read-only attributes in active-source order and NULL stores; all ten show handlers match active source callbacks. Factory `class_ktype` now has a 0x40-byte table/layout review: `class_release`, `class_sysfs_ops` (`class_attr_show/store`), NULL `default_attrs`, `class_child_ns_type`, and NULL `namespace`/`get_ownership` match `drivers/base/class.c:48–84` and `include/linux/kobject.h:145–151`; see `wakeup-class-create-image-source-review-20261213.md`. Factory `kobject_uevent()` → `kobject_uevent_env()` → `add_uevent_var()` now matches active source for wrapper forwarding, parent/kset lookup, suppress/filter/name exits, environment construction, KOBJ_ADD/REMOVE state bits, sequence locking, netlink return handling and cleanup; confirmed environment layout mismatch was fixed to 64 pointers/4096 bytes. See `kobject-uevent-image-source-review-20261213.md`. Factory `class_release()` and `class_child_ns_type()` bodies now match `drivers/base/class.c:48–70`; see the callback range and pseudocode exports in `wakeup-class-create-image-source-review-20261213.md`. Factory `klist_class_dev_get/put` bodies and their CFI thunks now match `class.c:120–132`; `device_add()` passes `knode_class` and `class->p->klist_devices` to `klist_add_tail()` under the class mutex. Runtime insertion and callbacks remain unknown. The matching stock `linux_banner` and captured config now confirm `CONFIG_UEVENT_HELPER=n` for this factory build (see the uevent review). The captured same-build stock config also has `CONFIG_DEVTMPFS=n`; factory `device_add()` has no create-node call after the successful devt sysfs-link branch, and the 168,096-symbol Image KALLSYMS has no devtmpfs create/delete helpers. Changed the active `bl8000_initramfs_defconfig` selector from y to n; rationale and evidence are in `device-add-devtmpfs-disabled-image-config-review-20261214.md`. Remaining: runtime uevent callbacks/listeners and broader `device_add()` error/unwind coverage. Factory `kobject_set_name()` / `_vargs()` are now exported and match `lib/kobject.c:273–327` for allocation, optional slash escaping, old-name release, assignment, wrapper return and stack-canary path; the selected `"wakeup"` name contains no slash. Runtime allocation success remains unknown. Factory `device_add()` also matches the `DevAttrError` caller unwind after `dev_attr_dev` creation fails: `device_pm_remove()` → PM sysfs removal helper → `bus_remove_device()`; see `device-add-dev-attribute-error-unwind-image-source-review-20261213.md`; `device-add-kobject-add-error-unwind-image-source-review-20261213.md`; `device-add-get-device-parent-error-unwind-image-source-review-20261214.md`; exact factory `dpm_sysfs_remove()` at `0xffffff8008890b58` now has raw/pseudocode/xrefs and KALLSYMS identity in `dpm-sysfs-remove-image-source-review-20261213.md`. Its no-PM gate and latency-QoS → QoS constraints destroy → runtime group → wakeup group → base PM group cleanup match active source. The inlined `device_add_class_symlinks()` route is also checked: optional OF-link errors only warn; required class-link failures roll back prior links and reach `SymlinkError`, matching active source. See `device-add-class-symlink-error-image-source-review-20261213.md`. The inlined `device_add_attrs()` class/type/device-group path and later `online`-file failure rollback now match active source; MTU3 takes NULL class/type/groups and skips `online`. See `device-add-attrs-group-rollback-image-source-review-20261213.md`. The factory `kobject_add()` caller error edge now also matches its pre-registration cleanup: it preserves the errno and avoids `KOBJ_REMOVE`/`kobject_del()` when add fails; see `device-add-kobject-add-error-unwind-image-source-review-20261213.md`. Other unwind labels and nested sysfs internals remain open. The complete factory device_del() main CFG at 0xffffff8008880714 is now compared with active core.c:2763–2825, including bus/parent/devt/class/notifier gates and teardown order; see device-del-main-cfg-image-source-review-20261214.md. Its device_remove_properties() helper at 0xffffff800888e1a8 also matches drivers/base/property.c for primary/secondary property-set ownership and release; see device-remove-properties-image-source-review-20261214.md. Focused fwnode-clear and purge-list corrections are separately documented. The device_del() call to driver_deferred_probe_del() at 0xffffff80088809bc is now independently exported and matches drivers/base/dd.c:133–142 for empty/nonempty list handling, debug gate, unlink/init and mutex order; see driver-deferred-probe-del-image-source-review-20261214.md. The common sysfs_remove_groups() wrapper used by attribute rollback and bus/device teardown also now matches its Image loop at 0xffffff80084b39b4; see sysfs-remove-groups-image-source-review-20261214.md. This closes only the wrapper, not sysfs_remove_group()/kernfs internals, other unwind labels, or the remaining device_add()/OF teardown closure. Focused comparison of factory `device_pm_add()` at VA `0xffffff8008896ad4` now covers the no-PM early return, callback-check and lock order, parent-prepared warning, `DEBUG_LIST` validation-gated tail insertion and unconditional `in_dpm_list` flag update; it matches `main.c`, `list.h` and the archived `DEBUG_LIST=y` config. No source discrepancy; runtime membership remains unknown.|
| MTU3 SSUSB probe/start/OTG state | Partial, state-machine slices closed | `driver-bound-deferred-reprobe-image-source-review-20261213.md`; `fw-devlink-resume-image-source-review-20261213.md`; `mtu3-of-fwdevlink-supplier-graph-image-source-review-20261214.md`; `of-devlink-default-captured-bootargs-image-review-20261213.md`; `mtu3-config-ep-custom-register-image-source-review-20261213.md`; `mtu3-probe-property-store-image-source-correction-20261213.md`; `mtu3-shared-resource-init-unwind-image-source-review-20261213.md`; `mtu3-deconfig-ep-reset-image-source-review-20261213.md`; `mtu3-vbus-normal-get-image-source-review-20261213.md`; `mtu3-vbus-map-name-fallback-image-fdt-review-20261213.md`; `regulator-vbus-supply-alias-image-source-review-20261213.md`; `mtu3-dma-mask-image-source-review-20261213.md`; `mtu3-pm-runtime-get-sync-image-source-review-20261213.md`; `mtu3-rpm-resume-inflight-retry-image-source-review-20261213.md`; `mtu3-rpm-resume-parent-gate-image-source-review-20261213.md`; `mtu3-rpm-resume-callback-image-source-review-20261213.md`; `mtu3-runtime-pm-concrete-callback-image-source-review-20261214.md`; `mtu3-runtime-callback-target-image-evidence-20261214.json`; `mtu3-runtime-suspend-callback-image-evidence-20261214.json`; `mtu3-platform-runtime-pm-kallsyms-lookup-20261214.txt`; `platform-dev-pm-ops-image-data-20261214.txt`; `mtu3-pm-ops-runtime-slots-image-data-20261214.txt`; `mtu3-stock-resource-provider-defer-graph-20261211.md`; `mtu3-probe-startup-route-review-20261202.md`; `mtu3-dr-mode-image-source-recheck-20261214.md`; `mtu3-get-ssusb-rscs-source-review-20261205.md`; `mtu3-probe-host-init-error-unwind-review-20261211.md`; `mtu3-host-init-populate-return-reachability-image-review-20261214.md`; `xhci-mtk-probe-image-source-review-20261214.md`; `mtu3-probe-otg-switch-init-error-unwind-image-source-review-20261214.md`; `mtu3-probe-otg-switch-error-string-image-bytes-20261214.txt`; `mtu3-gadget-start-image-source-review-20261214.md`; `mtu3-gadget-stop-image-source-review-20261214.md`; `usb-gadget-giveback-image-source-review-20261214.md`; `mtu3-nuke-all-ep-image-source-review-20261214.md`; `mtu3-nuke-all-ep-image-source-review-20261214.md`; `mtu3-gadget-start-image-evidence-20261214.json`; `mtu3-gadget-start-kallsyms-targets-20261214.txt`; `mtu3-otg-role-switch-register-error-unwind-image-source-review-20261214.md`; `ssusb-gadget-setup-failure-cleanup-image-source-review-20261214.md`; `mtu3-deferred-probe-devres-unwind-image-source-review-20261213.md`; `ssusb-wakeup-property-source-review-20261202.md`; `of-platform-bus-probe-review-20261202.md`; `of-platform-populate-active-source-image-review-20261211.md`; `of-platform-bus-create-recursion-image-source-review-20261211.md`; `ssusb-role-switch-state-machine-20261201.md`; `ssusb-otg-switch-init-analysis-20261201.md`; `ssusb-set-mailbox-stock-pseudocode-20261211.txt`; `ssusb-phy-power-image-source-review-20261211.md`; `ssusb-ip-sw-reset-image-source-review-20261211.md`; `ssusb-host-enable-image-source-review-20261211.md`; `ssusb-host-disable-image-source-review-20261211.md`; `mtu3-system-pm-image-source-review-20261211.md`; `mtu3-system-pm-callback-registration-image-data-crosscheck-20261211.md`; `mtu3-tracepoint-reconstruction-20261201.md`; `ssusb-otg-gap-work-layout-review-20261211.md`; `xhci-secondary-event-ring-usb-hcd-dispatch-image-source-gap-review-20261214.md`; `xhci-get-sec-event-ring-phys-addr-image-source-review-20261214.md`; `usb-transfer-ring-controller-id-stop-endpoint-api-image-source-review-20261214.md`; `mtu3-probe-top-level-cfg-image-source-review-20261214.md`| System suspend/resume bodies and factory `mtu3_driver.driver.pm` callback registration now have bounded Image/source closure: restored SMC request 0/1, suspend `ssusb_ip_sleep()`, and resume PHY-error IP-sleep unwind. For the authenticated factory merged FDT, `/usb0@11201000` has neither `wakeup-source` nor `mediatek,syscon-wakeup`; the Image-selected parser branch disables wakeup and returns before syscon/regmap lookup. It also lacks `mediatek,u3p-dis-msk`; zero-initialized `ssusb_mtk` therefore retains mask 0, so that optional property does not disable a USB3 port on the static stock input. The early `mtu3_probe()` 32-bit DMA-mask request/error-normalization branch and subsequent runtime-PM get/ignored-return edge are checked; caller-specific `rpm_resume()` in-flight, parent gating, `__rpm_callback` supplier/callback dispatch, memalloc_noio wrapping, and success/error status updates also match active source at bounded scope. No source discrepancy was found in these slices. Factory `platform_bus_type.pm` resolves through `platform_dev_pm_ops.runtime_resume` to `pm_generic_runtime_resume`; factory `mtu3_pm_ops.runtime_resume` is NULL, so the generic wrapper returns zero without calling an MTU3 runtime callback. The paired runtime-suspend callback also resolves to `pm_generic_runtime_suspend`; its MTU3 slot is NULL and its generic wrapper returns zero. This closes the concrete runtime callback-target gap only. Runtime supplier-link state, whether the callback ran, and overall `pm_runtime_get_sync()` result remain unknown. A separate Image/source comparison found and corrected the omitted `mtu3_config_ep()` custom endpoint-mask writes at MAC `+0x828/+0x860`; details are in `mtu3-config-ep-custom-register-image-source-review-20261213.md`. The retained `mtu3_probe` pseudocode/raw listing then exposed a mistaken earlier field-offset transcription: the active source cyclically assigned `clk-mgr`, `spm-mgr`, and `noise-still-tr`; factory stores actually target `ssusb+0x161/+0x162/+0x149` respectively, independently confirmed by the Image consumers. Corrected the three assignments in `mtu3_plat.c`; see `mtu3-probe-property-store-image-source-correction-20261213.md`. The source property-store mapping in `mtu3-probe-property-field-mapping-20261201.md` is superseded by its correction addendum. The compiler-inlined `ssusb_rscs_init()` sequence in `mtu3_probe()` is also compared at bounded scope: vusb33 enable → ordered clock enable → PHY init loop → PHY power-on loop; init and power-on failures unwind the successful prefix in the Image-observed order, matching active helpers. See `mtu3-shared-resource-init-unwind-image-source-review-20261213.md`. Runtime supplier/callback success remains unknown. The OTG `ssusb_otg_switch_init()` failure caller branch now also matches factory diagnostic, host/gadget/resource unwind order, and saved-errno return; active source was corrected to add the missing `failed to initialize switch` log. See `mtu3-probe-otg-switch-init-error-unwind-image-source-review-20261214.md`. A separate static check follows the nested role-switch registration error: if registration fails after sysfs-group creation, the failed-probe path has no explicit `ssusb_otg_switch_exit()`/`sysfs_remove_group()`; active source matches this Image edge. See `mtu3-otg-role-switch-register-error-unwind-image-source-review-20261214.md`. The UDC-registration failure returned by `mtu3_gadget_setup()` now also has a focused caller-unwind comparison: the Image disables wakeup, disables the device block, frees QMU/endpoint storage, clears `ssusb->u3d`, and returns the original error, matching active `ssusb_gadget_init()`. See `ssusb-gadget-setup-failure-cleanup-image-source-review-20261214.md`. The authenticated MTU3 host-init path now has a return-reachability cross-check: OF child-create results are ignored by `of_platform_populate()`, which returns zero for the non-NULL factory node; child-probe errors cannot trigger `ssusb_host_init()` caller unwind. This narrows the earlier conditional VBUS-error note; see `mtu3-host-init-populate-return-reachability-image-review-20261214.md`. The factory host child `xhci0@11200000` now has a bounded Image/source/FDT comparison: `xhci_mtk_probe` regulator/clock acquisition order, required MAC/IRQ and optional IPPC handling, HCD setup and failure unwind match active `xhci-mtk.c`; regulator lookup outcomes, child binding/retry and runtime remain unproven. See `xhci-mtk-probe-image-source-review-20261214.md`. The UDC `udc_start` callback `mtu3_gadget_start()` at `0xffffff8008caa05c` now matches active source for duplicate-bind rejection, lock/state update, peripheral-only `mtu3_start()` dispatch, unlock and return; authenticated factory `dr_mode=otg` takes the no-direct-start branch. See `mtu3-gadget-start-image-source-review-20261214.md`. Broader MTU3 probe/start closure remains open. The exact `mtu3_deconfig_ep()` body confirms matching `U3D_EP_RST` direction masks and confirms factory teardown leaves `+0x828/+0x860` latched, matching the active source; see `mtu3-deconfig-ep-reset-image-source-review-20261213.md`. Active `of_platform_bus_probe()`/`of_platform_populate()` now match the reviewed helper-return and supplier-sync behavior; `of_platform_bus_create()` recursion also continues after a child error as in the Image. Its inlined device-allocation/supplier/resource internals remain open. The candidate source is not compiled to an object. MTU3 trace family/config/Kbuild routing is source-reviewed and factory config selectors restored in defconfig, but post-edit resolved config/object list remains unverified. The two work-item layout spans are now closed as the `work_struct` Android KABI reserves. The first PHY-get error path and devres release before deferred retry now have a bounded Image/source review. The joined factory MTU3 → PHY lookup/provider registration → deferred retry control-flow chain is now recorded in `mtu3-phy-provider-defer-retry-chain-image-source-review-20261214.md`; this closes that bounded static subchain only. Remaining: other helper/caller sites and the still-open boot-critical DT/probe branches. The 2026-12-11 mailbox case table/notifier offsets, `ssusb_phy_power_on/off` loops, and `ssusb_ip_sw_reset` and `ssusb_host_enable/disable` bodies are closed at bounded control-flow/source-semantic level; a missing `CTRL2.DEV_PDN` set was restored in source. The complete saved `mtu3_probe()` top-level CFG now matches active `mtu3_plat.c:482–586` for allocation/DMA gate, best-effort rename, resource-return gate, PM/async-suspend order, mode dispatch, nested error cleanup labels, common teardown and success-only DP work initialization. See `mtu3-probe-top-level-cfg-image-source-review-20261214.md`. The factory `ssusb_role_sw_get` getter also matches active source at VA `0xffffff8008cade04`: its return is derived from `is_host`, so after the successful initial NONE-to-host-exit/ID_FLOAT sequence a later getter call reports DEVICE (2), although `latest_role` is NONE; this is static composition only (`ssusb-role-switch-getter-image-source-review-20261214.md`). The factory-selected `udc_stop` callback `mtu3_gadget_stop()` is now compared at bounded raw/source scope; its exact `mtu3_nuke_all_ep()` call is restored in `stop_activity()` in place of the duplicate endpoint loop. This covers a stop/unbind callback, not successful probe startup. See `mtu3-gadget-stop-image-source-review-20261214.md`. The generic `usb_gadget_giveback_request()` tracepoint and CFI-checked completion callback also match active `core.c` at bounded scope; see `usb-gadget-giveback-image-source-review-20261214.md`. The saved config’s `CONFIG_USB_LED_TRIG=n` is supporting but not Image-bound evidence; the Image itself has no request-status branch. This does not close the broader MTU3 startup row or establish a runtime ACM completion. Factory `mtu3_nuke_all_ep()` body is now separately compared: busy marking, empty-list return, non-EP0 flush, EP0/IN/OUT order, and `-ESHUTDOWN` giveback match `mtu3_gadget.c`; see `mtu3-nuke-all-ep-image-source-review-20261214.md`. Row 66 stays Partial. This closes the helper at bounded source-semantic scope; it does not close the whole MTU3 probe/start/OTG row. Nested helpers and remaining probe/role/provider gates remain Partial; no runtime result is inferred. In xHCI start, the exact embedded Image IKCONFIG (factory-image-ikconfig-embedded-20261215.config, SHA-256 4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d) confirms CONFIG_PCI=n, CONFIG_USB_XHCI_DBGCAP=n, and CONFIG_DEBUG_FS=n; active inline stubs explain the absent MSI/DbC/debugfs calls in factory xhci_run() at config/source-semantic scope. This is not compiled-object or runtime proof; see xhci-hcd-callback-table-run-image-source-review-20261214.md. Device-role entry is now compared at the PHY-mode and mailbox boundary: the factory loop passes USB_DEVICE mode 6/submode 0 in ascending PHY order, logs but ignores per-PHY errors, then reaches power-on/reset/device-enable and VBUS_VALID side effects; active source and authenticated PHY order agree. See ssusb-device-role-phy-mode-loop-image-source-review-20261215.md. This remains conditional source flow, not proof of a DEVICE role, successful PHY operation, gadget start, or ACM. The role caller also ignores mtu3_device_enable() at Image VA 0xffffff8008cad7dc and proceeds to VBUS_VALID; helper failure is not a role-transition abort on this branch.|
| OF platform population for factory MTU3/xHCI path | Closed at bounded static source/FDT scope; unrelated node/runtime outcomes remain outside the claim | `fw-devlink-resume-image-source-review-20261213.md`; `of-devlink-default-captured-bootargs-image-review-20261213.md`; `of-platform-population-bl8000-usb-static-closure-review-20261214.md`; `of-platform-default-populate-review-20261202.md`; `of-platform-populate-active-source-image-review-20261211.md`; `of-platform-bus-create-recursion-image-source-review-20261211.md`; `of-platform-device-create-pdata-image-source-review-20261212.md`; `of-device-allocation-review-20261202.md`; `of-device-add-review-20261202.md`; `of-platform-bus-create-auxdata-image-source-review-20261212.md`; `of-platform-bus-create-primecell-image-source-review-20261212.md`; `of-platform-skipped-node-table-image-source-review-20261212.md`; `sysfs-create-dir-kernfs-image-source-review-20261213.md`; `platform-bus-sysfs-attributes-image-source-review-20261213.md`; `device-ktype-image-bytes-20261213.txt`; `of-default-bus-match-table-image-bytes-20261214.txt`; `mtu3-host-init-populate-return-reachability-image-review-20261214.md`; `xhci-mtk-probe-image-source-review-20261214.md`; `mtu3-phys-fwdevlink-supplier-gate-image-source-review-20261213.md`; `platform-of-irq-resolution-review-20261202.md` | Factory `of_platform_device_create_pdata` includes the ignored-return `of_reserved_mem_device_init_by_idx(dev, dev->of_node, 0)` call after MSI setup and before `of_device_add`; this was missing in the active stock-reconstruction source and is now restored. `of_device_alloc` bounded resource-count/allocation/fill/ownership/name flow is source-closed. For the authenticated merged factory FDT, the MTU3 node supplies two identity-mapped memory ranges and one interrupt specifier; inclusive ranges and exact inputs are recorded in `of-device-allocation-review-20261202.md`. Same-run post-LK `live.dtb` retains these MTU3 resource and interrupt inputs. The Linux virq mapping, runtime resource creation, and other LK handoffs remain unproven. The `of_device_add` wrapper is rechecked against the active reconstruction tree at `drivers/of/device.c` and matches the Image guard/name/id/NUMA/device_add order. Its `device_add()` parent-kobject selection through `get_device_parent()` and nested kobject/sysfs directory-creation path now have bounded Image/source reviews; factory `device_ktype.default_attrs` is zero, so the MTU3 `populate_dir()` loop is skipped. Factory platform bus data selects one unnamed device group with `modalias` and `driver_override`; their group/file creation wrappers and error unwind match active source at bounded scope. Other bus-specific group tables and exact runtime sysfs creation results remain open. `of_platform_bus_create` strict-compatible gate, exact one-entry `operating-points-v2` skip table, `OF_POPULATED_BUS` gate, auxdata matching/fallback, platform-device create/match gate, child iteration/error-ignore behavior, populated-flag write and configured PrimeCell/AMBA branch match factory at bounded scope. Factory MTU3 OF creation, source resource fill, IRQ translation inputs, fw_devlink-before-probe ordering, and the conditional xHCI child population call are now closed at bounded static scope. Runtime device/resource/IRQ-domain success, unrelated platform nodes, and compiled-object parity are not claimed. |
| USB roles / MTK extcon / Type-C role source | Partial | `factory-extcon-mtu3-role-lookup-image-source-review-20261213.md`; `device-connection-add-image-source-review-20261213.md`; `device-connection-remove-image-source-review-20261213.md`; `usb-role-switch-core-source-closure-20261204.md`; `usb-stock-role-switch-endpoint-closure-20261205.md`; `extcon-probe-source-closure-20261204.md`; `usb-get-dr-mode-image-source-review-20261213.md`; `mtk-typec-switch-register-error-normalization-image-source-review-20261213.md`; `fusb304-switch-registration-pinctrl-error-unwind-image-source-review-20261213.md`; `fusb304-optional-pinctrl-state-lookups-image-source-review-20261213.md`; `fusb304-cfi-target-image-evidence-20261214.md`; `fusb304-orientation-callback-image-source-review-20261214.md`; `mtk-typec-mux-set-cfi-dispatch-image-source-review-20261214.md`; `typec-mux-register-image-source-review-20261214.md`; `typec-switch-register-image-source-review-20261214.md`; `typec-unregister-image-source-review-20261214.md`; `mtk-typec-mux-switch-probe-error-unwind-image-source-review-20261213.md`; `pi3usb30532-factory-image-applicability-review-20261213.md`; `usb-role-provider-initcall-order-image-source-review-20261213.md`; `device-connection-add-image-source-review-20261213.md`; `device-connection-remove-image-source-review-20261213.md`; connection lookup evidence | Factory `usb_get_dr_mode()` accepts five strings including vendor `drd`; the missing enum/table entry was restored in active source while existing numeric enum values were preserved. The authenticated MTU3 FDT value `otg` remains enum 3. The factory Type-C switch wrapper normalizes every generic registration error to `-EINVAL`; active source was corrected. Its duplicate-parent field scan reads record `+0` but the factory wrapper never writes that slot; active source preserves the observed behavior. FUSB304 switch-registration failure and post-registration pinctrl-get unwind match active source; all four pinctrl-state lookups are optional and clear failed lookups to NULL before continuing, also matching active source. Its 0x20-byte allocation tail is unreferenced in the three KALLSYMS-named FUSB code bodies, and its CFI callback entry is now traced to the exact FUSB body and accepted Type-C switch dispatch; see `fusb304-cfi-target-image-evidence-20261214.md`. The `fusb304_switch_set()` NONE/NORMAL/REVERSE/default branches and ignored pinctrl return values also match active source; see `fusb304-orientation-callback-image-source-review-20261214.md`. Factory generic `typec_mux_register()` and `typec_switch_register()` validation, zeroed 0x3c0 allocations, descriptor/device field stores, shared `typec_mux` class with distinct `mode_switch`/`orientation_switch` device types, parent naming, `device_add()` error release and returned errors match active `drivers/usb/typec/mux.c:118-151,308-340` at bounded source-semantic scope; switch/mux unregister NULL/error-pointer gates and `device_unregister()` calls also match; see `typec-mux-register-image-source-review-20261214.md`, `typec-switch-register-image-source-review-20261214.md` and `typec-unregister-image-source-review-20261214.md`. Factory Type-C provider probe's switch-then-mux registration and rollback behavior match active source, including the observed unfreed context on registration errors. PI3USB30532 parity is removed from this Image's compiled-driver scope by the absent factory Image KALLSYMS names/string and captured stock config selector unset; config is not cryptographically bound to Image. Factory driver initcalls order the Type-C bridge, FUSB304, MTU3, then late-initcall extcon. Active Kbuild/linker source now establishes the same relative level-6 order for these drivers; generated candidate archive/ELF addresses and final resolved config remain unverified. The factory `device_connection_add()` and `device_connection_remove()` wrappers now match active list locking, `__list_add_valid()`/`__list_del_entry_valid()` gates, tail insertion, unlink and poison stores at bounded scope; extcon adds before lookup and removes its connection from the matching teardown path. See their focused reports. Wrapper KALLSYMS identities and runtime provider/role results remain unproven, as does exact candidate intra-level linked order. Complete role-source parity remains open. |
| UDC, ConfigFS, ACM function | Static registration/config intent closed; complete runtime composition partial | `gadget-cfs-init-vendor-delta-20261201.md`; `configfs-android-gadget-reconstruction-20261201.md`; `acmmod-init-stock-function-review-20261201.md`; `initcall-reconstruction-review-20261201.md` | Stock registers the ACM function and expected initcall entries. Exact userspace composition/bind on an active-tree candidate is not proven and cannot be tested before audit closure. |

**2026-12-13 migration-lock addendum (row 845):** Factory `migrate_pages()`'s failed page-lock acquisition branch (`0xffffff80083f3c90` → `FUN_ffffff8009241e58`) checks force and `PF_MEMALLOC`, then waits for `PG_locked` to clear and atomically acquires it. This matches active `__unmap_and_move()` → `lock_page()` → `__lock_page()` / `wait_on_page_bit_common()` at bounded scope. KALLSYMS identity for the factory helper remains unresolved. Full evidence: `page-lock-slowpath-image-source-review-20261213.md` plus indexed raw/pseudocode and xrefs. This closes only the slow-lock edge; allocator/GIC row 845 remains Partial for following migration, rmap/PTE, slowpath/reclaim and accounting paths. Static only; no build/test/device/boot/flash.

**2026-12-13 migration-writeback addendum (row 845):** The saved factory `migrate_pages()` listing's `PG_writeback` branch applies the full-sync mode-class and pass/force gates, returns `-EBUSY` for other modes, retains `-EAGAIN` for full-sync before the forced pass, and waits on bit `0xf` only for full-sync forced passes. This matches active `__unmap_and_move()` lines 1030–1055 and the corrected `PG_writeback=15` layout at bounded scope. Evidence: `page-writeback-migration-gate-image-source-review-20261213.md`, indexed under `migrate_pages`. Row 845 remains Partial; anon-vma/rmap/PTE and remaining allocator/reclaim/accounting closure remain open. Static only; no build/test/device/boot/flash.

**2026-12-13 migration anon_vma addendum (row 845):** Factory `migrate_pages()` calls `page_get_anon_vma()` at `0xffffff80083f3d00` on the anonymous mapping path. The indexed callee validates mapping tag/cache key and mapped state, acquires the reference and rechecks; active `mm/rmap.c` matches. With captured `CONFIG_KSM=n`, active `!PageKsm()` compiles away, matching the factory call-site test. Evidence: `migrate-page-anon-vma-acquire-image-source-review-20261213.md` plus caller/callee indexed exports. Row 845 remains Partial; new-page lock, unmap/rmap/PTE and allocator/reclaim/accounting paths remain open. Static only; no build/test/device/boot/flash.

**2026-12-13 destination-page lock addendum (row 845):** Factory's `trylock_page(newpage)` gate returns `-EAGAIN` if `PG_locked` was set or the atomic attempt failed, drops any anon_vma reference, then follows source-page cleanup. This matches the active `__unmap_and_move()` `out_unlock` path. Evidence: `migration-newpage-lock-gate-image-source-review-20261213.md`, indexed under `migrate_pages()`. Row 845 remains Partial; successful destination lock, `try_to_unmap()`, migration-PTE restoration and allocator/reclaim/accounting paths remain open. Static only; no build/test/device/boot/flash.

**2026-12-13 migration unmap/PTE caller addendum (row 845):** The successful destination-lock caller branch invokes factory `try_to_unmap(page, 0x19, NULL)`, sets `page_was_mapped`, rechecks `page_mapped()`, then migrates only when mappings are gone. Cleanup selects new page on success or old page on failure for migration-PTE restoration. These arguments and caller branches match active `mm/migrate.c:1112–1124`; exact identity/body of the expanded restore target at `0xffffff80083dca64` remain unresolved. Evidence: `migration-unmap-and-pte-restore-caller-image-source-review-20261213.md`, indexed under `migrate_pages()`. Row 845 remains Partial; restore-walker internals and other allocator/reclaim/accounting gaps remain open. Static only; no build/test/device/boot/flash.

**2026-12-13 null-mapping/private-buffer addendum (row 845):** Factory checks the null source mapping and private-state bits, then calls Ghidra auto-named `FUN_ffffff80084574d8` (`0xffffff80083f3db8`) before retaining `-EAGAIN` cleanup. Its lock/writeback gate, mapping-private lock, buffer drop/dirty cleanup and detached-buffer release order matches active `fs/buffer.c::try_to_free_buffers()`; factory KALLSYMS identity remains unresolved. Evidence: `migration-null-mapping-private-buffer-release-image-source-review-20261213.md` with indexed function export/xrefs. This is a bounded sub-edge; row 845 remains Partial. Static only; no build/test/device/boot/flash.

**Correction, 2026-12-13:** The migration-PTE cleanup call target `0xffffff80083dca64` is resolved by existing factory KALLSYMS as `rmap_walk()`, and its anon/file dispatcher already has a bounded Image/source review. Supersedes the preceding addendum's “exact identity unresolved” wording; `remove_migration_pte()` callback and its PTE/TLB details remain open. See updated `migration-unmap-and-pte-restore-caller-image-source-review-20261213.md` and `rmap-walk-dispatch-image-source-review-20261212.md`. Row 845 remains Partial.

**Correction, 2026-12-13:** The remaining callback is now exact factory KALLSYMS `remove_migration_pte$6311d717071270ab9821324202a3f988` at `0xffffff80083f2b9c`. Its normal captured-config PTE restoration path matches active `mm/migrate.c`; see `remove-migration-pte-image-source-review-20261213.md`. This supersedes “callback body open” above for the compared ordinary 4-KiB path. KSM/THP/hugetlb/device branches and full PTE/TLB/runtime helper behavior remain outside scope; row 845 is still Partial.

**2026-12-13 migration cleanup addendum (row 845):** Factory's `unlock_page(newpage)` is reached only after destination lock acquisition; cleanup then releases optional anon_vma and source-page locks. Success drops the destination reference with `__put_page()` for movable pages or calls `putback_lru_page()` for LRU pages. This matches the active `__unmap_and_move()` cleanup at bounded scope. Evidence: `migration-page-lock-release-and-success-ref-image-source-review-20261213.md`, indexed under `migrate_pages()`. Row 845 remains Partial.
| Candidate/runtime attribution | Historical evidence only; not a closure gate | `usb103-runtime-acm-path-20261201.md`; `usb103-memory-handoff-runtime-crosscheck-20261206.md`; `usb103-mtu3-phy-defer-attribution-20261202.md`; watchdog #103/#104 contrast | Record that one reconstructed kernel exposed ACM, but do not require exact #103 Image/FDT/LK event or reset attribution. Static closure is established from factory artifacts and source parity. |

Latest USB clock callback supplement: `mt6877-usb-mux-image-source-review-20261211.md`
closes the bounded Image/source behavior of the selected USB/XHCI top-mux
callbacks and records the exact factory descriptors. TOP provider runtime
success, PLL path, exact #103 parent state/FDT and complete MTU3 supplier
closure remain open.

**2026-12-13 Type-C switch registration error branch (USB roles row):** The
read-only Ghidra export for exact KALLSYMS `mtk_typec_switch_register` at
`0xffffff8008bd15c4` confirms that a failed generic `typec_switch_register()`
call is freed and normalized to `-EINVAL`; active source previously propagated
the original error pointer. Corrected only this switch-wrapper branch in
`drivers/misc/mediatek/typec/switch/mux_switch.c`. The same body confirms the
duplicate-parent scan reads record `+0`, while the zero-allocated record has no
store to that slot in this wrapper; source already preserved that factory
behavior. FUSB304 probe direct call at `0xffffff80080fcd9c` is present in the
saved caller listing. Evidence, hashes, addresses, and limits:
`mtk-typec-switch-register-error-normalization-image-source-review-20261213.md`.
USB roles row remains Partial; checklist tally remains 40 / 30 bounded-closed
/ 8 Partial / 2 historical or non-gating. Static only; no build/test/device/
boot/flash.


**2026-12-13 FUSB304 optional pinctrl states (USB roles row):** The saved
factory probe listing confirms `sel_up`, `sel_down`, `enable`, and `disable`
lookup failures are logged and their slots are cleared to NULL, with probe
continuing in factory order; successful handles are retained. The initial
`TYPEC_ORIENTATION_NONE` callback follows the four lookups. Active
`fusb304.c` matches at bounded source/control-flow scope. Report:
`fusb304-optional-pinctrl-state-lookups-image-source-review-20261213.md`.
No patch. USB roles row remains Partial; overall tally unchanged. Static only.

**2026-12-13 MTK Type-C provider probe unwind (USB roles row):** Existing
factory raw listing confirms `typec_mux_switch_probe` allocates its context,
registers switch then mux, unregisters the switch if mux registration fails,
and returns the mux errno. Active source matches. Both factory and source leave
the raw context allocation unfreed on these failures; this is observed parity,
not a source fix. Successful singleton/platform-data publication and the
success-only remove stub also match. Evidence:
`mtk-typec-mux-switch-probe-error-unwind-image-source-review-20261213.md`.
No patch; USB roles remains Partial.

**2026-12-13 PI3USB30532 applicability boundary (USB roles row):** The
captured stock config explicitly sets `CONFIG_TYPEC_MUX_PI3USB30532` off; the
factory Image KALLSYMS inventory has no matching driver symbol, and a byte
search finds no `pi3usb` string in the Image. The saved LK main/overlay inputs
also lack that string, with final merged FDT not established. Treat the donor
PI3USB30532 implementation as outside this Image's compiled-driver parity
scope; the live config capture is not cryptographically bound to the Image.
See `pi3usb30532-factory-image-applicability-review-20261213.md`. This removes
one irrelevant comparison from the open work; USB roles row remains Partial.

**2026-12-13 USB role/provider initcall order (USB roles and MTU3 rows):** The
factory descriptor inventory places Type-C bridge level 6 at `0x01cb9280`,
FUSB304 level 6 at `0x01cb9288`, MTU3 level 6 at `0x01cb93e0`, and MTK extcon
level 7 at `0x01cb9e40`. Active source uses the corresponding built-in
`device_initcall`/`module_platform_driver` level-6 registrations and extcon
`late_initcall` level 7. Driver-registration order is confirmed in the
factory Image; provider/device probe success and exact rebuilt intra-level
link order are not. Report:
`usb-role-provider-initcall-order-image-source-review-20261213.md`. No source
patch; USB roles and MTU3 rows remain Partial.

**2026-12-13 FUSB304 pinctrl acquisition unwind (USB roles row):** Existing
factory raw listing confirms `fusb304_probe` registers the switch before
`devm_pinctrl_get()`. If pinctrl acquisition fails, it logs, unregisters the
already registered switch handle and returns the original pinctrl errno. The
active `fusb304.c` path matches; registration-error handling also matches the
factory wrapper's separately reviewed `-EINVAL` normalization. Report:
`fusb304-switch-registration-pinctrl-error-unwind-image-source-review-20261213.md`.
No source patch. USB roles row remains Partial; tally remains 40 / 30 / 8 / 2.
Static only; no build/test/device/boot/flash.

Latest Type-C U3 pinctrl-reference supplement:
`mt6360-u3-pin-helper-reference-census-20261211.md` rechecks the four
GPIO-named wrapper addresses. Their exact 64-bit values occur only as
KALLSYMS-address-table entries; the existing whole-Image direct-call scan and
ADRP+ADD scan found no callers/materialization. This narrows ordinary xrefs
without ruling out arbitrary computed references. The observed
`mt_u3_pinctrl_set()` CC-change path is reconstructed in active source.
`typec_remote_cc[0/1]` offsets are corroborated at candidate-layout scope by
`tcpc-remote-cc-layout-dwarf-crosscheck-20261211.md`; original factory source
provenance and exact runtime event proof remain open.

Latest regmap reviews: `regmap-mmio-image-source-review-20261211.md`,
`regmap-core-init-image-source-review-20261211.md`, and
`regmap-operation-path-image-source-review-20261211.md` record the factory
Image context/init/core and syscon operation path. The syscon-specific
context, direct-callback/fast-I/O path, range-free/no-cache initialization,
read/write wrappers and selected 32-bit little-endian MMIO callback chain match
active source at bounded semantic scope for saved-DT/config inputs. Other bus,
cache and range branches remain outside scope. Exact #103 FDT identity and
runtime provider success remain open. Next continue the wider MTU3 supplier,
defer/FDT and LK watchdog chain. APMIXED PLL callbacks and the bounded TOP
provider probe are
already reviewed; exact #103 DRAM type/PLL parent/runtime state remains open.

Latest MTU3 polling correction (2026-12-11): the exact factory branch in
`ssusb_check_clocks` is confirmed at Image `0x00c225a0..0x00c22634` and
documented in `ssusb-port-switch-and-clock-poll-20261201.md`. STS1 is polled
only for `max_speed >= USB_SPEED_SUPER`, with mask `ex_clks | 0x501`; lower
speeds skip STS1. Both routes poll STS2 bit 0. This closes only this helper's
bounded branch semantics; mailbox caller returns, broader MTU3 helper/source
parity, DT/probe/defer graph, and runtime #103 attribution remain open.

Latest T-PHY mode callback review (2026-12-11): complete factory
`mtk_phy_set_mode()` and `mtk_phy_get_mode_ext()` control/data flow now match
active source at bounded semantic scope, including USB2-only dispatch,
submodes 1–6, HOST/DEVICE property reloads, all 13 main mode values, the full
UART/OTG register sequence, and getter decoding. Evidence and hashes are
appended to `phy-mode-api-analysis-20261201.md`. This does not close other
T-PHY init/power callbacks, full supplier/runtime success, #103 FDT identity,
or the overall loading audit.

This supplement supersedes the earlier table-row wording that left all of
`regmap_init_mmio()` and regmap core initialization open: those initialization
paths, selected callback bodies and the syscon-specific regmap read/write
chain now have bounded reviews; other regmap bus/cache/range variants and
runtime closure remain open.

## Current next actions

1. Continue per-driver source/config/DT/defer closure across the table,
   starting with unresolved T-PHY/clock supplier edges that gate MTU3 probe.
2. Resolve remaining MTU3 helper/caller and trace/config gaps from the exact
   Image; retain the unknown layout spans until use-site evidence identifies
   them.
3. Do not spend audit time reconstructing exact #103 runtime events. Keep its
   known ACM response as historical context; use factory artifacts for source
   and handoff closure.
4. Revisit this table against each authoritative report before declaring the
   static loading audit complete. No build/test/config generation/device/flash
   action is authorized before that closure.

## Cgroup freezer callback and hook review (2026-12-12)

The four factory freezer CSS callbacks (`freezer_css_alloc/online/offline/free`)
at Image VAs `0xffffff8008307c1c`, `0xffffff8008307c50`,
`0xffffff8008307cc4`, and `0xffffff8008307d1c` match active
`kernel/cgroup/freezer.c` at bounded semantic scope. The zeroed `0x118`-byte
allocation flags also equal active `GFP_KERNEL | __GFP_ZERO`. No source patch
was indicated for these callbacks.

The same Image exports factory-only `cgroup_freezer_migrate_task` and
`cgroup_freezer_frozen_exit`. Xrefs place the first after task CSS migration
and the second in `cgroup_exit`; the corresponding active source hooks are
missing. Their `+0x898` counter and helper/argument mapping are unresolved, so
do not guess a field or patch yet. See
`cgroup-freezer-callbacks-and-vendor-hooks-image-review-20261212.md`.
Next: inspect the shared counter-update helper and callsite context, then map
the field to the factory cgroup layout. No build/test/device action.

**Correction, later the same continuation:** the shared helper is identified
as `cgroup_update_frozen` (`0xffffff80083076b0`); the factory `cgroup.freeze`
show/write and `cgroup_freeze` paths were also exported read-only. Their
bounded behavior and inferred cgroup tail-field roles are in
`cgroup-v2-freezer-image-source-gap-review-20261212.md`. This supersedes the
preceding sentence that the helper identity was still unknown. The source
hooks/fields remain absent and no patch is made until the containing layout
and iterator/call contexts are mapped.

The audit remains open.

## USB CCF prepare/enable VDD branch disposition (2026-12-11 continuation)

Composed the factory USB supplier table with exact Image/source reports for
the selected MT6877 PLL/gate/factor/mux/composite constructors and fixed
`clk26m` root. Their `clk_init_data` has NULL `vdd_class`, NULL `rate_max`,
and zero `num_rate_max`; the fixed root also has no prepare/enable callback.
Thus USB MTU3/T-PHY prepare recursion skips the CCF voltage-vote branch for
these reconstructed supplier cores, while CCF counts/runtime-PM and the
`usbpll` prepare plus IFRAO gate enable callbacks remain relevant. This narrows
the generic VDD gap for the USB route only; it proves neither runtime provider
success nor exact #103 handoff. Evidence:
`usb-clock-ccf-vdd-path-crosscheck-20261211.md`. No build/device action.

## MTU3 link-speed table raw-byte verification (2026-12-11 continuation)

Directly confirmed the speed dispatch bytes `00 12 15 29 27` in the
authenticated factory Image at file offset `0x1a946ad`. Their relative
displacement from the referring `ADR` exactly matches the table VA in the
saved disassembly and supports the existing FULL/UNKNOWN/HIGH/SUPER/SUPER_PLUS
mapping. A uniform code VA-to-file-offset subtraction would point 0x80000
earlier and is invalid for this data reference; the reason for that coordinate
delta remains unassigned. Details are in
`mtu3-link-speed-irq-source-review-20261202.md`. No source code or device was
changed.

## MTU3 IRQ full-symbol branch map (2026-12-11 continuation)

Re-walked the complete saved `mtu3_irq` Image listing against active source.
The focused review now maps factory VA intervals for lock/status setup, the
MAC2/BMU `!softconnect` acknowledge-only exits, and the normal EP_CTRL → MAC2
→ MAC3 → BMU → QMU callback order through common unlock/`IRQ_HANDLED`. The
early exits acknowledge only the selected interrupt class and skip all other
callbacks; normal callbacks execute under the outer IRQ-safe lock. Cause-bit
values were checked against `mtu3_hw_regs.h`. Detailed EP0, link, LTSSM,
endpoint/QMU callback and transfer-programming parity remains open. See
`mtu3-irq-dispatch-source-review-20261202.md`; no build/test/device action was
performed.

EP0 warning-trap reconciliation (2026-12-11): the invalid-state
`WARN_ON(1)` in `mtu3_ep0_isr()` also emits the normal ARM64 warning BRK and
resumes through the bug handler unless `panic_on_warn` is enabled. The #103
pstore command line contains no such parameter; factory final-LK bootargs
remain unknown. This resolves the apparent trap-vs-C control-flow difference
for this branch only. See `mtu3-ep0-isr-source-review-20261202.md` and the
CCF enable-chain review for trap evidence.

MTU3/T-PHY resource-init loop follow-up (2026-12-11):
`mtu3-tphy-init-power-unwind-review-20261211.md` maps the inlined
`ssusb_phy_init()` and `ssusb_phy_power_on()` loops in factory `mtu3_probe()`.
Init proceeds in ascending PHY order and exits only earlier successes in
reverse on failure; power-on similarly powers off prior successes in reverse,
then the caller exits all initialized PHYs and unwinds clocks/VDD33. Active
source error labels and the exact generic PHY call offsets match at bounded
semantic scope. This does not close #103's exact PHY count/FDT/provider state.
The same focused report also maps `mtu3_remove()` resource exit: clock and
`vusb33` disable precede ascending PHY power-off then PHY exit, with callback
returns ignored. This is separate from the initialization-failure rollback.

## LK context-cell refinement (2026-12-11 continuation)

The initialized raw Image value at global cell `0x46159830` is
`0x4847c7ec`, a runtime pointer slot. `FUN_46003188` writes PLPL output
buffer `0x48476da8` through that slot at `0x460031ae`, or copies a complete
`0x5a40` PLPL block there on its alternate branch. In the parsed-tag branch,
ATAG `0x8861001c` populates PLPL `+0x5a0c/+0x5a10/+0x5a14/+0x5a18`, later
read by `FUN_46033430` to extract `addr`/`size`. The 55 direct xrefs to the
outer image cell are READs; this does not exclude writes through its pointee.
The PLPL-to-descriptor path is now statically mapped, while #103 tag values
and exact final-FDT identity remain unknown. See
`lk-kedump-pstore-ramconsole-restore-path-20261211.md` and
`lk-state-pointer-writers-20261203.md` for Evidence and limits.

## Factory AEE/LK retained-record continuation (2026-12-11)

`aee-retained-exception-symbols-review-20261211.md` maps factory AEE writers
for Linux FIQ-step/encoded exception type and the LK validator/formatter for
the restored mboot-params-shaped record. LK requires `off_pl=0x40`, computes
`off_linux=off_llk+ALIGN(sz_lk,64)`, reads PL WDT status at `+0x40`, and reads
Linux FIQ/exp_type at `off_linux/+4`. The LK restore path validates this
candidate before formatting the diagnostic. This closes the record-layout
link, not the expdb copy producer, exact record age, or #103 reset cause.

Exact factory `kwdt_dump_func` writes type 1 (`AEE_EXP_TYPE_HWT`) before saving
the register frame and calls `mrdump_common_die(0, WDT=4, ...)`. The active
reconstruction's `aee_hangdet.c` now includes those two behavior corrections;
SHA-256 `6a016a97fee82f935402a614f986f0d8cee05fe61a74ab14aab413fe0daa251c`.
This is bounded source parity only; no build or object parity was run. The old
`exp_type=6`, exact retained record producer/age, #103 reset attribution and
the broader factory loading audit remain open.

## Authenticated factory USB DT resource pass (2026-12-11 continuation)

`factory-usb-fdt-resource-closure-20261211.md` directly inspects the
authenticated official boot-base + factory-DTBO merged FDT. Its MTU3 node
contains two PHYs (USB2+USB3), four clocks, `dr_mode=otg`,
`maximum-speed=super-speed`, `usb3-drd`, and neither `vusb33-supply` nor
`vbus-supply`; the T-PHY
provider is enabled with both referenced direct children enabled. The archived
#103 candidate differs: USB2-only, high-speed, no `usb3-drd`. Thus #103 ACM
success does not establish stock superspeed/two-PHY parity. Exact final LK
FDT identity/fixups and runtime provider success remain open; the candidate
still does not explain the #103 first lookup defer. The stock clock cells are
also mapped by phandle/name to IFRAO gates 36/45/51 and APMIXED `usbpll` 12;
T-PHY `u3phya_ref` maps to the fixed 26 MHz provider. This closes the static
DT-to-provider/index mapping, not provider probe or runtime clock success.
The focused `mtu3-vusb33-dummy-regulator-review-20261202.md` now also records
the stock `vbus` dummy lookup and #103 serial evidence: it did not defer or
abort that boot's MTU3 probe, but does not establish physical VBUS switching.

## Comparison-tree provenance guard (2026-12-11 continuation)

`source-tree-provenance-20261211.md` verifies that
`sources/bl8000-linux-4.19` is a linked worktree of the Xiaomi Ruby repository
at the Redmi Note 12 Pro commit. Its checked MTU3, T-PHY, MT6877 clock,
watchdog, and MT6877 DTS files are clean relative to that HEAD. Use them only
for architectural comparison unless a BL8000-specific change is independently
authenticated. In particular, its two-PHY/OTG/high-speed DTS does not describe
the retained #103 USB2-only candidate and does not establish the factory LK
handoff FDT. Factory Image/config/DT artifacts remain the authority; exact
#103 FDT attribution and loading closure remain open.

## LK retained watchdog tuple provenance (2026-12-11 continuation)

`lk-expdb-retained-wdt-tuple-provenance-20261211.md` follows the LK
`detect abnormal boot exp_type` diagnostic to the KEDUMP/expdb restore path.
The `wdt_status=0x6 / fiq_step=0x44 / exp_type=0x6` row in the #103 fastboot
dump is a printed retained record, not a same-run terminal reset trace. The
numeric enum meaning and record writer remain unresolved; the static LK pass
does not establish that #103 reset because of that tuple. This narrows the
evidence claim only; exact #103 LK/FDT attribution and watchdog reset diagnosis
remain open. See the focused report and its retained REA evidence bundle.

New factory AEE Image review:
`aee-retained-exception-symbols-review-20261211.md` now identifies the Linux
writers for the retained `fiq_step` and encoded `exp_type` fields. The exact
factory AEE helpers use `mboot_params_buffer->off_linux`; `mrdump_common_die`
records step `0x44` immediately before `mrdump_mini_add_extra_misc`, and
advances to `0x45` only after that function returns. This gives `0x44` a
bounded exception-handler-stage interpretation, not a watchdog reset-cause
interpretation. Captured factory AEE/IPANIC/HANGDET selectors are enabled and
the existing active mboot/AEE source files match this control flow at bounded
semantic scope. Remaining: explain `exp_type=6`, prove the exact LK restored
record's relation to mboot buffer/expdb, determine record age, and attribute
the #103 terminal reset independently. Exact #103 final FDT/watchdog state and
global factory loading closure remain open.

## Active-tree USB config/Kbuild cross-check (2026-12-11 continuation)

Read-only inspection of the current `arch/arm64/configs/bl8000_initramfs_defconfig`
confirms explicit selections for `COMMON_CLK_MT6877=y`,
`USB_MTU3=y`/`USB_MTU3_DUAL_ROLE=y`, and `PHY_MTK_TPHY=y`, together with the
MTU3 gadget/ConfigFS ACM options and `EXTCON=y`. The current Kconfig includes
the MediaTek clock and PHY submenus; their Makefiles route those symbols to
`clk-mt6877.o`/`clk-mux.o` and `phy-mtk-tphy.o`. `drivers/clk/Makefile` routes
`COMMON_CLK=y` to `clk-fixed-rate.o`. The selected stock config also records
`COMMON_CLK=y`, `GENERIC_PHY=y`, `OF=y`, and `REGULATOR=y`.

This verifies the checked-in defconfig selections and source-level Kconfig /
Kbuild edges, not a resolved configuration after edits, object link order, or
successful provider probes. Config generation/build remains prohibited until
the loading audit closes. Static `mtk_tphy_probe()` source semantics were
already closed in the probe review; unresolved work is chiefly exact #103
FDT/provider attribution and broader clock-provider/helper parity.

## OF property/address helper closure (2026-12-11 continuation)

Exact factory Image comparison now closes the bounded generic helper layer
used by `of_address_to_resource()`: `of_get_address()`, ISA/default OF bus
match/count/flags/map/translate callbacks, `find_io_range_by_fwnode()`,
`logic_pio_trans_hwaddr()`, OF property lookup/string/u32-array readers,
parent traversal, and address/size-cell inheritance. See
`of-get-address-image-source-review-20261211.md`,
`of-translate-address-image-source-review-20261211.md`,
`of-address-to-resource-image-source-review-20261211.md`,
`of-bus-logic-pio-image-source-review-20261211.md`, and
`of-tree-property-helpers-image-source-review-20261211.md`.

Open: exact #103 final-FDT contents and attribution; runtime range/resource
validity; downstream `of_iomap()`/`__ioremap` success; remaining peripheral
probe/helper parity and USB supplier chain; LK watchdog servicing and final
boot path attribution. This is static source closure only; no build/config
generation/test/device/flash action was taken. The audit is not complete.

## ARM64 MMIO mapping continuation (2026-12-11)

The exact factory `__ioremap_caller()` path and bounded supporting bodies now
match active ARM64/Linux source: physical range check at PA_BITS=48, RAM
exclusion through `pfn_valid()`/`memblock_is_map_memory()`, VM_IOREMAP area
contract and `vm_struct` offsets, page-table mapping walk/failure handling,
rollback through `vunmap()`, and original in-page offset return. Exact exports
and comparison are recorded in
`ioremap-page-table-image-source-review-20261211.md`. The closure is bounded.
Direct Image/source reviews now also cover the `alloc_vmap_area()` interval,
cache/RB-tree/retry algorithm, `__pmd_alloc()`/`__pte_alloc_kernel()`, ARM64
huge-entry set/free helpers, `find_vm_area()`/`remove_vm_area()` tree
operations, and the `__vunmap()` outer teardown behavior. Tree/purge/locking
internals, underlying RB balancing/RCU/list/cmpxchg primitives, and remaining
page-table-walk TLB/cache helpers remain open. The Image/source wrappers for
RB insertion/removal and `llist_add_batch()` are now compared. Exact #103 FDT resource/runtime
mapping success and bootargs remain open. This supersedes the earlier
next-step note that had not yet begun the `__ioremap_caller()` review. No
build/config generation/test/device/flash.

Latest MMIO helper update (2026-12-11): the prior sentence that left all
page-table-walk TLB/cache helpers open is superseded. Exact Image exports for
`pud_clear_huge()`, `pmd_clear_huge()`, `pmd_free_pte_page()`,
`pud_free_pmd_page()` and `__sync_icache_dcache()` now match the corresponding
ARM64 4.19.191 source at bounded scope; `flush_cache_vmap()` and
`flush_cache_vunmap()` are empty inline helpers in this captured architecture.
See `ioremap-page-table-image-source-review-20261211.md` and the adjacent
`*-image-export-20261211.txt` files. Still open at this sublayer: generic
RB balancing/RCU/list/cmpxchg primitives, free-page allocator internals and
conditional TLB/cache alternatives not resolved against config. Overall
boot-loading audit remains open.

Latest lower-free update (2026-12-11): traced `free_pages()`'s exact order-0
branch through LL/SC reference decrement and `free_unref_page()` prepare/commit
into the PCP list. The bounded Image/source flow matches `mm/page_alloc.c`;
config-sensitive page-check hooks and deeper PCP/buddy handling remain open.
Exports and hashes are documented in the focused `ioremap` source-review.

Latest vmap tree/RCU continuation (2026-12-11): exact Image `rb_insert_color()`
and `rb_erase()` balancing bodies match `lib/rbtree.c`; `kfree_call_rcu()` and
the bounded `__call_rcu()` enqueue path match `kernel/rcu/tree.c`; the LL/SC
64-bit cmpxchg matches the `llist_add_batch()` retry loop. See the latest
section of `ioremap-page-table-image-source-review-20261211.md` and adjacent
raw exports. Direct RB balancing, RCU queue handoff and atomic cmpxchg are
closed at bounded scope; full RCU callback execution/tree processing and
remaining inline list details stay open. Overall boot audit remains open.

## MTU3 clock-enable helper continuation (2026-12-11)

Exact factory Image `ssusb_clks_enable()` at `0xffffff8008ca2880` is now
persisted and compared at bounded scope. See
`ssusb-clks-enable-image-source-review-20261211.md` and its raw export. The
Image confirms sys/ref/MCU/DMA/host prepare-enable order, reverse unwind,
and `clk_on` handling against candidate `mtu3_plat.c`. Runtime clock-provider
success, MTU3 defer/resource route, #103 final-FDT identity and LK watchdog
cause remain open. No build/config generation/test/device/flash.

## CCF consumer clock transition continuation (2026-12-11)

Factory exports for `clk_prepare`, `clk_enable`, `clk_disable`,
`clk_unprepare`, and their inferred core callees are retained beside
`clk-consumer-prepare-enable-image-source-review-20261211.md`. Active
`drivers/clk/clk.c` outer flow agrees at bounded scope for lock wrappers,
recursive parent transitions, provider callback ordering, counts and unwind.
MT6877 USB clock callback/runtime state, #103 FDT identity, probe/defer and LK
watchdog evidence remain open. No build/config generation/test/device/flash.

## USB supplier CCF runtime-PM registration cross-check (2026-12-11)

Factory raw Image call sites explicitly pass NULL `dev` to the MT6877
fixed-factor constructor (`0x63e834` then call `0x63b300`) and composite
constructor (`0x63eb44` then call `0x63d344`). Combined with the factory
PLL/gate/mux/fixed-root reviews and active `clk_register()` assignment,
selected USB supplier cores have `rpm_enabled == false`; their CCF runtime-PM
get/put guards are skipped. See
`usb-clock-ccf-runtime-pm-registration-crosscheck-20261211.md`. This closes
only CCF runtime-PM bracketing for those selected registrations, not provider
probe/onecell/runtime success, PLL/gate callbacks, #103 FDT identity, or LK
watchdog attribution. No build/config/test/device/boot/flash.

Factory `clk_register` raw disassembly independently confirms the false flag:
the `0x110`-byte core is zeroed, NULL `dev` branches to storing NULL in
`core+0x20`, and only the non-NULL/runtime-enabled branch stores 1 in
`core+0x79` (`rpm_enabled`). This is direct factory-Image evidence, not merely
an inference from reconstructed C. The dedicated report records instruction
addresses and the retained listing.

## Consumer clock lookup continuation (2026-12-11)

Exact Image `clk_get` → named OF lookup → provider list/callback → consumer
handle/kref path and clkdev fallback are now source-reviewed at bounded scope.
See `clock-consumer-provider-lookup-image-source-review-20261211.md` and the
seven raw exports. Important residual: an in-range onecell slot can be NULL;
Image/source helpers accept that NULL as non-error. No provider returns
`-EPROBE_DEFER`, out-of-range index returns `-EINVAL`, while optional lookup
translates only `-ENOENT` to NULL. Provider partial registration, actual #103
provider-list/slot/FDT state, gate state, MTU3 gaps and LK watchdog attribution
remain open. No build/config generation/test/device/flash.

Clarification to the consumer-lookup continuation: static
`mtk_clk_register_gates()` partial-failure semantics are already source-reviewed
in `mt6877-clock-init-and-usb-supplier-audit-20261201.md` (per-entry error logs
and continue; helper returns zero; block probe ignores helper return). The
remaining unknown is whether a required USB onecell slot was NULL on #103, not
how the helper handles an individual failed gate registration. Exact #103
provider-list/slot/FDT/runtime gate state remains open.

## OTG work-item adjacency follow-up (2026-12-11 continuation)

Read-only Image/source work-item layout evidence is summarized in
`ssusb-otg-gap-work-layout-review-20261211.md`, with exact init/handler/exit
exports. The former 16-byte gaps are the two unconditional Android KABI reserve
slots at the end of each `work_struct` (`+0x28/+0x30` relative to the work
object); `CONFIG_LOCKDEP` is unset in the captured factory config. Removing
the duplicate placeholders from `mtu3.h` restores factory event offsets
`ssusb+0xb8/+0x108`. Mailbox `+0xf8/+0xa0` references are proven relative to
`struct mtu3 *`, not `ssusb`. This closes the two layout questions; the
all-Image immediate census remains candidate-only. `mtu3_remove()` also
matches factory mode-dispatch and teardown order at bounded scope. The
addressed function export is
`ssusb-otg-layout-provenance-image-export-20261211.txt`. Overall audit and exact
#103 FDT/LK watchdog attribution remain open. No build/config/test/device/flash.

The same notifier audit found and corrected a concrete queue mismatch:
factory callbacks call `queue_work_on(8, system_power_efficient_wq, work)`,
while source used `schedule_work()`. Both reconstructed notifier callbacks now
match the observed workqueue/CPU arguments. This source edit has not been
compiled; broader OTG/MTU3 closure remains open.

## Save point: sysfs group and endpoint-slot field (2026-12-11)

- [x] Restore factory `ssusb_dr_group` creation/removal and callbacks in
  `mtu3_dr.c`: exact Image has mode-0644 `mode`, `max_speed`, `saving`; init
  creates it and exit removes it. Callback exports and CFI/data evidence are
  retained in the adjacent `ssusb-dr-*image*20261211.txt` files and summarized
  in `ssusb-otg-gap-work-layout-review-20261211.md`.
- [x] Restore source behavior for `mtu+0x5b8` endpoint-slot mode in
  `mtu3_gadget_ep_enable`; Image maps values 1/2 to slot 0/4 in its applicable
  branch. Keep separate from established gadget-ready flag at `mtu+0x5b4`;
  source field and selection now match the Image access/branch at bounded
  static scope. No compile/test was run; those remain deferred until audit
  closure.
- [ ] Then continue MTU3 supplier/source closure and reconcile exact #103
  final LK FDT/bootargs and LK watchdog reset attribution.

Current state: source-level restorations are documented in `SESSION_CONTEXT.md`
and the focused reports; no build/config/test/device/flash was run. Overall
loading audit remains incomplete.

## `mtu3_remove()` teardown closure and artifact recheck (2026-12-11)

The exact `mtu3_remove()` listing now has a focused comparison in
`mtu3-probe-resource-init-review-20261202.md`. Its PERIPHERAL/HOST/OTG branch
and shared cleanup match active source; notably stock disables clocks and
`vusb33` before forward `phy_power_off` and `phy_exit` loops. Preserve this
observed order. This closes that bounded removal path but does not close the
other MTU3 helper/caller or probe/defer paths.

The exact flashed #103 image hash is recorded, but a current filename search
found only the later rebuilt image (`03407382…f2a6c`) and `Image.gz`, not an
independent flashed copy. Thus final #103 FDT/bootargs/runtime handoff and
watchdog attribution remain unresolved; the separate captured DT is not a
substitute. See `diagnostics/usb103-success-20261126.md`. No build, test,
device operation, or flash was performed.

## IFRAO USB gate callbacks (2026-12-11 continuation)

`mt6877-ifrao-usb-gate-callbacks-image-source-review-20261211.md` now records
the exact Image descriptor-to-source mapping and callback behavior for IFRAO
IDs 36 (`sys_ck`), 45 (`dma_ck`) and 51 (`host_ck`): bank 2, shared set/clear
ops, offsets, bits and parent names. Factory `mtk_cg_enable` clears the bit via
the clear register, `mtk_cg_disable` sets it via the set register, and
`is_enabled` uses active-low status polarity. This closes the static gate
callback slice only; exact factory callback runtime state remains open. The
short #103 live capture begins at 0.688 s, but the full retained pstore starts
at boot and records the #103 USB-subset driver initcall and successful probes
at TOP/IFRAO/APMIXED addresses. See
`usb103-clock-provider-runtime-crosscheck-20261211.md`. That candidate used
custom direct-MMIO gate callbacks, not factory CCF gate callbacks; the exact
flashed bytes and final LK FDT remain unavailable. The broader MT6877 supplier
row above remains partial; no build/config
generation/test/device/boot/flash was done.
## LK retained watchdog tuple: parser-field mapping update (2026-12-11)

Static field flow in `FUN_46032ce4` now explains LK's formatted retained tuple:
header `+0x40` is passed as `wdt_status`, the first word at the computed
trailing-record pointer as `fiq_step`, and the next word is decoded with
`^ 0xaeedead0` as `exp_type` for values below `0x10`. This is a parser/formatter
mapping only. The original persistent-record writer, enum semantics and
same-run #103 reset attribution remain open. `FUN_46033750(arg=0)` writes an
unknown context field at `+0x24`; it is not shown to write this tuple. See
`lk-expdb-retained-wdt-tuple-provenance-20261211.md` and the refreshed REA
snapshot `../lk-a-core-analysis-resume-20261211.rea-snapshot.json` (95 retained
Evidence records). Overall loading audit remains incomplete.
## LK WDT init/reset MMIO slice (2026-12-11 continuation)

Static call flow now records `FUN_460042b4` → `FUN_4605a1f8`; the latter
configures `0x10007000/10/24`, sets timeout register `0x10007004` to `0x5008`
through helper `FUN_4605a018(10)`, and uses the `0x1971` key at `0x10007008`.
An `apwdt_en` property path and an explicit LK reset routine are also mapped.
This is bounded LK MMIO/control-flow evidence, not proof of Linux-side
watchdog feed behavior, #103 reset cause, or expdb tuple writer. See the
focused LK report; the saved REA snapshot contains the function dossiers.
Overall loading audit remains incomplete.
## LK WDT exception and expdb write trace (2026-12-11 continuation)

`FUN_4605a43c` reads/clears `0x10007020` and under a status/global condition
calls the full reset path `FUN_4605a424`. Before reset, `FUN_4604d848` writes
an expdb storage/index record via `FUN_4604d3b0`/`FUN_460559b8`; the 0x34-byte
record is governed by signature `0x785690ef`. No tuple-field correspondence
is shown, so this is not yet the retained watchdog tuple writer. See the LK
focused report and snapshot. The exact tuple writer and same-run #103 reset
attribution remain open; overall audit remains incomplete.
## Expdb write-helper caller inventory (2026-12-11 continuation)

Direct `FUN_460559b8` users were enumerated. Existing expdb header/index
writers and separate `BCAB`/`ENV_v1` storage objects were distinguished.
`FUN_4604d520` writes a 0x34-byte indexed expdb structure but has no direct
callers/references in this Ghidra view; the indexed values are not mapped to
the retained watchdog tuple. This is not a complete inventory of all LK
storage APIs. The actual tuple producer remains unresolved; overall loading
audit remains open.

## LK retained mboot payload source path (2026-12-11 continuation)

`FUN_4602f6c8` scans the `SYS_PSTORE_RAW` and `SYS_RAMCONSOLE_RAW` table
entries. The latter is read to a buffer described by `FUN_46033080` outputs,
content-checked, validated by `FUN_46032fd4`, copied to the accepted region,
and formatted by `FUN_46032ce4`. This maps the LK-side tuple restoration to a
named partition record. Producer `FUN_46030820` creates this table and writes
the selected context-1 mboot-params ABI region under this name. LK accepts
either a type-1 pointer/length or type-2 mapped region (runtime branch unknown).
The LK write/read path resolves to
`expdb`, with a `partition_size - 0x300000` bound. Still open: exact C-global
pointer identity across handoff, successful persistence and age of this
historical record, initialization ordering against prior-state import/clear,
and #103's PLPL tag values plus the exact relation of the pstore descriptor
to the final FDT. See
`lk-kedump-pstore-ramconsole-restore-path-20261211.md`; audit remains open.

LK retained-record ordering update (2026-12-11): `FUN_46030820`'s
restore-versus-write branch order is now statically closed. Its one-shot
re-entry path and failed precheck path read/restore prior expdb data;
the accepted first-entry path proceeds to the table/raw-record writer.
Which branch #103 took, successful persistence, tuple age/reset attribution,
and the exact PLPL-derived pstore descriptor/final-FDT relation remain open.
See `lk-kedump-pstore-ramconsole-restore-path-20261211.md` and
`lk-expdb-retained-wdt-tuple-provenance-20261211.md`.

LK precheck predicate refinement (2026-12-11): the short status-only summary
of `FUN_46032ce4` is superseded by exact ARM/Thumb evidence. A valid buffer
with decoded `exp_type` 1..15 returns true regardless of WDT status; zero type
with nonzero step returns `status != 0`; only the zero-type/zero-step and
undecodable-type fallback routes reject statuses 2/`0x800`. Missing/invalid
buffer returns false. If exp_type 6 was in the tested buffer, the writer path
would be selected, but no evidence binds the #103 diagnostic tuple to that
runtime buffer. Evidence and limits are in
`lk-kedump-pstore-ramconsole-restore-path-20261211.md`.

USB clock-route API boundary (2026-12-11): the active MTU3 and MTK T-PHY
supplier paths use clock prepare/enable and unwind APIs; scoped source search
found no rate/parent setter calls in those consumers. USB/XHCI muxes feed
1:1 fixed-factor clocks and their selected ops have no determine/round-rate
callback, so rate-selection callbacks are outside this observed boot path.
This does not close factory mux parent register state, provider/resource
runtime success or any other caller. See
`mt6877-usb-mux-image-source-review-20261211.md` and the referenced MTU3/T-PHY
reviews; preserve exact #103 handoff attribution as open.

MTU3 CCF enable-chain continuation (2026-12-11):
`mtu3-usb-ccf-enable-chain-review-20261211.md` now composes the factory
`ssusb_clks_enable()` order/unwind with generic `clk_core_enable()` recursion
and the selected MT6877 gates/USBPLL callbacks. This closes the normal
prepare/enable call edges at bounded scope and confirms parent-first enable,
child callback failure rollback, and consumer reverse unwind. One invariant
edge is now reconciled statically: factory's `BRK #0x800` is ARM64's normal
`WARN()` trap (`BUGFLAG_WARNING`), and the 4.19 bug handler skips it and
resumes at the `-ESHUTDOWN` return unless `panic_on_warn` panics first. Exact
#103 pstore command line contains no `panic_on_warn` parameter; its default
is zero and MTU3's initcall precedes userspace sysctl access, so #103 did not
enable panic-on-warning at this stage. Factory final-LK bootargs remain
unknown. Provider mapping/runtime state and #103 FDT attribution also remain
open.

Assigned-clock defaults follow-up (2026-12-11): zero
`assigned-clocks`/`assigned-clock-parents`/`assigned-clock-rates` properties
were found after `dtc` v1.8.1 decompilation of the official factory boot-base
FDT and the verified official base+DTBO merge, and in the retained #103 merge
candidate. Thus the `of_clk_set_defaults()` provider-registration call has no
parent/rate entries on those inputs; exact #103 final-FDT identity and later LK
fixups remain open. Hashes and provenance are in
`of-clk-set-defaults-image-source-review-20261211.md` and
`boot-dtb-dtbo-provenance-review-20261203.md`.

MTU3 `ref_ck` USBPLL callback selection (2026-12-11 continuation): factory
Image descriptor rows in `clock-evidence/tables.json` show identical `lp5`
and `other` USBPLL records: ID 12, enable bit 0 at `0x318`, power at `0x324`,
zero descriptor flags/masks, reset mask bit 0 with zero reset register, NULL
`parent_name`, and PCW/postdivider at `0x31c`. Registration therefore selects
the `clk26m` CCF parent regardless of DRAM table. `MT_CCF_PLL_DISABLE=0`
makes `PLL_CFLAGS=0`, so
the effective flags do not include `HAVE_RST_BAR`; the reset mask is inert.
Registration substitutes default power/isolation masks (bits 0/1). Prepare
sets power, clears isolation, sets enable and delays; unprepare clears enable,
sets isolation, clears power. Exact callback-path details and citations are
in `mt6877-pll-ops-image-source-review-20261211.md`. Exact #103 provider
registration, `ref_ck` resolution and LK handoff/runtime state remain open.
Overall loading audit remains incomplete.

USBPLL parent callback follow-up (2026-12-11): the exact factory
`clk_fixed_rate_ops` object has no prepare/unprepare/enable/disable slots;
its only populated slots are recalc-rate and recalc-accuracy, matching active
`clk-fixed-rate.c`. Thus the PLL's `clk26m` parent recursion performs CCF
counter work without parent hardware gate callbacks. Exact Image offsets,
pointer targets, hashes and source comparison are appended to
`mt6877-pll-ops-image-source-review-20261211.md`. This remains static evidence;
fixed-root/PLL registration and parent resolution on #103 are not proven.

Factory fixed-root setup follow-up (2026-12-11):
`of-fixed-clk-setup-image-source-review-20261211.md` maps
`_of_fixed_clk_setup` and its public void wrapper to active
`clk-fixed-rate.c`. The helper requires `clock-frequency`, defaults optional
accuracy to zero and output name to the node name, registers a parentless
fixed-rate clock, and adds the simple OF provider. The authenticated stock
FDT's `/clocks/clk26m` has 26 MHz and no output-name override, so its static
registered name matches the USBPLL fallback parent `clk26m`. Exact #103 FDT,
execution and successful provider registration remain open.

MTU3 host-init follow-up (2026-12-11): exact Image/source control flow for
`ssusb_host_init()` is closed at bounded semantic scope; see
`ssusb-host-init-image-source-review-20261211.md` and its saved raw listing.
The host capability counts are read and stored; `ssusb_host_enable()` and
VBUS regulator errors are ignored. Follow-up return-reachability analysis
shows that for the authenticated non-NULL USB OF root, `of_platform_populate()`
ignores each child-create result and returns zero, so child creation/probe
errors do not produce an `ssusb_host_init()` failure. See
`mtu3-host-init-populate-return-reachability-image-review-20261214.md`. This
does not establish successful child binding or close the broader audit.

MTU3 probe error-path follow-up (2026-12-11), narrowed by the 2026-12-14
return-reachability review: both `mtu3_probe` host-init error labels are
visible in factory raw instructions and their cleanup order is documented in
`mtu3-probe-host-init-error-unwind-review-20261211.md`. However, for the
authenticated non-NULL OF root, child-populate errors are swallowed by
`of_platform_populate()` and do not reach those labels; the previously noted
conditional VBUS-unbalance scenario is therefore not a supported child-probe
failure path for this input. See
`mtu3-host-init-populate-return-reachability-image-review-20261214.md`. Runtime
provider/host success, exact handoff and watchdog work remain open.

T-PHY callback status correction (2026-12-11): earlier table wording that
left all non-mode callbacks open is superseded by the existing bounded
`mtk_phy_init`, `mtk_phy_power_on/off`, and `mtk_phy_exit` Image/source
reviews. The exit callback was additionally re-decoded from raw Image bytes;
see `mtk-phy-exit-image-source-review-20261211.md`. Callback bodies are now
reviewed at semantic scope, while lower helper/callee parity, probe/xlate and
provider registration/runtime state, the #103 defer cause and exact handoff
remain open.

MTU3 role-switch raw-byte follow-up (2026-12-11): the complete
`ssusb_role_sw_set` span at `0x00c2d678..0x00c2da3c` was re-decoded from raw
factory Image bytes and compared with `mtu3_dr.c`; details and listing hash
are in `ssusb-role-sw-set-image-source-review-20261211.md`. Role/state gates,
DEVICE-before-HOST reconciliation, helper order, field writes, ignored return
policy, and the 200-iteration later HOST-exit delay match at semantic scope.
The guard's semantic role is now cross-checked by a bounded whole-Image direct
reference census in `ssusb-host-exit-delay-guard-reference-census-20261211.md`;
its original C identifier and compiler-byte parity remain open, as
do other MTU3 caller/helper, trace, DT/provider/defer and runtime slices.

MTU3 PHY defer attribution refinement (2026-12-11): the pstore shows T-PHY
success/provider-registration at `0.126689` and first MTU3 PHY-get defer at
`0.566059`; under the reviewed factory lookup path, the defer is inconsistent
with an xlate `-EINVAL`. Follow-up source inspection closed the owner branch
for the archived #103 built-in config: `mtk_tphy_ops.owner = THIS_MODULE`,
`THIS_MODULE` expands to NULL for built-in code, and `try_module_get()` is an
unconditional true stub when `CONFIG_MODULES` is unset. Since the archived
config is not cryptographically tied to the flashed #103 image, that exclusion
remains conditional on config provenance. Given the reviewed source semantics,
the remaining ordinary defer mechanism is no provider match for the actual
parsed `phys` node; an LK-final-FDT phandle/topology delta is plausible but
unconfirmed. Exact #103 final FDT/provider-list state and first errno remain
open. See `usb103-mtu3-phy-defer-attribution-20261202.md`.

Manual-DRD force-mode helper follow-up (2026-12-11): exact raw
`ssusb_set_force_mode()` bytes match current source for NONE/HOST/DEVICE and
the invalid-mode no-write path. See
`ssusb-set-force-mode-image-source-review-20261211.md`. This closes the
helper's bounded semantics, not its manual-DRD runtime use or broader MTU3
closure.

MTU3 initial OTG role reconciliation follow-up (2026-12-11): the exact stock
initializer's immediate `USB_ROLE_NONE` call composed with probe's host-seeded
`sw_state` enters the HOST-exit branch. It conditionally depopulates host
children, requests ID_FLOAT/VBUS-off, and shuts down IP/PHY/clock resources;
optional flags and exact #103 runtime remain unknown. See
`mtu3-stock-otg-initial-role-none-path-review-20261211.md`. This closes that
static startup transition only; DT/provider/defer, #103 final FDT/LK handoff,
ACM, and LK-watchdog attribution/service remain open.

MTU3 IP-sleep helper follow-up (2026-12-11): exact Image `ssusb_ip_sleep()`
at `0x00c2da3c` matches active source at bounded semantic scope for U3/U2
port order and register updates, device/host power-down order, status polling,
100-ms deadline, and nonfatal timeout log. See
`ssusb-ip-sleep-image-source-review-20261211.md` and the retained listing
`ssusb-ip-sleep.s`. Inline MMIO/barrier byte parity and #103 runtime status
remain open; broader MTU3 and loading closure remain open.

## MTU3 factory resource/provider/defer graph — 2026-12-11 continuation

`mtu3-stock-resource-provider-defer-graph-20261211.md` reconciles the
authenticated stock FDT's USB clock/PHY/regulator/role inputs with the active
consumer source and the saved exact-Image probe listing. It confirms the
two-PHY factory path, optional absent `mcu_ck` NULL-clock behavior, dummy
regulator implications of absent `vusb33`/`vbus`, and that the
`usb-role-switch` route does not request extcon. The two PHY lookups follow
the mandatory `sys_ck` and optional clock acquisitions. The 2026-12-12
`mtu3-sys-ck-clock-lookup-image-source-review-20261212.md` closes the first
missing-clock-provider defer edge: `sys_ck` can defer before later optional
clocks and PHY lookups; those named optional clocks can also propagate defer,
while absent `mcu_ck` maps `-ENOENT` to NULL. PHY index 0 is the first
PHY-provider edge only after earlier requests succeed. Generic platform
handling preserves defer and queues retry. The same-run final FDT additionally
has no assigned-clock defaults on MTU3/T-PHY nodes, so no consumer-node
reparent/rate operation precedes probe; see
`mtu3-assigned-clock-defaults-final-fdt-crosscheck-20261212.md`. Runtime
provider/slot success, exact #103 state (not an audit gate), and full MTU3
source/caller parity remain open. Next continue remaining bounded helper and
provider-source parity from saved Image evidence.

## T-PHY USB2 property input follow-up — 2026-12-11

The authenticated factory base-plus-DTBO merge and captured stock live DTS
agree on the USB2 child's populated tuning properties and missing optional
keys. Values and zero-initialization implications are recorded in
`mtk-tphy-usb2-property-parser-image-source-review-20261211.md`. This closes
static stock-input mapping only; the exact #103 LK-final FDT and resulting
runtime values remain open.

## MTU3 assigned-clock defaults on same-run final FDT — 2026-12-12

`of_clk_set_defaults()`'s bounded Image/source path is already reviewed in
`of-clk-set-defaults-image-source-review-20261211.md`. Exact property lists
from same-run post-LK FDT `diagnostics/alpine-stock-20261125/live.dtb` contain
no `assigned-clock-parents`, `assigned-clock-rates`, or `assigned-clocks` on
MTU3, T-PHY parent, or either T-PHY child. Therefore the platform probe
wrapper's consumer-node defaults pass does not reparent or set rates before
these drivers on that captured tree. Focused record:
`mtu3-assigned-clock-defaults-final-fdt-crosscheck-20261212.md`. This closes
only these nodes and this FDT; provider-node defaults, LK mutations in other
boots, and runtime clock state remain separate.

## USB reserved-memory attachment helper — 2026-12-12

Ghidra 12.2 read-only existing-project export now closes the Image body and
exact incoming references for `of_reserved_mem_device_init_by_idx()` at
`0xffffff8008e7a79c`. Its argument validation, `memory-region` phandle
lookup, reserved-record/ops checks, 32-byte allocation, device callback,
assignment-list insertion, DMA configuration and error returns match active
`drivers/of/of_reserved_mem.c`. Same-run final FDT and authenticated merged
factory FDT both lack `memory-region` on MTU3 and the T-PHY parent, so this
call returns `-ENODEV` there; the Image caller ignores it and continues to
`of_device_add()`. Details and saved instructions/pseudocode/xrefs:
`of-reserved-mem-device-init-by-idx-image-source-review-20261212.md` and the
two `of-reserved-mem-device-init-by-idx-*20261212.txt` exports. This closes
only these helper/input branches, not all reserved-memory consumers or
whole-module parity.

## MTU3 managed IRQ request — 2026-12-12

The saved `ssusb_gadget_init` call at `0xffffff8008ca6cc4` passes the IRQ,
factory `mtu3_irq` CFI entry, NULL thread handler, zero flags, device name and
`mtu` cookie to `devm_request_threaded_irq()` at
`0xffffff80082b4760`. Its 16-byte devres allocation, call/error cleanup,
`request_threaded_irq()` error propagation and success registration match
active `kernel/irq/devres.c` and the inline `devm_request_irq()` in
`include/linux/interrupt.h`. Full raw/pseudocode and 71 incoming references
are retained and indexed. Report:
`mtu3-managed-irq-request-image-source-review-20261212.md`. This closes the
managed wrapper/caller edge, not runtime GIC-domain registration, Linux virq
assignment, or successful IRQ delivery.

## MTU3 generic IRQ request core — 2026-12-12

The managed wrapper's direct callee `request_threaded_irq()` at
`0xffffff80082afde4` is now exported/indexed with raw instructions, pseudocode
and 69 incoming references. Its disconnected-IRQ, flag, descriptor,
handler-default, `irqaction` allocation, IRQ-chip PM, `__setup_irq()` dispatch
and error-cleanup branches match active `kernel/irq/manage.c` at bounded
source-semantic scope. The `__setup_irq()` call body is now separately checked
for descriptor admission, trigger inheritance, non-shared initial-action path,
activation/startup, action install and cleanup. See
`mtu3-request-threaded-irq-image-source-review-20261212.md` and
`mtu3-irq-setup-image-source-review-20261212.md`. Remaining here: runtime
descriptor/chip state, Linux virq allocation and actual request success.

## Factory MTU3 OF IRQ input — 2026-12-12

The authenticated merged base+DTBO FDT sets `interrupt-parent=<1>` to its
`arm,gic-v3` node and MTU3 has one tuple `<0 0x80 4>` (`ssusb_mac`). The active
GIC translator maps this SPI specifier to hardware INTID 160, level-high.
See `platform-of-irq-resolution-review-20261202.md`; this does not establish
runtime irq-domain registration or a Linux virq, and does not rely on #103's
candidate FDT. The saved MTU3 `platform_get_irq(pdev, 0)` path propagates
`-EPROBE_DEFER` before resource fallback if no matching domain exists.

| Generic IRQ startup (`irq_startup`) | Closed at bounded source-semantic scope | `mtu3-irq-startup-image-source-review-20261212.md`; `irq-startup-image-export-20261212.txt`; `irq-startup-xrefs-20261212.txt`; `mtu3-selected-gic-chip-table-image-review-20261212.md`; `mtu3-gic-unmask-rwp-image-source-review-20261212.md` | Factory Image VA `0xffffff80082b1ae4`: already-started, normal, managed-affinity, and resend branches map to active `kernel/irq/chip.c`; two `__setup_irq()` callers are retained. The selected GIC chip tables have null startup/enable slots and bind shared unmask to `gic_unmask_irq`; its SPI INTID 160 distributor write and RWP wait path match active GIC source. The earlier “concrete chip callback unknown / next recover” note is superseded by the referenced table and unmask reviews. Runtime descriptor branch, static-key value, MMIO result, and interrupt delivery remain unknown. No source discrepancy. |

| MTU3 factory GIC domain allocation → IRQ startup/unmask | Closed at bounded source-semantic scope; prior chip-data conflict was a wrong clone | `mtu3-gic-domain-map-image-source-review-20261212.md`; `mtu3-selected-gic-chip-table-image-review-20261212.md`; `mtu3-gic-unmask-rwp-image-source-review-20261212.md`; `gic-selected-domain-alloc-stock-20261212.s`; `gic-selected-chip-table-bytes-20261212.hex`; `gic-unmask-rwp-stock-disassembly-20261212.s`; `irq-domain-set-info-image-export-20261212.txt`; `gic-kallsyms-focused-20261212.txt` | Selected GICv3 ops table `0xffffff80099d5600` resolves to ordinary `gic_irq_domain_alloc` at `0xffffff80080ba9a8`; MTU3 SPI INTID 160 receives selected `gic_chip`/`gic_eoimode1_chip` as `irq_data.chip` and host_data separately as chip_data. Both chip tables have null startup/enable and shared unmask; generic startup falls back to unmask. The selected CFI thunk targets `gic_unmask_irq` at `0xffffff80080baec4`; its SPI 160 distributor write, ISENABLER offset/bit calculation, and distributor RWP wait path match active `irq-gic-v3.c` at bounded semantic scope. Prior `0xffffff800867...` conflict was a false alarm from a separate clone. No source patch. Runtime key, actual descriptor/MMIO, IRQ success and #103 observations remain unclaimed. Next: continue the next incomplete boot-critical source-closure item in this checklist. |
| MTU3 FDT interrupt → GIC domain and hierarchy allocation | Partial; IRQ-domain, radix-tree create/insert, and SLUB consumer fast/slow allocation paths closed through `kmem_cache_alloc_trace()`, `new_slab_objects()` / `new_slab()` at bounded source-semantic scope | `try-charge-stock-and-counter-prefix-image-source-review-20261213.md`; `try-charge-ghidra-evidence-20261213.json`; `try-charge-ghidra-evidence-20261213-xrefs.tsv`; `memcg-kmem-charge-image-source-review-20261213.md`; `memcg-kmem-charge-ghidra-evidence-20261213.json`; `memcg-kmem-charge-ghidra-evidence-20261213-xrefs.tsv`; `memcg-kmem-charge-kallsyms-targets-20261213.txt`; `memcg-kmem-charge-kallsyms-data-20261213.txt`; `kmem-cache-alloc-trace-image-source-review-20261213.md`; `kmem-cache-alloc-trace-ghidra-export-20261213.txt`; `kmem-cache-alloc-trace-xrefs-20261213.txt`; `page-alloc-remove-mapping-image-source-review-20261213.md`; `remove-mapping-ghidra-export-20261213.txt`; `remove-mapping-ghidra-xrefs-20261213.tsv`; `remove-mapping-kallsyms-lookup-20261213.txt`; `pcp-fallback-mm-page-alloc-extfrag-trace-image-source-review-20261213.md`; `trace-mm-page-alloc-extfrag-kallsyms-lookup-20261213.txt`; `mm-page-alloc-tracepoint-image-source-review-20261213.md`; `mm-page-alloc-tracepoint-descriptor-image-data-20261213.txt`; `pcp-refill-page-alloc-zone-locked-trace-image-source-review-20261213.md`; `trace-mm-page-alloc-zone-locked-kallsyms-lookup-20261213.txt`; `mtu3-of-irq-domain-selection-image-source-review-20261212.md`; `mtu3-fwspec-mapping-image-source-review-20261212.md`; `mtu3-irq-domain-alloc-irqs-image-source-review-20261212.md`; `mtu3-irq-desc-alloc-image-source-review-20261212.md`; `mtu3-irq-alloc-descs-impl-image-source-review-20261212.md`; `mtu3-irq-domain-revmap-image-source-review-20261212.md`; `radix-tree-insert-image-source-review-20261212.md`; `radix-tree-create-extend-image-source-review-20261212.md`; radix create/extend/insert JSON, listing, xrefs and pseudocode exports; prior GIC/fwspec exports; `page-init-on-alloc-free-image-source-review-20261212.md`; `compaction-zonelist-suitable-image-source-review-20261212.md`; `mem-cgroup-soft-limit-reclaim-image-source-review-20261212.md`; `rmap-walk-dispatch-image-source-review-20261212.md`; `next-zones-zonelist-image-source-review-20261212.md`; `try-to-compact-pages-image-source-review-20261212.md`; `compaction-suitable-image-source-review-20261212.md`; `compact-zone-entry-image-source-review-20261212.md`; `compact-zone-loop-image-source-review-20261212.md`; `isolate-migratepages-block-image-source-review-20261212.md`; `migrate-pages-outer-loop-image-source-review-20261212.md`; `compaction-callbacks-image-source-review-20261212.md`; `isolate-freepages-block-image-source-review-20261212.md`; `map-pages-image-source-review-20261213.md`; `move-to-new-page-image-source-review-20261213.md`; `migrate-page-helpers-image-source-review-20261213.md`; `factory-pageflags-migration-image-source-review-20261213.md` | Factory MTU3 tuple `<0 0x80 4>` converts to a three-argument fwspec. Image argument conversion, `irq_find_matching_fwspec` list/select and selected GIC selector choose `gic_data.domain`, matching active source. `irq_create_fwspec_mapping` existing-vs-fresh, translation, hierarchy/legacy choice, trigger type and cleanup match source. Factory `__irq_domain_alloc_irqs` at `0xffffff80082b70c4` matches descriptor/irq_data/ops.alloc/success/rollback main flow and selected GIC allocation. `__irq_alloc_descs` at `0xffffff800923bbe4` and `alloc_desc()` at `0xffffff80082ac578` match dynamic/fixed base, bitmap/range growth, sparse descriptor/per-CPU counter/default/kobject initialization under captured stock config. The fresh GIC root tree path (revmap size zero) inserts hwirq 160 through the radix map. `__radix_tree_insert` at `0xffffff800922fa50`, `__radix_tree_create` at `0xffffff800922f640`, and `radix_tree_extend` at `0xffffff800922f864` match active `lib/radix-tree.c` for tree height/extension, child allocation/linking, slot resolution/insertion, counters, tags and `-ENOMEM` unwinds at bounded scope. Image `kmem_cache_alloc` at `0xffffff80083ecaa8` and `___slab_alloc` at `0xffffff80083ee160` match active SLUB fast/slow allocation flow through `new_slab_objects()` / `new_slab()`; see `radix-slab-allocator-image-source-review-20261212.md` and indexed raw/pseudocode/xrefs. Image `new_slab` at `0xffffff80083f0ed0` also matches active `slub.c` slab initialization and its preferred-order/minimum-order page request through the `__alloc_pages_nodemask()` API; see `radix-slab-allocator-image-source-review-20261212.md`. Factory `__alloc_pages_nodemask()` at `0xffffff800839815c` has a focused partial comparison: `MAX_ORDER` guard, `gfp_allowed_mask`, first `get_page_from_freelist()` call, and null-to-fallback branch match active source; see `page-alloc-slowpath-atomic-direct-reclaim-image-source-review-20261213.md`; `page-alloc-current-gfp-context-nocma-image-source-review-20261213.md`; `page-alloc-nodemask-entry-image-source-review-20261212.md`; `get-page-from-freelist-image-source-review-20261212.md`; `get-page-from-freelist-stock-export-20261212.txt`; `get-page-from-freelist-stock-xrefs-20261212.tsv`. Full `__alloc_pages_nodemask()` export is indexed (1,021 instructions, 99 incoming refs). `prepare_alloc_pages()` context is reviewed; `get_page_from_freelist()` outer zonelist/cpuset/dirty-limit/watermark/deferred-reclaim flow matches active source at bounded scope. The direct `__zone_watermark_ok()` predicate at `0xffffff8008397d58` also matches `mm/page_alloc.c:3140–3217`; see `zone-watermark-ok-image-source-review-20261212.md`. Factory `get_page_from_freelist()` also confirms CMA-first PCP selection for GFP bit 24 plus `MIGRATE_MOVABLE`; the missing `___GFP_CMA`/`__GFP_CMA` bit and order-0 source branch are restored in `include/linux/gfp.h:47,61,222–228` and `mm/page_alloc.c:2981–3007`. See `gfp-cma-pcp-priority-image-source-review-20261212.md`. The outer `get_populated_pcp_list()` list-empty/refill shell at `0xffffff800839d168` matches the active `__rmqueue_pcplist()`/`rmqueue_bulk()` composition for batch count, zone lock, free-page accounting, PCP count and empty-result return. Its 96-byte factory fallback-order table at `0xffffff8009a18f60` also matches active `fallbacks[]` for all six migratetypes; see `get-populated-pcp-fallback-table-image-bytes-20261212.hex` and `get-populated-pcp-list-image-source-gap-review-20261212.md`. Factory fallback suitability/stealing and pageblock-claim heuristics now match active `find_suitable_fallback()`/`__rmqueue_fallback()`/`steal_suitable_fallback()` at bounded scope; see `get-populated-pcp-list-image-source-gap-review-20261212.md` and `page-group-mobility-disabled-kallsyms-lookup-20261212.txt`. Page allocator preparation/zeroing, PCP bad-page validation, and page/SLUB/DMA-pool `init_on_alloc` / `init_on_free` branches now match at bounded scope; see `page-init-on-alloc-free-image-source-review-20261212.md`, `pcp-refill-page-validation-image-source-review-20261212.md`, and `slub-dmapool-init-on-image-source-review-20261212.md`. The costly-order `__GFP_NORETRY` / `COMPACT_DEFERRED` result branch in the inlined slowpath also matches `mm/page_alloc.c`; see `page-alloc-noretry-compaction-result-image-source-review-20261212.md`. Factory `__perform_reclaim()` call ordering also confirms and now restores PSI memstall bracketing around `try_to_free_pages()`; see `page-alloc-direct-reclaim-psi-image-source-review-20261212.md`. The progress-gated freelist/unreserve/drain retry also matches `__alloc_pages_direct_reclaim()`; see `page-alloc-direct-reclaim-progress-retry-image-source-review-20261212.md`, which also records the matching progress-counter reset and high-atomic retry threshold, and `page-alloc-reclaim-watermark-retry-image-source-review-20261212.md` for the per-zone watermark/congestion and worker-scheduling branches; and `page-alloc-cpuset-retry-image-source-review-20261212.md` for invalid-nodemask reset and sequence-cookie retry; and `page-alloc-oom-entry-retry-image-source-review-20261212.md` for OOM-control setup, lock contention and the pre-kill high-watermark retry; and `page-alloc-oom-guards-image-source-review-20261212.md` for the OOM gates, out_of_memory call condition, and no-fail reserve fallback. Factory `out_of_memory()` selection and OOM-victim retry/final NOFAIL path now have focused bounded reviews (`page-alloc-out-of-memory-selection-image-source-review-20261212.md`; `page-alloc-oom-victim-retry-and-nofail-image-source-review-20261212.md`). The `compaction_zonelist_suitable()` helper at `0xffffff80083c696c` and its `should_compact_retry()` caller decision now also match the active compaction retry policy at bounded scope; see `compaction-zonelist-suitable-image-source-review-20261212.md`. The factory `mem_cgroup_soft_limit_reclaim()` wrapper and inlined hierarchy scan also match active `mm/memcontrol.c` at bounded scope; see `mem-cgroup-soft-limit-reclaim-image-source-review-20261212.md`. The unlocked `rmap_walk()` dispatch now also matches its anon/file source branches for captured `CONFIG_KSM=n` (see the reports listed in this row). The locked `rmap_walk_locked()` dispatch is now separately source-checked; see `rmap-walk-locked-image-source-review-20261212.md`. Factory `__next_zones_zonelist()` at `0xffffff80083b7bf8` also matches the active cursor scan for factory `CONFIG_NUMA=n`, covering 30 incoming references across allocator/reclaim/compaction. Factory `try_to_compact_pages()` (`0xffffff80083c6b14`) also matches the active direct-compaction zone loop, deferred/result handling, and stop conditions for the caller's `COMPACT_PRIO_ASYNC` argument. Factory `compact_zone()` (`0xffffff80083c7ab4`) entry/setup through `migrate_prep_local()` also matches active source for counters/lists, mobility-derived migratetype, suitability returns, restart reset, scanner cursor setup, begin trace and local LRU drain; see `compact-zone-entry-image-source-review-20261212.md`; `compact-zone-loop-image-source-review-20261212.md`; `isolate-migratepages-block-image-source-review-20261212.md`; `migrate-pages-outer-loop-image-source-review-20261212.md`. Factory `migrate_pages()` PF_SWAPWRITE bracketing, ten-pass/retry state machine, result tally, migration counters/trace and restore tail match active source at bounded scope; its inner page-move algorithm remains open. Factory compaction alloc/free callback bodies match active source; `map_pages()` order extraction, post-allocation setup, page splitting, debug-list operations and list splice also match for the captured config. Factory `move_to_new_page()` LRU/`PageMovable` dispatch, mapping migration callback/fallback selection and successful-page cleanup also match at bounded scope. See `compaction-callbacks-image-source-review-20261212.md`, `isolate-freepages-block-image-source-review-20261212.md` and `map-pages-image-source-review-20261213.md`. Factory `compact_zone()` finished/result gate, migration-scanner caller, `migrate_pages()` invocation/error handling, async block skip, drain retry, free-page cleanup and accounting/trace tail match active source at bounded scope. The direct-compaction `isolate_migratepages_block()` throttle, async block policy, page classification/isolation order, failure putback/skip, and cleanup/accounting branches also match active source at bounded scope. The three generic page-migration helper bodies (`migrate_page_move_mapping()`, `migrate_page_states()`, `migrate_page_copy()`) now match their active-source branches for the captured config at bounded scope after restoring the factory MT6877 page-flag ordering and bit-6 state copy. Factory evidence maps `PG_error=8`, `PG_referenced=1`, `PG_uptodate=2`, `PG_active=5`, `PG_writeback=15`, `PG_mappedtodisk=17`, and an additional copied bit 6; the `PG_workingset` name for bit 6 is corroborated by the nearby 4.19 tree. Bit 22 remains an unnamed layout slot. Other helper callers and compiled layout/object parity are not closed. The compiler-expanded `__unmap_and_move()` caller state machine is now checked against active `mm/migrate.c:1001–1144` at bounded source-semantic scope; see `migration-unmap-and-move-state-machine-image-source-review-20261213.md`. Its lock/wait, filesystem callback, page-table/rmap helper internals and compiled layout parity remain separate. `isolate_freepages_block()` strict-CMA caller path, allocator slowpath/reclaim, and separate synchronous/kcompactd behavior also remain open or separately scoped; `map_pages()` itself is closed only for the captured config. The full body export is indexed. Remaining: full `__alloc_pages_nodemask()` slowpath/reclaim closure, other allocator accounting/trace callback internals, and compiled layout/object parity. The allocation return edge through factory `memcg_kmem_charge()` at `0xffffff80083f7edc` now matches active `mm/memcontrol.c:2638–2693` for bypass/root/non-root, charge, `__GFP_NOFAIL`, page-cgroup flag and CSS-release branches at bounded scope; see `memcg-kmem-charge-image-source-review-20261213.md`. The first factory `try_charge()` prefix (per-CPU stock consume, legacy memsw/memory counter ordering, rollback and batch retry) and the following atomic/force-charge, memcg-OOM/nonblocking, direct-reclaim ABI, post-reclaim margin, stock-drain, bounded retries and account-move wait/flag gates match active source. The saved factory `try_charge()` OOM outcomes, no-memory/force-charge split, forced counter charge, CSS references, stock refill/drain and memory-high tail now also match active source at bounded scope (`try-charge-oom-force-restock-image-source-review-20261213.md`). This completes the function-level control-flow comparison; lower reclaim/OOM/helper bodies, runtime memcg state, and whether the selected GIC allocation takes this path remain outside the claim. The wider allocator/GIC row stays Partial (`try-charge-stock-and-counter-prefix-image-source-review-20261213.md`; `try-charge-reclaim-gates-image-source-review-20261213.md`; `try-charge-account-move-retry-gates-image-source-review-20261213.md`; `wakeup-kswapd-image-source-review-20261214.md`; `kswapd-worker-image-source-correction-20261214.md`). Runtime allocation result and Linux virq remain unknown and are not inferred. |

**2026-12-12 addendum for this partial row:** caller arguments and first-attempt context are recorded in `page-alloc-nodemask-entry-image-source-review-20261212.md`. Factory `__irq_domain_add()` initializes the reverse-map radix root with `GFP_KERNEL`, so selected `__radix_tree_create()` uses blocking cache allocation; generic nonblocking `GFP_NOWARN`/preload is not the selected GIC-root path. `new_slab()` preferred/minimum-order flags are mapped. Image zone/mobility, cpuset hardwall/nodemask, low-watermark, optional CMA and first freelist-call setup match active `prepare_alloc_pages()`/`finalise_ac()` at bounded scope. The adjusted-flags `get_page_from_freelist()` call (`0xffffff8008398618`) and direct-reclaim gate match the slowpath structure. Factory KALLSYMS resolves the next eligible direct-compaction call target `0xffffff800839e014` to `__alloc_pages_direct_compact`; Image's costly/nonmovable-order, direct-reclaim and pfmemalloc checks plus six call arguments match the active source call shape. Still open: zoneref helper and freelist internals, direct-compaction body/result interpretation, reclaim/retry/OOM/watermarks, and full function parity. No runtime allocation outcome inferred.

**2026-12-12 continuation:** `__alloc_pages_direct_compact()` at `0xffffff800839e014` (factory Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`) is now compared through its full saved body against active `mm/page_alloc.c:3578–3622`; bounded control/data flow matches. The Image also confirms `psi_memstall_enter()`/`psi_memstall_leave()` around the `PF_MEMALLOC` no-reclaim section, while active source omitted these wrappers despite provenance-backed `CONFIG_PSI=1`. Minimal source correction is in `mm/page_alloc.c` with a declaration-only `include/linux/psi.h`; PSI implementation, Kconfig and scheduler integration remain open, so this is not build-complete. Focused report: `page-alloc-direct-compaction-psi-image-source-review-20261212.md`; retained function/PSI exports and xrefs are indexed. Row remains partial: zoneref and freelist internals, PSI core closure, reclaim/retry/OOM/watermarks, and full-function parity are open. Static only; no runtime outcome inferred.

**2026-12-12 PSI task-accounting continuation:** Factory `psi_task_change()` at `0xffffff8008298d40` (same Image SHA) is exported with pseudocode/raw instructions and 11 incoming Ghidra refs (10 call, 1 data). Its task flag mutation, idle-task return, cgroup-to-system group iteration, per-CPU elapsed-time and task-counter updates, state-mask derivation, PSI poll-worker queueing, and average-work wake logic map to the available 4.19 comparison code at bounded scope. The direct memstall callers pass `(current, 0, 2)` on enter and `(current, 2, 0)` on leave; the separate task flag `PF_MEMSTALL` is set/cleared in the wrappers. Exact call targets and callers resolve from factory KALLSYMS and are reported in `psi-task-change-image-source-review-20261212.md`. Available source comparison trees are reference only; active reconstruction still lacks `kernel/sched/psi.c`. PSI setup/configuration, other PSI entry points, scheduler/cgroup integration, and the remaining allocator closure remain open. No runtime execution inferred; static only.

**2026-12-12 scheduler PSI hook continuation:** Factory `scheduler_tick()` (`0xffffff80082690d0`) has a two-reference Ghidra export with raw instructions/pseudocode. Its `psi_disabled` gate, `task_struct->flags & PF_MEMSTALL` check and call to `psi_memstall_tick(curr, cpu)` at `0xffffff8008269218` were compared to active `kernel/sched/core.c`. Factory `psi_init()` establishes the static-key polarity; factory `psi_memstall_enter/leave()` establish the flag value `0x01000000`. The active tree omitted this hook and flag definition, so these narrowly confirmed source pieces were restored in `core.c`, `include/linux/sched.h`, and `include/linux/psi.h`. Report: `psi-scheduler-tick-image-source-review-20261212.md`; export/index entry saved. This closes only the reviewed scheduler call edge. PSI core, Kconfig/Kbuild, cgroup and remaining scheduler integration plus allocator internals remain open; row 816 stays partial. No build/test/config/device operation.

**2026-12-12 PSI init call-site continuation:** Factory `sched_init()` (`0xffffff8009c35aac`) calls `psi_init()` at `0xffffff8009c35e60`; the retained tail listing orders `init_schedstats` → `psi_init` → `init_uclamp` → `scheduler_running=1` → `task_rotate_work_init`. The exact factory config enables PSI, uclamp, and big-task migration. Active source had omitted `psi_init()` and placed `task_rotate_work_init()` before uclamp and `scheduler_running`; it now restores the factory order, with PSI call/prototype gated by `CONFIG_PSI`. Report: `sched-init-psi-image-source-review-20261212.md`; `psi_init` report is added to the address index. This closes only the init caller/order slice. PSI implementation/Kconfig/Kbuild and allocator parts remain open; row 816 remains partial. Static only; no build/test/config/device operation.

**2026-12-12 PSI boot-parameter parser continuation:** The previously missing factory function at `0xffffff8009c36600` was exported from the retained Ghidra 12.2 project read-only/no-analysis with pseudocode, raw instructions, and incoming refs. Factory KALLSYMS names it `setup_psi$...`; it calls exact KALLSYMS `kstrtobool` with the input and `&psi_enable`, returning true on parse success. `psi_enable` initial data byte at VA `0xffffff8009dc18f8` is `1`; exact stock config enables `CONFIG_PSI` and omits `CONFIG_PSI_DEFAULT_DISABLED`. This agrees with the available reference handler, but active tree still has no `kernel/sched/psi.c` or PSI Kconfig, so no standalone implementation was inserted. Report: `psi-enable-setup-image-source-review-20261212.md`; function and global initializer evidence are indexed. LK-supplied `psi=` argument and setup-table layout remain unknown. PSI core/Kconfig/Kbuild and allocator work remain open; row 816 partial. Static only; no config generation/build/test/device operation.

**2026-12-12 PSI Kconfig source restoration:** Exact factory autoconf enables `CONFIG_PSI` and omits `CONFIG_PSI_DEFAULT_DISABLED`; before this update, active `init/Kconfig` lacked both options and BL8000 initramfs defconfig lacked `CONFIG_PSI=y`. Restored the PSI Kconfig declarations in the task-accounting menu and added the defconfig selection. Report: `psi-kconfig-defconfig-source-review-20261212.md`. PSI implementation and `psi.o` Kbuild remain absent, so this corrects configuration intent only and does not close PSI or row 816. No generated config/build/test/device action.

**2026-12-12 PSI initialization/averaging continuation:** Factory `psi_init()` (`0xffffff8009c36624`) is called from factory `sched_init()` and either enables `psi_disabled` or, on the enabled branch, stores `1` to `psi_period` and calls `group_init(&psi_system)`. Factory `group_init()` and `update_averages()` use `psi_period` only as a zero/nonzero enable marker and use fixed interval `0x77729d00` (2,000,000,000 ns); `psi_avgs_work()` Listing range also schedules from that fixed period. This differs from the available 4.19 comparison source, where `psi_period` stores `jiffies_to_nsecs(PSI_FREQ)` and is used as the variable interval. Do not copy that donor period logic into the active reconstruction. Details and xrefs: `psi-init-averaging-period-image-review-20261212.md`; new factory exports are indexed. The active source still lacks `kernel/sched/psi.c`, so the PSI implementation remains open and no partial substitute was added. The `psi_avgs_work` pseudocode remains unavailable because the saved Ghidra project has no Function object at its KALLSYMS entry; 53 existing raw Listing instructions and its references are retained. PSI setup/runtime branch, other functions, cgroup and scheduler integration, plus allocator freelist/reclaim/retry/OOM closure remain open. Static only; no runtime behavior inferred.

Factory `collect_percpu_times()` at `0xffffff80082997a4` is now exported and compared with the available 4.19 implementation at bounded scope. Its seqcount-protected per-CPU snapshots, changed-state mask, non-idle weighting, and normalized group-total updates match; the Image's `4,000,000` conversion agrees with `nsecs_to_jiffies()` for provenance-backed stock `CONFIG_HZ=250`. Three call refs resolve to `psi_show`, `psi_avgs_work`, and `psi_poll_work`; one data ref is retained. Report: `psi-collect-percpu-times-image-source-review-20261212.md`. This closes the collection helper only; the fixed factory `psi_period` difference and incomplete active PSI subsystem remain as above.

Factory `psi_memstall_tick()` at `0xffffff80082991fc` is exported with pseudocode/raw instructions and 2 incoming refs. Its single call is from `scheduler_tick`; it walks PSI groups, updates per-CPU time buckets under seqcount, and applies the memstall-specific FULL sample capped at 4,000,000 ns, matching `record_times(..., true)` for stock `CONFIG_HZ=250`. Report: `psi-memstall-tick-image-source-review-20261212.md`. This closes the helper at static semantic scope only; it does not prove a runtime tick or any boot branch. Full PSI, scheduler/cgroup closure, fixed-period reconstruction, and allocator gaps remain open.

**2026-12-12 PSI scheduler-transition caller review:** Saved factory xrefs and raw call-site instructions confirm `psi_task_change()` edges from `try_to_wake_up` (`0xffffff80082649f0`), `activate_task` (`0xffffff80082658dc`), and `deactivate_task` (`0xffffff8008265be8`), with task/state arguments recorded in `psi-scheduler-transition-callers-image-review-20261212.md`. The active reconstruction lacks the corresponding `psi_ttwu_dequeue()`, `psi_enqueue()`, and `psi_dequeue()` integration and the wake-requeue task member used by the comparison helpers. This is a confirmed scheduler-source gap; the comparison tree alone does not establish the factory task-member offset, so no task layout patch was made. Next resolve that field from factory use-site/layout evidence and then restore these call paths. PSI scheduler integration and row 816 remain partial. Static only; no build/test/config/device operation.

**Correction, 2026-12-12:** The batched read-only Ghidra export of `try_to_wake_up`, `activate_task`, and `deactivate_task` resolved the field directly in the factory Image: `task_struct + 0x56c`, bit 4 is set after migration PSI-state clearing and consumed/cleared in activation; `in_iowait` is at `+0x570`, bit 1. The earlier “offset unproven/no patch” disposition is superseded. Restored `sched_psi_wake_requeue` and the Image-matched `psi_enqueue()`, `psi_dequeue()`, `psi_ttwu_dequeue()` helpers/calls in active `include/linux/psi.h`, `include/linux/sched.h`, `kernel/sched/sched.h`, `kernel/sched/stats.h`, and `kernel/sched/core.c`. Exact exports, arguments, hashes, source map and bounded scope: `psi-scheduler-transition-callers-image-review-20261212.md`; `psi-scheduler-transition-stock-exports-20261212.txt`; `try-to-wake-up-psi-caller-stock-export-20261212.txt`. The five function entries and export paths are indexed in `image-export-index.json` (84 functions, 272 unique artifact paths; factory Image hash verified by the index generator). The field's factory offset is known, but the active reconstructed `task_struct` still has broader layout gaps, so its compiled C offset is not claimed. These enqueue/dequeue/wakeup-migration scheduler transition paths are closed at bounded semantic scope. `rt_mutex_setprio()` and `cgroup_move_task()` PSI callers, PSI core/cgroup/Kbuild and allocator work remain open; row 816 remains partial. No build/test/config/device operation.

**2026-12-12 `rt_mutex_setprio()` xref disposition:** The direct factory reference at `0xffffff800826a14c` remains in the raw export but its containing block is marked unreachable by Ghidra; the gating selector's bit 1 remains set on the recovered branch. Active save/restore queue flags likewise suppress the newly restored helpers. No source call was added. Full bounded analysis: `psi-rt-mutex-setprio-call-edge-disposition-20261212.md`. This resolves that xref disposition only; the two `cgroup_move_task()` callers remain open. The export index includes the disposition report and now has 84 functions / 273 unique artifact paths, pending regeneration/validation. Row 816 remains partial.

**Correction, 2026-12-12 — PSI cgroup migration:** The retained Image export at `0xffffff8008299530` (`cgroup_move_task`, exact Image KALLSYMS match) shows the `psi_disabled` bypass, task-rq lock, RUNNING/IOWAIT/MEMSTALL mask construction, clear-state → `task->cgroups` publish → restore-state order, and unlock. This matches the bounded helper in the comparison tree. The direct caller is exact KALLSYMS `css_set_move_task()`; active `kernel/cgroup/cgroup.c` now calls the helper from that function, and `include/linux/psi.h` carries its CONFIG_PSI declaration/no-PSI direct-assignment stub. Evidence/hashes and exact limitations: `psi-cgroup-move-task-image-source-review-20261212.md`; raw/pseudocode, xrefs and KALLSYMS lookup are indexed under the factory Image SHA. This closes only the cgroup caller boundary and helper behavior review. Active `kernel/sched/psi.c` and `psi.o` Kbuild remain absent while the provenance-backed defconfig enables PSI, so PSI core and complete source/link closure remain open; row 816 remains partial. No build/test/config/device operation.

**2026-12-12 PSI cgroup allocation/free continuation:** Read-only Ghidra export and exact Image KALLSYMS resolve `psi_cgroup_alloc` (`0xffffff800829945c`) and `psi_cgroup_free` (`0xffffff80082994c0`), including callsites in `cgroup_mkdir` and `css_free_rwork_fn`. Allocation creates per-CPU storage and initializes a group at `cgroup+0x388` (`pcpu` at `+0x3a8`); failure skips BPF inheritance, BPF-inherit failure frees PSI state, and final child-cgroup release frees it before rstat exit/kfree. Report and hashes: `psi-cgroup-lifecycle-image-source-review-20261212.md`; all raw/pseudocode, xrefs, KALLSYMS and callsite ranges are indexed. Added the CONFIG_CGROUPS PSI API declarations and PSI-disabled stubs to active `include/linux/psi.h`. Active `struct cgroup` still has no PSI member or psi_types include, and its layout also differs in freezer/KABI fields; cgroup callsites are therefore not restored until the field/layout is reconciled against factory offsets. This closes the two helper behaviors and observed callsite ordering only; row 816 remains partial. Static only; no build/test/config/device operation.

**Correction, 2026-12-12 — PSI cgroup type/layout restoration:** Factory `group_init`, `psi_trigger_create`, `psi_cgroup_alloc/free` evidence cross-checks `psi_group.pcpu` at `+0x20`, trigger lock/list/counters/mask/period at `+0x220..+0x268`, and the `psi_group` field at `cgroup+0x388`; trigger objects are `0x78` bytes and per-CPU objects use `0x80`/`0x40` size/alignment. Restored `include/linux/psi_types.h`, inserted `struct psi_group psi` after `release_agent_work`, and restored the three Image-confirmed cgroup lifecycle calls/error-unwind order in `kernel/cgroup/cgroup.c`. Detailed offsets and limits: `psi-cgroup-structure-image-review-20261212.md`. This source layout is not compiler-measured (no build was run); cgroup freezer/KABI tail fields and the PSI core/Kbuild remain open. Row 816 remains partial. Static only.


**2026-12-12 continuation:** `get_page_from_freelist()` at factory Image VA `0xffffff8008399164` is reviewed against `mm/page_alloc.c:3282–3370` for its outer zone scan, cpuset and dirty-limit gates, watermark miss handling, deferred growth, no-watermark path, node-reclaim decision/result handling, `rmqueue()` entry and null-on-exhaustion. That outer-flow comparison had no discrepancy. A later focused review found and restored a separate CMA-first order-0 PCP branch; see `gfp-cma-pcp-priority-image-source-review-20261212.md`. Direct KALLSYMS helpers include `__cpuset_node_allowed`, `node_dirty_ok`, `__zone_watermark_ok`, `__next_zones_zonelist`, `__rmqueue_cma`, and `bad_page`; see `get-page-from-freelist-targets-lookup-20261212.txt`. Full `get_populated_pcp_list()` refill/fallback/pageblock/buddy-split composition and page preparation remain open, as do slowpath reclaim/OOM and config/runtime outcomes.


## Allocator watermark predicate and PCP refill edge (2026-12-12 continuation)

The saved read-only Ghidra export for factory `__zone_watermark_ok()` at
`0xffffff8008397d58` confirms the active `mm/page_alloc.c:3140–3217`
watermark, reserve, CMA and high-order free-list branches at bounded scope.
No source discrepancy was found. Report and indexed raw/xref export:
`zone-watermark-ok-image-source-review-20261212.md`.

The next direct helper `get_populated_pcp_list()` at
`0xffffff800839d168` is now exported with xrefs. Its Image body contains PCP
refill, buddy/free-area selection, migration fallback, pageblock updates,
accounting and validation. The similarly named donor helper is small; active
source distributes candidate behavior across PCP/refill and rmqueue routines.
This is a source-mapping question, not yet a proven discrepancy. Compare the
callee composition and caller gates before editing. See
`get-populated-pcp-list-image-source-gap-review-20261212.md`. Audit remains
open; static only, no build/test/config/device/boot/flash.


## GFP_CMA PCP priority restoration (2026-12-12 continuation)

Factory `get_page_from_freelist()` instructions at
`0xffffff8008399314..0xffffff8008399344` confirm the CMA PCP list is tried
first when GFP bit 24 is present and the migratetype is `MIGRATE_MOVABLE`; on
miss, the caller tries the original type. The active source lacked the flag
definition/mask range and this PCP choice. Restored `___GFP_CMA`/`__GFP_CMA`,
GFP bit-mask coverage, and the guarded CMA-first path in
`rmqueue_pcplist()`. See `gfp-cma-pcp-priority-image-source-review-20261212.md`.
The full factory `get_populated_pcp_list()` body remains open against the
active refill/fallback composition; no wholesale donor transplant.


## PCP refill outer shell comparison (2026-12-12 continuation)

The factory `get_populated_pcp_list()` entry/body at
`0xffffff800839d168` is now matched at bounded scope for nonempty-list return,
`pcp->batch` refill bound, zone lock/unlock, free-page counter adjustment,
accepted-page `pcp->count` update and null-on-empty return. These correspond to
active `__rmqueue_pcplist()`/`rmqueue_bulk()` in `mm/page_alloc.c`. The inner
page acquisition/reclassification loop remains open; next compare buddy-list
selection, fallback order, pageblock stealing and block splitting. Details and
exact addresses: `get-populated-pcp-list-image-source-gap-review-20261212.md`.


## Factory allocator fallback table (2026-12-12 continuation)

Decoded the 96-byte factory fallback table at VA `0xffffff8009a18f60` from
the hashed Image. All six rows match active `fallbacks[MIGRATE_TYPES][4]`:
UNMOVABLE, MOVABLE and RECLAIMABLE order; CMA and ISOLATE sentinels; and the
zero-initialized HIGHATOMIC row. Raw bytes:
`get-populated-pcp-fallback-table-image-bytes-20261212.hex`. The byte offset is
`0x1998f60`. This closes the fallback ordering table only; fallback-list
suitability, pageblock stealing and split/validation loop remain open.


## Fallback selection/pageblock-steal comparison (2026-12-12 continuation)

Factory fallback-list selection order, largest-order scan with movable
smallest-order retry, `can_steal_fallback()` gates, highatomic single-page
route and block-retype threshold match active source at bounded scope. The
Image flag at `0xffffff8009d73880` resolves to
`page_group_by_mobility_disabled`; factory `move_freepages_block` call at
`0xffffff800839dab8` passes the expected zone/page/requested-type/movable-count
shape. No source change. See
`get-populated-pcp-list-image-source-gap-review-20261212.md`. Remaining next
edge: selected buddy list removal, split/expand, pageblock-flag update details
and validation/accounting callbacks.


## Pageblock move and atomic flag update comparison (2026-12-12 continuation)

The saved factory body at `0xffffff8008396e94` (Image offset `0x316e94`)
contains the pageblock boundary wrapper with an inlined page scan. Its zone
clipping, optional movable counter, valid-page stepping, buddy-order list
move and page-count return match active `move_freepages_block()` plus
`move_freepages()` in `mm/page_alloc.c:2030–2106`, at bounded scope. The body
is Ghidra-unnamed; callsites and behavior support the association, but it is
not a direct KALLSYMS name match. Factory
`__ll_sc___cmpxchg_case_mb_8` at `0xffffff800864eba8` matches the 64-bit
LL/SC full-barrier primitive used by the active `set_pfnblock_flags_mask()`
retry loop. No source patch. Evidence: `move-freepages-block-image-source-review-20261212.md`.

This closes the previously open `move_freepages_block()` body and selected
pageblock cmpxchg edge. The selected buddy removal/split path was already
closed at bounded scope in the linked PCP report. Allocator segment remains
Partial; per-page validation/preparation, slowpath/reclaim/OOM and remaining
callbacks/statistics stay open. Static only.


## PCP refill validation and BAD_PAGE flag-range correction (2026-12-12)

The saved `get_populated_pcp_list()` branch plus a focused read-only Ghidra
export of factory `bad_page()` at `0xffffff800839c71c` now close the selected
PCP page-validation/rejection and diagnostic/taint path at bounded scope.
Factory checks page type/mapcount, mapping, refcount, preparation flags and
the memcg pointer; invalid pages are not queued, while free-page accounting
still reflects pages removed from buddy lists. This matches active
`check_pcp_refill()` / `check_new_page_bad()` / `rmqueue_bulk()` under the
captured stock config. The factory checks flag mask `0x7fffff`; authenticated
stock config plus active `page-flags.h` previously resolved to `0x1fffff`.
Restored the two extra checked bits for the MT6877, no-MEMORY_FAILURE case
in active `include/linux/page-flags.h`. The two bits' meanings remain unknown.
See `pcp-refill-page-validation-image-source-review-20261212.md` and indexed
factory raw/xref export for `bad_page()`. No build/test/config/device action.


## Page allocator `init_on_alloc` / `init_on_free` restoration (2026-12-12)

Saved Image pseudocode/listings and direct global xrefs confirm the page
allocator's allocation/free zeroing gates and the two early boolean handlers.
Restored the default-off Kconfig options, static keys, handlers, and page
clear paths in the active source. The authenticated stock config leaves both
default-on options unset. This closes only the page allocator side: xrefs show
additional SLUB users of both keys, now reviewed at bounded scope below. See
`page-init-on-alloc-free-image-source-review-20261212.md` and the retained
`init-on-*` exports/xrefs. No build/test/config/device action.

## SLUB and DMA-pool `init_on_alloc` / `init_on_free` continuation (2026-12-12)

The saved factory Image exports and direct key xrefs were followed through
`dma_pool_alloc/free`, SLUB single/bulk allocation and free, and
`report_meminit()`. Their zeroing, freelist-pointer and report branches now
match active `mm/dmapool.c`, `mm/slub.c`, `mm/slab.h`, and `init/main.c` at
bounded source-semantic scope. The source restoration and limits are recorded
in `slub-dmapool-init-on-image-source-review-20261212.md`; retained raw
instructions/pseudocode and KALLSYMS addresses are indexed. Runtime key values,
dynamic xrefs, compiler layout/object parity and full allocator closure remain
unverified. The allocator checklist item remains Partial because slowpath,
reclaim/OOM, accounting/trace and other allocator paths remain open. Static
only; no build/test/config/device/boot/flash.


## Factory OOM selection and kill path (2026-12-12)

Factory `out_of_memory()` at `0xffffff8008393f68` now matches active
`mm/oom_kill.c` through the notifier and dying-current branches, global versus
memcg constraint setup, panic policy, optional allocating-task path, candidate
selection/score tie-breaking, no-candidate handling, and `oom_kill_process()`
dispatch. The factory config has `CONFIG_NUMA` disabled, which accounts for
the absent NUMA cpuset/mempolicy portion of `constrained_alloc()`; memcg paths
remain present and were compared, including memcg task iteration and OOM-group
selection. `oom_badness()`, `task_will_free_mem()`, `__oom_kill_process()`, and
the reaper handoff were checked at bounded scope. See
`page-alloc-out-of-memory-selection-image-source-review-20261212.md` and the
indexed Ghidra/KALLSYMS exports. No discrepancy or source patch. The overall
allocator row remains Partial: next close the slowpath OOM-victim retry and
final no-page/NOFAIL return, then continue remaining reclaim/accounting paths.
Static only; no build/test/config/device/boot/flash.

**2026-12-13 allocator page-preparation success-tail addendum (row 845):**
Reused the retained factory `get_page_from_freelist()` export at
`0xffffff8008399164` (Image SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`). Its
successful `prep_new_page()` expansion at `0xffffff800839a114..0xffffff800839a194`
and `0xffffff800839a120..0xffffff800839a2d4` matches active
`mm/page_alloc.c:1986–2020`: private/refcount setup, optional compound metadata,
captured-config no-op debug/KASAN/poison/owner hooks, `init_on_free`/`init_on_alloc`
and `__GFP_ZERO` clearing, then the no-watermark pfmemalloc index. Existing
source review covers the static-key handlers/clear helper. No source discrepancy
or patch; report `page-preparation-success-tail-image-source-review-20261213.md`
is now linked from the address index. This closes only the page-preparation
success sub-edge; row 845 remains Partial for broader slowpath/reclaim,
accounting/helper internals and runtime/config provenance. No build/test/config/
device/boot/flash.

**2026-12-13 migration state-machine reconciliation (row 845):** The full
compiler-expanded factory `__unmap_and_move()` caller state machine is now
compared against active `mm/migrate.c:1001–1144` using the retained complete
`migrate_pages()` Image export and the focused page-lock, writeback, anon-vma,
destination-lock, private-buffer, rmap/PTE, move, unlock and success-reference
reports. The branches match at bounded source-semantic scope; no new Ghidra
export or source patch was needed. Corrected current-tree line references in
the focused migration reports. This does not close helper internals, other
compaction paths or allocator accounting/trace scope; row 845 remains Partial.
Checklist totals remain 40 / 30 bounded-closed / 8 Partial / 2 historical or
non-gating. Static only; no build/test/config/device/boot/flash.


## Factory OOM-victim retry and allocator no-page path (2026-12-12)

Using the saved complete `__alloc_pages_nodemask()` listing/pseudocode, the
post-OOM `tsk_is_oom_victim()` gate, progress retry, cpuset recheck, NOFAIL
warning guards, two-stage `ALLOC_HARDER` reserve fallback, and ordinary
`warn_alloc()`/NULL return now match active `mm/page_alloc.c` at bounded
scope. This is separate from the already reviewed `__alloc_pages_may_oom()`
`ALLOC_NO_WATERMARKS` fallback. See
`page-alloc-oom-victim-retry-and-nofail-image-source-review-20261212.md`.
No source patch. The full allocator item remains Partial; reclaim internals,
other slowpath branches and accounting/trace callbacks remain open. Static
only; no build/test/config/device/boot/flash.


## Factory final `warn_alloc()` diagnostic path (2026-12-12)

Factory `warn_alloc()` at `0xffffff8008397fd0` now matches the active
`__GFP_NOWARN`/rate-limit gates, warning formatting, cpuset/stack diagnostics,
and the inline `warn_alloc_show_mem()` filter through `show_mem()`. The
separate show-memory rate limiter is present; its large-node-only suppression
branch is compiled out with the captured `NODES_SHIFT=0` config. See
`page-alloc-warn-alloc-image-source-review-20261212.md` and the indexed
Ghidra/KALLSYMS exports. No source patch. This closes only the final warning
helper's bounded body; allocator slowpath/reclaim/accounting/trace paths
remain open. Static only.


## Factory direct-reclaim entry and priority loop (2026-12-12)

Factory `try_to_free_pages()` (`0xffffff80083ac1e8`) and
`do_try_to_free_pages()` (`0xffffff80083ac704`) have a bounded
Image/source comparison recorded in
`page-alloc-try-to-free-pages-image-source-review-20261212.md`. The
`__alloc_pages_nodemask()` call edge, reclaim-state initialization,
throttle/sentinel flow, trace/call ordering, priority descent, zone and node
iteration, reclaim/compaction stops, post-scan node updates, memcg-low retry,
and final results match active `mm/vmscan.c`. The called `shrink_node()` and
soft-limit reclaim internals remain open; the allocator row remains Partial.
Next inspect the factory `shrink_node()` body at `0xffffff80083af724` and its
LRU/reclaim callees. No discrepancy or source patch. Static only.


## Factory reclaim node and memcg scan orchestration (2026-12-12)

Factory `shrink_node()` / `shrink_node_memcg()` and their active/inactive LRU
scanner entries now have retained Ghidra pseudocode, raw instructions and
entry xrefs. The node memcg-protection/iteration, reclaim and vmpressure
accounting, kswapd/congestion control, scan-budget calculation, batching,
anon/file rebalance and active/inactive dispatch match active `mm/vmscan.c` at
bounded scope. See `page-alloc-shrink-node-image-source-review-20261212.md`.
The active/inactive scanner bodies and `shrink_page_list()` are subsequently
closed at bounded scope in `page-alloc-lru-list-scanners-image-source-review-20261212.md`
and `page-alloc-shrink-page-list-image-source-review-20261212.md`; the earlier
“still open/next follow” note is superseded. The nested
`try_to_release_page()` helper and its buffer-release fallback are now checked
in the 2026-12-13 addenda below. No source patch; allocator row remains Partial.
Static only.

## Factory slab shrinker continuation and confirmed correction (2026-12-12)

Factory `shrink_slab()` at `0xffffff80083aa640` and `do_shrink_slab()` at
`0xffffff80083af1ac` were exported from the saved Ghidra project read-only /
no-analysis and compared with active `mm/vmscan.c`. The selected allocator
edge is `shrink_node()` → `shrink_slab()` → `do_shrink_slab()`. Global and
memcg shrinker iteration, empty-map retry/bit restoration, scan accounting,
batching, tracepoints and deferred-count handling match at bounded scope.
The factory Image also confirms a `shrinker->seeks == 0` branch computing
`freeable >> 1`; the active source previously divided by `seeks` without that
branch. Restored the Image branch in `mm/vmscan.c`.

The same review found the active defconfig lacked factory-enabled
`CONFIG_MEMCG` and `CONFIG_MEMCG_SWAP`; restored both. Factory
`CONFIG_MEMCG_KMEM=y` follows from active Kconfig's default when MEMCG is
enabled and SLOB is disabled. See
`page-alloc-shrink-slab-image-source-review-20261212.md` and the saved
`shrink-slab-*` / `do-shrink-slab-*` exports, xrefs and KALLSYMS target list.
Whether any runtime shrinker has zero `seeks`, callback results and object
reclamation remain unknown. The allocator checklist row remains Partial;
other reclaim/accounting/trace paths remain. No config generation, build,
test, device action, boot or flash.

## Factory contiguous-range clean-page reclaim helper (2026-12-12)

Factory `reclaim_clean_pages_from_list()` at `0xffffff80083aabb0` and its
direct `alloc_contig_range()` caller at `0xffffff800839bec4` were checked from
saved Ghidra/KALLSYMS evidence against active `mm/vmscan.c` and
`mm/page_alloc.c`. Eligible file-cache pages are filtered by dirty/movable/
unevictable state, moved to a temporary list, reclaimed with
`TTU_IGNORE_ACCESS`, no stats and forced reclaim, then leftovers and isolated
file accounting are restored. The body and direct caller edge match at
bounded scope. Factory config enables CMA, compaction and memory isolation,
but no runtime CMA request is asserted. See
`reclaim-clean-pages-from-list-image-source-review-20261212.md` and adjacent
raw/pseudocode/xrefs/KALLSYMS exports. No patch. Allocator row remains Partial;
other slowpath/reclaim/accounting/trace branches remain open. Static only.

## Factory reverse-map unmap callback path (2026-12-12)

Factory `try_to_unmap()` (`0xffffff80083dd244`) and its callback
`try_to_unmap_one()` (`0xffffff80083dd35c`) are now compared against active
`mm/rmap.c`. The allocator caller in `shrink_page_list()` passes
`TTU_BATCH_FLUSH` (`0x40`): ordinary unlocked anon/file walk, mlock and young
PTE checks, deferred/immediate flush gate, dirty/RSS updates, HW-poison and
unused-PTE handling, anonymous swap/lazyfree transitions, file RSS, reverse
map removal and refcount release all match at bounded scope. Reports:
`page-alloc-try-to-unmap-image-source-review-20261212.md` and
`page-alloc-try-to-unmap-one-image-source-review-20261212.md`. The callback
had no stored Ghidra function in the saved project; its KALLSYMS-confirmed
entry was decompiled in a transient read-only pass, raw/pseudocode/xrefs were
saved, and Ghidra discarded the temporary function definition. No source
patch. `page_vma_mapped_walk()` and lower reverse-map traversal/flush paths
remain open; allocator checklist remains Partial. Static only.

## Factory ordinary PTE reverse-map lookup (2026-12-12)

Factory `page_vma_mapped_walk()` at `0xffffff80083db348` was exported from
the saved Ghidra project read-only/no-analysis; raw instructions, pseudocode
and entry xrefs are saved in `page-vma-mapped-walk-ghidra-export-20261212.txt`
and `page-vma-mapped-walk-ghidra-xrefs-20261212.txt`. Against active
`mm/page_vma_mapped.c`, the ordinary PTE walk, present/migration checks,
page-table lock and PFN match agree for factory config (4 KiB, 39-bit VA,
three levels; THP/HugeTLB off). No patch. This closes only that selected
lookup path. `rmap_walk()` iteration, TLB flush and other caller/config paths
remain open; allocator/reclaim checklist remains Partial. See
`page-vma-mapped-walk-image-source-review-20261212.md`. Static only.

## Factory reverse-map target-VMA branch (2026-12-12)

The factory Image gives `try_to_unmap()` a third target-VMA argument and
stores it at offset `+8` in the reverse-map control object. The anon/file
walkers directly call the callback once for that VMA; normal rmap-tree scans
remain the NULL-target path. `shrink_page_list()` forwards `scan_control+0x30`;
the migration caller explicitly passes NULL. The active reconstruction now
restores the argument, control slot, `scan_control.target_vma`, direct callback
paths and NULL arguments at other callers. Evidence/report:
`rmap-walk-target-vma-image-source-review-20261212.md`. This closes the
ordinary target-VMA reverse-map branch at bounded source-semantic scope, not
full Process Reclaim: factory `CONFIG_PROCESS_RECLAIM=y` and
`reclaim_pte_range()` still lack their Kconfig/procfs source in the active
tree. The following ordinary PTE TLB flush edge is now separately compared in
`page-alloc-tlb-flush-image-source-review-20261212.md`: factory ARM64 does not
select TLB batching, so the `TTU_BATCH_FLUSH` bit reaches the immediate
`ptep_clear_flush()` path. Other reverse-map cases and full reclaim remain
open; allocator row remains Partial. No build/test/config generation/device/boot/flash.

## Factory allocator successful-return tail (2026-12-12)

The saved `__alloc_pages_nodemask()` Image export's success tail now has a
bounded source comparison in
`page-alloc-success-tail-image-source-review-20261212.md`. Factory KALLSYMS
resolves the `memcg_kmem_charge()` call at `0xffffff8008398298`; charge failure
frees the page by order and clears the result before the `mm_page_alloc`
tracepoint dispatch. The charge gate, cleanup and trace arguments correspond
to active `mm/page_alloc.c`, `mm/memcontrol.c` and `include/trace/events/kmem.h`.
No source change. This narrows the allocator row but does not close its
slowpath/reclaim alternatives, callback internals, accounting or full function
parity. Static only; no build/test/config generation/device/boot/flash.

## Factory ordinary anon/file reverse-map traversal (2026-12-12)

The saved combined Ghidra export for `rmap_walk_anon()` and `rmap_walk_file()`
has now been checked through the normal NULL-target interval-tree branches.
Anon-vma lookup/locking, file mapping lock, pgoff bounds, interval iteration,
invalid-VMA filtering, callback stop order and unlock paths match active
`mm/rmap.c` for the captured `KSM=n`, `PREEMPT=y`, `DEBUG_VM=n`, THP-disabled
config. See `rmap-walk-anon-file-ordinary-iteration-image-source-review-20261212.md`.
This supplements the previously checked target-VMA branches and unlocked/
locked dispatchers. It does not close runtime callback/page state, all reverse
map callers, other config branches, full allocator reclaim, or overall boot
closure. No source patch; no build/test/config generation/device/boot/flash.

## Factory order-zero release into PCP (2026-12-12)

The memcg-charge failure cleanup's order-zero release path is now bounded-closed
through `free_unref_page_prepare()` and `free_unref_page_commit()`. Factory
Image matches the zero-order page-free trace, memcg uncharge/init-on-free
preparation, isolate versus PCP routing, migratetype normalization, list/count
updates and high-water bulk-drain trigger. See
`free-unref-page-order0-image-source-review-20261212.md`. `free_pcppages_bulk()`
now also matches PCP list rotation/drain, page validation, zone-lock/isolate
handling, inlined buddy return, accounting and drain trace arguments at bounded
scope; see `free-pcppages-bulk-image-source-review-20261212.md`. Higher-order
`__free_pages_ok()` prepare/check, success return, `PGFREE` accounting and call
to `free_one_page()` now match the captured factory branch at bounded scope;
see `free-pages-ok-higher-order-image-source-review-20261212.md`. These findings
do not close the allocator row, trace callback registration, runtime counters,
other free/reclaim paths or full buddy/coalescing behavior. No source patch;
static only.

## Factory higher-order page release and buddy merge (2026-12-12)

The memcg-charge failure cleanup's nonzero-order route through
`__free_pages_ok()` now matches the captured Image at bounded scope, including
page validation/prepare failure exit, `PGFREE` accounting and the
`free_one_page()` call. Factory `free_one_page()` also matches the wrapper's
zone-lock/isolate-migratetype handling and the config-selected inline
`__free_one_page()` merge path through order 10, including free-page/CMA
accounting, buddy/list/order updates and higher-order tail-placement heuristic.
See `free-pages-ok-higher-order-image-source-review-20261212.md` and
`free-one-page-image-source-review-20261212.md`. This closes those bounded
helper branches only; allocator slowpath, callback registration, runtime page
and zone state, and overall loading closure remain open. No source discrepancy
or patch; no build/test/config generation/device/boot/flash.

## Factory vmstat differential and ZRAM/ZSMALLOC config correction (2026-12-12)

Factory `__mod_zone_page_state()` at `0xffffff80083b816c` matches the active
SMP per-CPU differential/threshold-folding path, including atomic addition to
the per-zone and global counters. Its allocator callers pass `NR_FREE_PAGES`
and, for CMA, `NR_FREE_CMA_PAGES` at enum indices 0 and 12 under the captured
factory config. The captured config has `ZSMALLOC=y` and `ZRAM=y`; active Kconfig
defaults both off, contains no `select ZSMALLOC`, and the active defconfig had
neither option. Added only `CONFIG_ZSMALLOC=y` and `CONFIG_ZRAM=y` to the
active defconfig. See
`mod-zone-page-state-image-source-review-20261212.md`. No `.config` generation,
build or test was run. The allocator/GIC row and overall audit remain partial.

Factory `__ll_sc_atomic64_add()` at `0xffffff800864e4a8` was then exported
read-only and compared with `arch/arm64/include/asm/atomic_ll_sc.h`: its six
instructions implement the matching relaxed LL/SC add/retry loop used by the
vmstat fold. The exact export and limits are in
`ll-sc-atomic64-add-image-source-review-20261212.md`. Since the captured
config enables LSE alternatives, this does not establish which alternative a
running CPU selects. No source discrepancy or patch. The allocator/GIC row
remains Partial; no build/test/config generation/device/boot/flash.

## Dynamic reserved-memory allocation continuation (2026-12-12)

Factory `early_init_dt_alloc_reserved_memory_arch()` at `0xffffff8009c83bf0` and its `memblock_find_in_range()` target at `0xffffff80083e326c` were exported from the saved project in two focused Ghidra 12.2 read-only/no-analysis passes. The exact call arguments, zero-end conversion, `-ENOMEM`, output write, `no-map` removal, and ordinary reserve branch match the active source after the confirmed correction to `drivers/of/of_reserved_mem.c`. `memblock_find_in_range()` confirms mirror-aware allocation plus warning and unmirrored retry, matching active `mm/memblock.c`. Full evidence and limits: `reserved-memory-dynamic-alloc-image-source-review-20261212.md`. No numeric allocation address, runtime mirror flag, build, test, generated config, device action, boot or flash is claimed. The memory/FDT and overall audit rows remain Partial.

## Factory strict CMA free-page isolation caller — 2026-12-13

The strict `isolate_freepages_range()` caller at `0xffffff80083c5638` and its
`strict=true` call to `isolate_freepages_block()` at `0xffffff80083c5714` now
match active `mm/compaction.c`: incomplete PFN ranges yield zero, then the
caller maps and releases any partially isolated list before returning failure.
Evidence: `isolate-freepages-range-strict-cma-image-source-review-20261213.md`;
the helper's strict branch and previous `strict=false` path are in
`isolate-freepages-block-image-source-review-20261212.md`. This closes the
upstream `alloc_contig_range()` argument/result edge as well: after its
`test_pages_isolated()` success branch it passes `&cc`, `outer_start`, and
`end`, maps a zero result to `-EBUSY`, and undoes pageblock isolation. See
`alloc-contig-strict-isolation-caller-image-source-review-20261213.md`.
These strict-path sub-edges are bounded; allocator/reclaim remains Partial and
the 32-row disposition is unchanged. No discrepancy or patch; static only.

## Factory contiguous-allocation migration/reclaim retry loop — 2026-12-13

The inlined `__alloc_contig_migrate_range()` loop in factory
`alloc_contig_range()` now has a focused Image/source comparison. It selects
`MIGRATE_SYNC`, alternates an empty migration list through
`isolate_migratepages_range()` with clean-page reclaim and `migrate_pages()`,
caps retries at five, retains negative results or returns `-EBUSY`, and puts
back remaining pages on failure. The selected arguments and order match
`mm/page_alloc.c`; factory targets are resolved for the range isolator,
`reclaim_clean_pages_from_list()`, and `migrate_pages()`. Evidence:
`alloc-contig-migration-retry-loop-image-source-review-20261213.md` and the
indexed exact Image listing/KALLSYMS lookup. This is bounded closure; allocator
slowpath/reclaim and accounting remain Partial. No discrepancy or patch.

## Factory contiguous-range pageblock cleanup — 2026-12-13

Factory `undo_isolate_page_range()` at `0xffffff8008400bec` now matches the
active wrapper: it checks pageblock-aligned bounds, walks the aligned PFN
range, skips invalid/non-isolated pageblocks, and calls
`unset_migratetype_isolate()` for blocks still marked `MIGRATE_ISOLATE`.
`alloc_contig_range()` supplies its aligned endpoints and original migratetype
from the shared success/failure cleanup tail. Evidence:
`undo-isolate-page-range-image-source-review-20261213.md`. This closes the
wrapper only; `unset_migratetype_isolate()` internals and overall allocator
slowpath/reclaim remain open, so row 845 is still Partial. No discrepancy or
patch; static only.

## Factory isolated-pageblock restoration — 2026-12-13

The delegated `unset_migratetype_isolate()` body at
`0xffffff80084009e8` is now compared with `mm/page_isolation.c`: under the
zone lock, it either migrates free pages in the block and updates free/CMA
counters, or isolates a larger buddy page for re-merging after the block type
is restored; it then updates `nr_isolate_pageblock`, unlocks, and performs the
large-page post-allocation/free sequence when selected. The MIGRATE_ISOLATE
and CMA enum values align with factory instructions. Evidence:
`unset-migratetype-isolate-image-source-review-20261213.md`. Helper subedges
for page-state and buddy/free-list mechanics remain separately scoped; the
overall allocator row remains Partial. No discrepancy or patch.

## Factory free-buddy isolation/accounting — 2026-12-13

The delegated `__isolate_free_page()` body at `0xffffff8008397a60` now matches
`mm/page_alloc.c`: it requires a buddy page, applies the inlined order-zero
watermark gate for ordinary/CMA blocks, updates free and CMA counters,
removes the buddy from its free list, and for large extents retypes eligible
pageblocks to movable while preserving isolate/CMA/high-atomic blocks. Its
successful return is the isolated page count; watermark failure returns zero.
Evidence: `isolate-free-page-image-source-review-20261213.md` and the indexed
factory listing/target lookup. The watermark, pageblock atomic and buddy-list
helpers have separate bounded reports. No discrepancy or source patch; row
845 remains Partial for allocator slowpath/reclaim and remaining edges.


**2026-12-13 pageblock isolation-start addendum (row 845):** Factory `start_isolate_page_range()` at `0xffffff8008400758` checks aligned bounds, walks the half-open PFN range in `0x400`-PFN pageblocks, skips blocks without an online valid page, and on the first failure rolls back only earlier blocks before returning `-EBUSY`. The body includes the isolation transaction corresponding to active `set_migratetype_isolate()`; it is inlined in the factory Image, so no standalone KALLSYMS body exists. Direct helper identities and evidence limits are recorded in `start-isolate-page-range-image-source-review-20261213.md` and the raw/KALLSYMS exports. Active `mm/page_isolation.c` matches at bounded control-flow scope; no discrepancy or source patch. Row 845 remains Partial for remaining allocator slowpath/reclaim/accounting branches. Static only; no build/test/config generation/device/boot/flash.


**2026-12-13 unmovable-page classification addendum (row 845):** Factory `has_unmovable_pages()` at `0xffffff800839bbe0` has a bounded raw-Image/source comparison covering the CMA pageblock exception, reserved-page and movable-zone handling, huge-page migration/skip behavior, zero-ref buddy extents, optional HWPoison skip, PageMovable/PageLRU classification and strict `found > count` cutoff. Its `start_isolate_page_range()` caller at `0xffffff80084008ac` passes count zero, requested migratetype in `w3` and skip flag in `x4`. Active `mm/page_alloc.c:7797–7901` matches at bounded control-flow scope; no discrepancy or source patch. Ghidra pseudocode and complete incoming xrefs remain missing: import timed out at 330000 ms, and the 600000-ms retry ended at the 450-s client deadline without REA output. See `has-unmovable-pages-image-source-review-20261213.md`; row 845 remains Partial. Static only; no build/test/config generation/device/boot/flash.


**2026-12-13 MTU3 `ippc` named-resource edge:** Factory `mtu3_probe()` calls `platform_get_resource_byname(pdev, IORESOURCE_MEM, "ippc")` at `0xffffff8008ca2e94`, then passes the result with `&pdev->dev` to `devm_ioremap_resource()`. Factory `platform_get_resource_byname()` at `0xffffff8008888e9c` loops over the platform resource array in 0x60-byte records, skips null names, compares `(flags & 0x1f00)` before `strcmp`, returns the first exact type/name match or NULL. This matches active `drivers/base/platform.c:163–179`. Authenticated factory FDT names resource 0 `mac` and resource 1 `ippc`, so the checked static route selects the second MEM tuple at `0x11203e00` size `0x100`; mapping behavior is separately reviewed. Evidence: `mtu3-ippc-resource-lookup-image-source-review-20261213.md`. No source discrepancy or patch. This closes only the named lookup/caller input edge; runtime claim/map success and final FDT on other runs remain unknown. Row 845 remains Partial; MTU3/probe rows remain Partial. Static only; no build/test/config generation/device/boot/flash.

**2026-12-13 MTU3 `mac` named-resource edge:** Factory `ssusb_gadget_init()` at `0xffffff8008ca67dc` calls `platform_get_resource_byname(pdev, IORESOURCE_MEM, "mac")` at `0xffffff8008ca684c`, then passes the result and `&pdev->dev` to `devm_ioremap_resource()` at `0xffffff8008ca685c`. The already-reviewed Image helper at `0xffffff8008888e9c` selects the first exact type/name match. The authenticated `/usb0@11201000` merged FDT names resource 0 `mac` at `0x11201000` size `0x2e00`, followed by resource 1 `ippc` at `0x11203e00` size `0x100`. In the factory static path, the shared MTU3 setup maps `ippc` before gadget initialization maps `mac`. Active `drivers/usb/mtu3/mtu3_core.c` matches; resource mapping internals are separately reviewed. Evidence: `mtu3-mac-resource-lookup-image-source-review-20261213.md`. No source discrepancy or patch. Runtime resource creation/claim/map and #103 final-FDT identity remain unknown; MTU3/probe rows remain Partial. Static only; no build/test/config generation/device/boot/flash.

**2026-12-13 driver-core `bus_add_device` edge:** Factory Image function at `0xffffff8008883bc0` is KALLSYMS `bus_add_device` (offset `0x803bc0`). Its checked body adds bus attribute groups, creates the two sysfs links in order, appends the device to the bus klist, and unwinds links/groups/reference in reverse on failure, matching active `drivers/base/bus.c:478–512`. The direct `device_add` caller is at `0xffffff800887ff1c` and matches `core.c:2587–2589` and `BusError` cleanup at 2651. Ghidra export, xrefs and KALLSYMS target resolution are retained and indexed; see `bus-add-device-image-source-review-20261213.md`. One data xref at `0xffffff80092b31d8` has unresolved context but is not needed for this call branch. No discrepancy or source patch. The row disposition is unchanged; `device_add_groups` is a remaining helper edge. Static only; no build/test/config generation/device/boot/flash.

**2026-12-13 driver-core attribute-group helper edge:** The factory CFI entry `device_add_groups.cfi_jt` at `0xffffff800925b0d0` branches to KALLSYMS `device_add_groups` (`0xffffff800887f4d0`), which passes `dev + 0x10` and the groups array to `sysfs_create_groups` (`0xffffff80084b381c`). The latter loops over NULL-terminated groups and, after a failure, removes only previously created groups in reverse order. This matches active `drivers/base/core.c:1743–1747` and `fs/sysfs/group.c:190–211`. Exact references, raw/pseudocode and KALLSYMS mapping are recorded in `device-add-groups-image-source-review-20261213.md`. The underlying `internal_create_group()` attribute/file mechanics are beyond this edge. No discrepancy or patch; driver-core row disposition unchanged. Static only; no build/test/config generation/device/boot/flash.

**2026-12-13 driver-core bus symlink creation edge:** In the factory `bus_add_device()` path, `sysfs_create_link()` at `0xffffff80084b2fe8` checks the parent kobject's `sd` (`+0x30`) and returns `-EFAULT` if absent; `sysfs_do_create_link_sd()` at `0xffffff80084b2f20` takes a target kernfs reference under `sysfs_symlink_target_lock`, returns `-ENOENT` for a missing target directory, and otherwise creates the link and propagates errors, warning on `-EEXIST`. `kernfs_create_link()` at `0xffffff80084b1a24` creates a `KERNFS_LINK` node, retains the target, and unwinds on allocation/add failure. These branches match active `fs/sysfs/symlink.c:20–52,66–93` and `fs/kernfs/symlink.c:26–56`; no source discrepancy or patch. Evidence: `bus-add-device-sysfs-link-image-source-review-20261213.md` plus indexed raw/pseudocode/xrefs/KALLSYMS. The `bus_add_device()` row remains a bounded sub-edge; MTU3 and OF-population rows stay Partial. Static only; no build/test/config generation/device/boot/flash.

**2026-12-13 kernfs symlink-node insertion continuation:** Factory `kernfs_new_node()` at `0xffffff80084ae568` matches active `fs/kernfs/dir.c:686–700`: resolve root, allocate through `__kernfs_new_node`, take the parent reference, and attach the parent pointer. `kernfs_add_one()` at `0xffffff80084ae840` matches `dir.c:762–813`: mutex, namespace/type/empty/inactive-parent gates, name hash/sibling insertion, optional parent timestamps, unlock, and activation order. Evidence and limits are appended to `bus-add-device-sysfs-link-image-source-review-20261213.md`; raw/pseudocode/xrefs/KALLSYMS files are address-indexed. No discrepancy or patch. Lower allocation/sibling/activation helpers remain outside this bounded comparison; checklist row dispositions do not change. Static only; no build/test/config generation/device/boot/flash.

**2026-12-13 kernfs sibling collision/insertion edge:** Factory `kernfs_link_sibling()` at `0xffffff80084ae9b4` compares the precomputed hash, namespace and name in the parent children RB tree, returns `-EEXIST` on an exact duplicate, otherwise inserts/rebalances and increments subdirectory count only for directory nodes. This matches active `fs/kernfs/dir.c:347–380`. Raw/pseudocode/xrefs/KALLSYMS are indexed and summarized in `bus-add-device-sysfs-link-image-source-review-20261213.md`. No mismatch or patch; this remains a bounded sub-edge and does not change overall row dispositions. Static only; no build/test/config generation/device/boot/flash.

**2026-12-13 kernfs node allocator/init edge:** Factory `__kernfs_new_node()` at `0xffffff80084ae5dc` matches active `fs/kernfs/dir.c:620–683`: `GFP_KERNEL` name copy, zeroed node allocation, IDR preload plus `GFP_ATOMIC` cyclic ID allocation under lock, inode/generation/ref/active/RB initialization, optional ownership setattr, and ordered cleanup on allocation/IDR/setattr failure. Encoded flags match active `include/linux/gfp.h`. Evidence and limits are in `bus-add-device-sysfs-link-image-source-review-20261213.md` and the indexed focused export. No discrepancy or patch. Lower allocation/IDR/setattr helper implementations remain outside this edge; checklist disposition unchanged. Static only; no build/test/config generation/device/boot/flash.

**2026-12-13 kernfs activation after insertion:** Factory `kernfs_activate()` at `0xffffff80084aeab4` matches active `fs/kernfs/dir.c:1242–1273`, including the inlined post-order `kernfs_next_descendant_post()` walk at 1208–1239. It locks, walks from the leftmost descendant through the root, skips activated nodes, checks parent/RB and deactivated-counter invariants, subtracts `KN_DEACTIVATED_BIAS`, sets `KERNFS_ACTIVATED`, and unlocks. Raw/pseudocode/xrefs/KALLSYMS are indexed and summarized in `bus-add-device-sysfs-link-image-source-review-20261213.md`. No discrepancy or patch; runtime visibility is not inferred. Checklist rows remain at prior disposition. Static only; no build/test/config generation/device/boot/flash.
**2026-12-13 allocator slowpath helper addendum (row 845):** Factory
`zone_reclaimable_pages()` at `0xffffff80083aa01c` was exported from the
read-only Ghidra project and compared with active `mm/vmscan.c:319–333`.
File-LRU snapshots are always summed; anon-LRU snapshots are added only when
swap pages are available; aggregate values are clamped nonnegative. This
matches the source at bounded scope; no discrepancy or source patch. The
function export and address-keyed index entry are retained in
`zone-reclaimable-pages-image-source-review-20261213.md` and
`image-export-index.json`. This helper closure does not change row 845's
Partial status: remaining allocator slowpath/reclaim/accounting branches are
open. Static only; no build/test/config generation/device/boot/flash.

**2026-12-13 migration pagevec LRU callback addendum (row 845):** Factory
`__pagevec_lru_add_fn$6963ffd0204f453e4f9c8c2ed5d1c959` at
`0xffffff80083a6ae8`, reached through the pagevec callback thunk, matches
active `mm/swap.c:866–923` at bounded scope: mark LRU and order with a full
barrier, choose evictable versus unevictable list, update reclaim/event
counters, insert and issue the trace callback. The `CONFIG_DEBUG_VM` check is
compiled out for captured config. Evidence:
`pagevec-lru-add-callback-image-source-review-20261213.md` and indexed Ghidra
export. Subsequent 2026-12-13 addenda below close the caller's lruvec
selection and single-node drain/release/reset path. Lower insertion/accounting
helpers remain open; row 845 is still Partial. Static only; no build, test,
config generation, device action, boot, or flash.

**2026-12-13 migration-success LRU putback addendum (row 845):** Factory
`putback_lru_page()` at `0xffffff80083aab60`, reached from the successful
`__unmap_and_move()` tail at `0xffffff80083f3e90` / `0xffffff80083f3fb8`, calls
the per-CPU pagevec helper, then drops the isolated-page reference through
`__ll_sc_atomic_sub_return`; zero reaches `__put_page()`. The helper body at
`0xffffff80083a4fac` is Ghidra auto-named and behavior-mapped to active
`__lru_cache_add()`; no exact local KALLSYMS identity is claimed. This matches
`mm/vmscan.c`, `mm/swap.c` and `include/linux/mm.h` for captured config. See
`putback-lru-page-image-source-review-20261213.md` and the indexed exports.
The subsequent pagevec callback/drain reports below close the captured
single-node ordinary-page drain path at bounded scope. Lower helpers and other
allocator/reclaim edges remain open; row 845 is still Partial. Static only; no
build/test/config generation/device/boot/flash.

**2026-12-13 order-zero free-list batch addendum (row 845):** Factory
`free_unref_page_list()` at `0xffffff8008397858` matches active
`mm/page_alloc.c:2879–2913`: safe prepare pass with PFN staging and unlink on
prepare rejection, IRQ-masked trace/commit pass, IRQ restore/re-disable every
32 pages, and final interrupt-state restore. Its prepare and commit helpers
have separate bounded reports. Evidence:
`free-unref-page-list-image-source-review-20261213.md` and indexed Ghidra
export. Lower PCP/buddy helpers remain separately scoped; row 845 is still
Partial. Static only; no build/test/config generation/device/boot/flash.

**2026-12-13 memcg release-list wrapper addendum (row 845):** The factory
`release_pages()` tail calls auto-named body `FUN_ffffff80083fa8ac` at
`0xffffff80083fa8ac` with the staged free list. Its memcg-disabled and
empty-list exits, gather initialization, per-page uncharge loop, and
conditional batch flush match active `mem_cgroup_uncharge_list()` /
`uncharge_list()` in `mm/memcontrol.c:6242–6263`. The body is behavior-mapped;
its exact KALLSYMS identity and the `uncharge_page`/`uncharge_batch` bodies are
not established. Evidence: `mem-cgroup-uncharge-list-image-source-review-20261213.md`
and indexed Ghidra export. Row 845 remains Partial. Static only; no
build/test/config generation/device/boot/flash.

**2026-12-13 memcg per-page/batch uncharge addendum (row 845):** Factory
auto-named bodies `FUN_ffffff80083fa3dc` and `FUN_ffffff80083fa4f0` were
exported together in one read-only Ghidra pass. The per-page body matches the
memcg-change flush/reset, Kmemcg handling, THP/anon/file/shmem/PGPGOUT
gathering, dummy-page assignment and page memcg clear in active
`mm/memcontrol.c:6161–6190`. The batch body matches total-page calculation,
non-root counter uncharge and OOM recovery gates, IRQ-masked per-CPU state
updates/event check, IRQ restore and non-root CSS reference release in
`mm/memcontrol.c:6120–6143`. Captured config has `CONFIG_DEBUG_VM` unset, so
the source `VM_BUG_ON_PAGE` assertions are compiled out, consistent with the
Image. Evidence and limits:
`mem-cgroup-uncharge-page-batch-image-source-review-20261213.md` plus both
indexed JSON exports. No discrepancy or source patch. The private functions'
exact KALLSYMS names and deeper helper implementations remain unproven; row 845
remains Partial for wider allocator/reclaim/accounting closure. Static only;
no build/test/config generation/device/boot/flash.

**2026-12-13 direct-reclaim buffer-release chain addendum (row 845):**
Factory `try_to_release_page()` at `0xffffff8008392064` was exported from the
saved Ghidra 12.2 project read-only/no-analysis (48 instructions, 13 entry
refs) and compared with active `mm/filemap.c:3354–3367`. Its locked-page and
writeback gates, optional `a_ops->releasepage(page, gfp_mask)` dispatch and
fallback to `try_to_free_buffers()` match. The selected `shrink_page_list()`
call at `0xffffff80083ab250` passes the page and scan-control GFP value as
expected. The fallback's `drop_buffers()` body at `0xffffff80084575f8` was
then exported from the same project (75 instructions, 3 refs) and matches
active `fs/buffer.c:3231–3261`: reject dirty/locked/referenced buffers, detach
association links only after a full successful scan, clear page-private state,
drop the page reference and return success. Evidence:
`try-to-release-page-image-source-review-20261213.md` and
`drop-buffers-image-source-review-20261213.md`; both are address-indexed.
No source discrepancy or patch. Indirect filesystem callback outcomes and
lower list/refcount helpers remain open; row 845 remains Partial. Static only;
no build/test/config/device/boot/flash.


**2026-12-13 `free_buffer_head()` addendum (row 845):** Factory KALLSYMS
identifies `free_buffer_head` at `0xffffff8008453440`. Its saved Ghidra 12.2
read-only body and six recorded incoming refs show the association-list BUG
gate, `kmem_cache_free`, preempt-guarded per-CPU decrement, rate limiter,
online-CPU accounting sum and threshold flag update. These match active
`fs/buffer.c:3351–3397` at bounded static scope. Report and indexed facets:
`free-buffer-head-image-source-review-20261213.md`. No mismatch or patch.
Runtime CPU counts/threshold state and lower page-refcount helpers stay
unknown; row 845 remains Partial. Static only; no build/test/config/device/
boot/flash.

**2026-12-13 `__put_page()` caller edge (row 845):** The selected factory
`drop_buffers()` path calls exact KALLSYMS `__put_page` at
`0xffffff80083a425c` only after a page-refcount decrement returns zero. Its
39-instruction body routes ordinary pages to cache/LRU release plus
`free_unref_page`, or compound pages through the function-pointer table at
`0xffffff8009a18f50` after the CFI gate. This matches active `mm/swap.c:77–115`
and `include/linux/mm.h:681–708` at bounded control-flow scope. The table's
second slot points to CFI stub `0xffffff8009262ed8`, whose branch target is
factory `free_compound_page` at `0xffffff80083964e8`; the first 16 table bytes
match the captured-config two-entry source initializer. Table extent remains
inferred from source/config, not explicitly bounded in Ghidra. Evidence:
`put-page-image-source-review-20261213.md`, with indexed raw/pseudocode/xrefs
and read-only table/stub exports.
No discrepancy or patch. Row 845 remains Partial. Static only; no
build/test/config/device/boot/flash.

**2026-12-13 compound destructor + page-cache release edges (row 845):** The
factory CFI stub for the compound destructor points to
`free_compound_page()` at `0xffffff80083964e8`; its 10-instruction body obtains
order (zero when the head flag is absent) and calls already-reviewed
`__free_pages_ok()` at `0xffffff80083966a0`, matching active
`page_alloc.c:639–642` and `mm.h:713–718`. Separately, the helper at
`0xffffff80083a70e8`, shared by `__put_page()` and `release_pages()`, matches
active `__page_cache_release()` at `mm/swap.c:53–75`: conditional LRU removal,
PageWaiters clear, memcg uncharge and active-flag clear. Reports:
`free-compound-page-image-source-review-20261213.md` and
`page-cache-release-image-source-review-20261213.md`. The latter helper's exact
KALLSYMS name and the lower LRU/memcg helper bodies remain open; no discrepancy
or patch. Row 845 remains Partial. Static only; no build/test/config/device/
boot/flash.

**2026-12-13 per-page memcg uncharge wrapper (row 845):** Factory helper
`FUN_ffffff80083fa368` is called by the page-cache/LRU release body at
`0xffffff80083a7280`. Its memcg-disabled and null-page-memcg gates, zeroed
gather initialization, per-page gather call and batch flush match active
`mem_cgroup_uncharge()` at `mm/memcontrol.c:6225–6241`. The per-page and batch
callee bodies have separate reports. Evidence:
`page-memcg-uncharge-image-source-review-20261213.md`; no discrepancy or patch.
Runtime memcg state and lower helper outcomes remain unknown; row 845 stays
Partial. Static only; no build/test/config/device/boot/flash.

**2026-12-13 hierarchical page-counter uncharge addendum (row 845):** Factory
`FUN_ffffff80083f4c50`, called by the memcg batch body for memory, memsw and
conditional kmem counters, returns for null and otherwise repeatedly calls
`FUN_ffffff80083f48c4` with the current counter and amount before advancing via
the parent pointer at `+0x20`. This matches active `page_counter_uncharge()`
at `mm/page_counter.c:155–161`. Evidence:
`page-counter-uncharge-image-source-review-20261213.md` and indexed Ghidra
export. Child `page_counter_cancel()` parity remains open; no discrepancy or
source patch. Row 845 remains Partial for remaining allocator/reclaim and
accounting paths. Static only; no build/test/config generation/device/boot/flash.

**2026-12-13 page-counter cancel addendum (row 845):** The called body at
`0xffffff80083f48c4` subtracts the requested pages from local usage, updates
the immediate parent's min/low protected-usage totals from the resulting
usage, and takes the warning path for a negative result. This matches active
`page_counter_cancel()` plus inlined `propagate_protected_usage()` at
`mm/page_counter.c:16–47,55–63`; the `page_counter_uncharge()` caller performs
the separate parent traversal. Evidence:
`page-counter-cancel-image-source-review-20261213.md` and indexed Ghidra export.
No discrepancy or patch. Row 845 remains Partial for remaining
allocator/reclaim/accounting closure. Static only; no
build/test/config generation/device/boot/flash.

**2026-12-13 memcg event-check addendum (row 845):** Factory
`FUN_ffffff80083fa01c`, called from the uncharge batch with the memcg in x0
while local IRQs are masked, matches the threshold-event
ratelimit gate, soft-limit event gate and hierarchy threshold walk in active
`memcg_check_events()` at `mm/memcontrol.c:789–810`. The captured single-node
config removes the optional NUMA-info branch and folds page-to-node selection
to the single node. Its inline soft-limit branch also matches per-node excess
calculation, on-tree gating, locked removal, ordered reinsertion and unlock
in `mem_cgroup_update_tree()` plus insert/remove helpers at
`mm/memcontrol.c:507–638`. Runtime event firing/tree changes are not inferred.
Evidence: `memcg-check-events-image-source-review-20261213.md` and indexed
Ghidra export. RCU, eventfd and individual RB primitive bodies remain open; no
discrepancy or patch. Row 845 remains Partial. Static only; no
build/test/config generation/device/boot/flash.

**2026-12-13 memcg threshold-array addendum (row 845):** Factory
`FUN_ffffff80083ff468` selects the memory or memsw primary threshold array,
obtains usage (including root-memcg tree aggregation), signals entries for
crossings in either direction and updates the current-threshold index. This
matches `__mem_cgroup_threshold()` / `mem_cgroup_usage()` at
`mm/memcontrol.c:3052–3071,3565–3611`. The event-check caller supplies the
memory/memsw selector. Runtime crossings/signals are not inferred. Evidence:
`memcg-threshold-events-image-source-review-20261213.md` and indexed Ghidra
export. RCU, eventfd and root-iteration helper internals remain open; no
discrepancy or patch. Row 845 remains Partial. Static only; no
build/test/config generation/device/boot/flash.

**2026-12-13 migration pagevec lruvec lookup addendum (row 845):** Factory
`mem_cgroup_page_lruvec()` at `0xffffff80083f5cb0` matches active
`mm/memcontrol.c:1119–1150`: use node `pgdat->lruvec` when memcg is disabled;
otherwise select the page's memcg or root memcg per-node lruvec and refresh its
`pgdat` pointer when needed. The migration pagevec caller passes the page and
node before invoking the already-reviewed LRU insertion callback. Evidence:
`mem-cgroup-page-lruvec-image-source-review-20261213.md` and indexed Ghidra
export. Runtime memcg-disabled state is not inferred. The later pagevec
drain/release addendum below supersedes the earlier open status for single-node
lock transitions and the ordinary `release_pages()` path. Lower
list/accounting helpers remain open; row 845 is still Partial. Static only; no
build/test/config generation/device/boot/flash.

**2026-12-13 migration pagevec drain/release addendum (row 845):** In the
factory `CONFIG_NUMA=n` path, the inlined `__lru_cache_add()` drain holds the
single node's IRQ-safe LRU lock around the pagevec callback walk, unlocks,
passes `(pages, count)` to Ghidra body `FUN_ffffff80083a66f0`, and resets the
pagevec count. That body matches the ordinary-page branch of active
`release_pages()` at `mm/swap.c:718–791`: atomic ref drop, LRU removal for a
zero-ref LRU page, active/waiter clearing, batched unlock, memcg uncharge and
free-list release. Exact factory KALLSYMS identity for the body is not
established; it is mapped by call contract and body behavior. Evidence:
`migration-lru-pagevec-drain-release-pages-image-source-review-20261213.md`
and indexed Ghidra export. Row 845 remains Partial for lower free/list helpers
and broader allocator/reclaim/accounting closure. Static only; no
build/test/config generation/device/boot/flash.

**2026-12-13 memcg CSS reference release addendum (row 845):** The final
non-root branch in factory `uncharge_batch()` skips `css_put_many()` for
`CSS_NO_REF`, otherwise subtracts `nr_pages` via per-CPU or atomic percpu_ref
mode and invokes the release callback only on an atomic zero transition. It
occurs after the saved DAIF state is restored, matching
`include/linux/cgroup.h:411–421` and `include/linux/percpu-refcount.h:275–287`.
Evidence: `mem-cgroup-uncharge-page-batch-image-source-review-20261213.md` and
the indexed raw listing. Runtime CSS/refcount mode and release outcome remain
unknown. No discrepancy or patch; row 845 remains Partial. Static only; no
build/test/config generation/device/boot/flash.

**2026-12-13 workingset shadow/refault addendum (row 845):** Factory
`workingset_eviction()` (`0xffffff80083ca2e4`) and `workingset_refault()`
(`0xffffff80083ca3ac`) plus caller `add_to_page_cache_lru()`
(`0xffffff800838ea5c`) were exported from the saved Ghidra project. Image
SHA-256 is `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The factory shadow stores the PageWorkingset-mapped bit 6 in shadow bit 2,
memcg ID at bits 3–18, and bucketed age at bit 19+. Refault restores bit 6
and increments factory `workingset_restore` (node-stat index 11); the exact
`vmstat_text` table and caller ABI are retained. The active source's previous
18-bit timestamp offset and omitted restoration behavior were corrected only
for `CONFIG_MACH_MT6877 && CONFIG_MEMCG && !CONFIG_NUMA`; the generic path is
unchanged. See `workingset-shadow-image-source-review-20261213.md` and the
indexed listings/table data. Captured config provenance is not a cryptographic
Image binding; bit-6 naming is based on the existing page-flag reconstruction.
Row 845 remains Partial for remaining slowpath, migration, reclaim and
accounting closure. Static only; no build/test/config/device/boot/flash.

**2026-12-13 `remove_mapping()` wrapper addendum (row 845):** The second
incoming reference to factory `__remove_mapping()` at `0xffffff80083aa984` is
now resolved as `remove_mapping()` at `0xffffff80083aa970`. It passes
`reclaimed=false`; success performs a release store of refcount 1 at
`page+0x34` and returns success, matching active `mm/vmscan.c:975–985` and
`page_ref_unfreeze()` in `include/linux/page_ref.h`. Batched raw/pseudocode
exports for `invalidate_inode_page()` (`0xffffff80083a76d8`) and
`page_cache_pipe_buf_steal()` (`0xffffff800844a754`) confirm their selected
precondition/result paths match `mm/truncate.c` and `fs/splice.c` at bounded
scope. See `remove-mapping-wrapper-and-callers-image-source-review-20261213.md`
and the indexed exports. The apparent third incoming reference is now resolved
from the factory Image as KALLSYMS address-table entry 9553 (the wrapper's
adjacent entry is 9552), not a behavioral caller; see
`remove-mapping-kallsyms-address-table-check-20261213.txt`. Lower helper
internals, runtime state and other allocator/reclaim branches remain open; row
845 stays Partial. Static only; no build/test/config/device/boot/flash.

**2026-12-13 allocator retry-to-OOM sequence addendum (row 845):** The
connected factory path from `try_to_free_pages()` progress through immediate
freelist/high-atomic/drain retry, no-progress and per-zone watermark retry,
compaction retry, cpuset race handling, OOM arbitration, OOM-victim retry, and
the final no-page/`__GFP_NOFAIL` tail was checked for ordering in the saved
`__alloc_pages_nodemask()` listing and reconciled with the active slowpath.
Its bounded branch reviews are consolidated in
`allocator-reclaim-retry-to-oom-sequence-image-source-review-20261213.md`;
the individual Ghidra export and per-branch reports remain linked in the
index. No source discrepancy or patch. This closes the connected retry/OOM
sequence only; the full allocator function, other accounting/trace internals,
and remaining allocator/reclaim branches keep row 845 Partial. Static only;
no build/test/config/device/boot/flash.

**2026-12-13 swap-reclaim insertion addendum (row 845):** Factory
`add_to_swap()` at `0xffffff80083e5dac`, reached from `shrink_page_list()`
after its dirty/IO permission gate, matches the active swap-entry, preload,
swap-cache insertion and dirty-page success/failure flow. The captured call
uses GFP mask `0x10220`; its `radix_tree_maybe_preload_order()` branch sees no
`__GFP_DIRECT_RECLAIM` bit and skips preload after entering the preload
critical section. The cache insertion body matches `__add_to_swap_cache()`
for the captured THP-disabled config. Evidence:
`add-to-swap-image-source-review-20261213.md` plus the three indexed Ghidra
exports. No discrepancy or source patch. Swap-space availability and insert
success remain runtime unknowns; nested swap-entry and radix internals remain
open. Row 845 remains Partial. Static only; no
build/test/config generation/device/boot/flash.

**2026-12-13 swap-entry allocation addendum (row 845):** Factory
`get_swap_page()` at `0xffffff80083ebd24`, called from `add_to_swap()` at
`0xffffff80083e5dc0`, matches active `mm/swap_slots.c:310–359` at bounded
control-flow scope. The Image checks swap-slot-cache enable/initialization and
the per-CPU free-slot thresholds, deactivates/drains below `0x80` slots per
online CPU, reactivates above `0x140`, consumes and clears cached entries,
refills via `0xffffff80083e6d98`, and falls back to one global allocation.
Those constants match active `5*64` and `2*64` thresholds. The factory body
omits the THP-swap path. The captured config from a documented live stock
`4.19.191+ #1` kernel enables swap and memcg swap accounting, but is not
independently tied to this Image hash; the common path's memcg charge failure
returns the entry through `put_swap_page()` and clears it. Evidence:
`get-swap-page-image-source-review-20261213.md` and the indexed read-only Ghidra
export. The nested `get_swap_pages()` allocation internals, runtime swap
availability/cache state and charge outcome remain open/unknown. No discrepancy
or source patch; row 845 remains Partial. Static only; no build/test/config
generation/device/boot/flash.

**2026-12-13 device-link dependency-walk addendum:** The missing helper
`device_is_dependent$87cf7002265f8ea4a2fa7948cad20539` at factory VA
`0xffffff800887e0b4` now has a focused Ghidra 12.2 read-only pseudocode/xref
export, indexed by Image SHA-256/address. Its direct call from
`device_link_add()` at `0xffffff800887dd28`, both recursive edges, and exact
`flags == 0xc0` skip match active `drivers/base/core.c:108–157` at bounded
source-semantic scope. Five incoming references are recorded; the additional
call at `0xffffff8009267d1c` and data reference at `0xffffff80092b2e50` are not
behaviorally attributed. Evidence:
`device-link-add-existing-new-links-image-source-review-20261212.md` and
`device-is-dependent-image-refs-pseudo-20261213.json`. No discrepancy or source
patch. Driver-core/USB partial rows and overall checklist counts are unchanged;
runtime supplier/provider membership remains unknown. Static only; no
build/test/config generation/device/boot/flash.

**2026-12-13 swap-slot return/release addendum (row 845):** Factory
`free_swap_slot()` at `0xffffff80083ebc0c` matches the per-CPU returned-slot
cache gate, IRQ-safe lock/recheck, 64-entry flush and direct fallback.
`swapcache_free_entries()` at `0xffffff80083e79c4` matches sorted device-group
release, swap-info validation/locking, swap-map/cluster updates, memcg uncharge,
free-page accounting and optional block-device callback. See
`swap-slot-release-image-source-review-20261213.md` and the indexed exports.
No discrepancy or patch.

The cache-only reclaim continuation also matches: `mem_cgroup_uncharge_swap()`
at `0xffffff80083fa23c` clears the swap-cgroup ID, resolves the memcg under RCU,
uncharges the hierarchy-selected counter, updates `MEMCG_SWAP`, and releases
the ID/CSS reference; `swap_cgroup_record()` at `0xffffff80084002d4` matches
the IRQ-safe ID-map store/clear across map-page boundaries; and
`mem_cgroup_id_put_many()` at `0xffffff80083fb404` matches final IDR removal
and CSS reference release. Reports:
`mem-cgroup-uncharge-swap-image-source-review-20261213.md`,
`swap-cgroup-record-image-source-review-20261213.md`, and
`mem-cgroup-id-put-many-image-source-review-20261213.md`. Runtime IDs,
hierarchy/refcount modes and callbacks remain unknown; no discrepancy or
source patch.

Factory `swap_do_scheduled_discard()` at `0xffffff80083eaee4` matches the SSD
discard-list drain, lock handoff, extent discard calls and cluster return; its
`swap_discard_work()` wrapper at `0xffffff80083eb8f4` matches work-to-swap-info
container recovery and `si->lock` around the drain. Evidence:
`swap-do-scheduled-discard-image-source-review-20261213.md` and indexed Ghidra
exports. Workqueue scheduling and device response remain outside this bounded
comparison. No discrepancy or patch. Row 845 remains Partial. Static only;
no build/test/config generation/device/boot/flash.

**2026-12-13 swap-space selection addendum (row 845):** Exact factory
`get_swap_pages()` at `0xffffff80083e6d98`, called by the slot-cache refill and
single-entry fallback, matches active `mm/swapfile.c:952–1037` at bounded
scope. The Image clamps the request to 64 and current free slots, reserves it
with `__ll_sc_atomic64_sub`, requeues each available swap-info entry, applies
the `highest_bit`/`SWP_WRITEOK` gate, calls exact `scan_swap_map_slots()` at
`0xffffff80083e6f98` with `SWAP_HAS_CACHE` (`0x40`), retries the availability
list after an empty result, and refunds the unfilled count with
`__ll_sc_atomic64_add`. Exact identities for the function and helpers are
recorded in `get-swap-pages-kallsyms-lookup-20261213.txt`; raw instructions,
pseudocode and incoming refs are in the indexed read-only Ghidra export.
Internal swap-map search/allocation, runtime provider membership and swap
availability remain open/unknown. No discrepancy or source patch; row 845
remains Partial. Static only; no build/test/config generation/device/boot/flash.

**2026-12-13 swap-map allocation addendum (row 845):** Factory
`scan_swap_map_slots()` at `0xffffff80083e6f98` matches active
`mm/swapfile.c:693–903` for the reviewed `get_swap_pages()` caller. The Image
selects ordinary or per-CPU SSD clusters, checks swap flags/bounds, allocates
free map entries with cluster accounting, handles cache-only entries through
the swap-cache reclaim path, applies its latency/reschedule budget, wraps the
search and clears `SWP_SCANNING` on return. Its SSD helper
`scan_swap_map_try_ssd_cluster()` at `0xffffff80083eada8` separately matches
active `swapfile.c:560–609` for per-CPU cluster reuse, free-cluster selection,
discard scheduling and slot scan. Exact evidence and scope, including the
separate caller outside this path, are in
`scan-swap-map-slots-image-source-review-20261213.md` and the indexed Ghidra
exports. No discrepancy or source patch; row 845 remains Partial.

Continuation of the cache-only reclaim edge: factory `try_to_free_swap()` at
`0xffffff80083e83c8` matches the active page-cache/writeback/swapcount and
suspended-storage guards, then deletes the entry, dirties the page and returns
success. Factory `delete_from_swap_cache()` at `0xffffff80083e5e5c` matches
the mapping lock, radix deletion, page flag/counter/event updates, unlock,
`put_swap_page()` delegation and page-reference decrement. See
`try-to-free-swap-image-source-review-20261213.md` and
`delete-from-swap-cache-image-source-review-20261213.md`; other callers and
lower helpers remain open. No discrepancy or patch.

Factory `put_swap_page()` at `0xffffff80083e7878`, reached after memcg charge
failure and after cache deletion, matches active `mm/swapfile.c:1223–1271`
for the ordinary entry: validate swap-info/type/offset/map state, select the
cluster or swap-info lock, clear `SWAP_HAS_CACHE` while preserving other
references, and queue a cache-only entry through `free_swap_slot()`.
`put-swap-page-image-source-review-20261213.md` and its indexed export record
the branch and limits. Free-slot cache internals remain open; no discrepancy
or patch. Row 845 remains Partial. Static only; no build/test/config
generation/device/boot/flash.


**2026-12-13 fw_devlink population-resume addendum (row 59):** Factory
`fw_devlink_resume()` at `0xffffff800887f034` now has a focused Image/source
review backed by a batch Ghidra export of only the missing pseudocode and
incoming xrefs for `fw_devlink_pause()` / `fw_devlink_resume()`. On the final
pause-count transition to zero, Image calls
`device_link_add_missing_supplier_links()`, moves the global deferred-fwdevlink
list to a local list in order, resets the global head, unlocks, then removes
each `dev+0xf0` node and calls `bus_probe_device(dev)`. This matches active
`drivers/base/core.c:1290–1319` and confirms a population-time re-dispatch
after `device_add()` has already called `bus_probe_device()`. During the pause,
`really_probe()` can stop at the mandatory-supplier gate before entering
MTU3's driver callback. This queue is separate from the ordinary
`-EPROBE_DEFER` retry worker queue. Exact final-LK-FDT queue contents, provider
binding and a particular first defer remain runtime unknowns. Evidence:
`fw-devlink-resume-image-source-review-20261213.md` and the
indexed Ghidra JSON. No source discrepancy or patch. Row 59 remains Partial
for lower supplier/resource and runtime resource/IRQ state; checklist counts
are unchanged. Static only; no build/test/config generation/device/boot/flash.


**2026-12-13 MTU3 first-dispatch boundary (row 58):** The updated
`mtu3-stock-resource-provider-defer-graph-20261211.md` now separates the
OF-population fw_devlink wait from an actual MTU3 driver callback. In the
pause window, `device_add()` dispatches `bus_probe_device()`, but
`really_probe()` can stop at `device_links_check_suppliers()` before the MTU3
callback. `fw_devlink_resume()` re-dispatches after supplier-link parsing; a
later `-EPROBE_DEFER` returned from inside `mtu3_probe()` instead releases
devres and uses the ordinary deferred-probe worker. Once MTU3's callback
starts, its first clock-provider request is mandatory `sys_ck` (`<0x45 0x24>`
→ IFRAO ID 36 `ifrao_ssusb`); preceding `vusb33` has no FDT supply mapping,
and the first PHY request is later at index 0 (`<0xcb 3>`). This matches
factory Image call order and authenticated FDT inputs, but does not identify
which attempt ran or which provider result caused a particular runtime defer.
Evidence is in `fw-devlink-resume-image-source-review-20261213.md`,
`mtu3-stock-resource-provider-defer-graph-20261211.md`, and the separately
reviewed really-probe/deferred-worker reports. Row 58 remains Partial; no
source discrepancy or patch. Static only; no build/test/config generation/
device/boot/flash.


## Factory allocator `mm_page_alloc` trace dispatch (2026-12-13)

The shared `__alloc_pages_nodemask()` return-tail tracepoint at
`0xffffff80083982a0..0xffffff8008398378` now has a focused Image/source review.
Factory KALLSYMS and raw descriptor bytes identify
`__tracepoint_mm_page_alloc` at `0xffffff8009f5da68`, with key at `+0x8`,
callback-list pointer at `+0x20`, 0x18-byte callback entries, and initial
zero key/list contents. The Image checks both the static key and current CPU
online status (`cpu_number` / `__cpu_online_mask`), then dispatches
`(data,page,order,gfp_flags,migratetype)` and performs preemption/trace
recursion cleanup. This matches `mm/page_alloc.c:4499`, the event prototype in
`include/trace/events/kmem.h`, `DECLARE_TRACE()`'s CPU-online condition, and
`__DO_TRACE()` in active `include/linux/tracepoint.h`. Initial zero contents do
not establish post-init tracing state. Evidence: `mm-page-alloc-tracepoint-image-source-review-20261213.md`
and `mm-page-alloc-tracepoint-descriptor-image-data-20261213.txt`. No
discrepancy or patch; row 845 remains Partial for remaining slowpath/reclaim
and other accounting/trace internals. Static only; no build/test/config/device/boot/flash.


## Factory allocator reclaim `__remove_mapping()` (2026-12-13)

Factory `__remove_mapping()` at `0xffffff80083aa9a4` was exported from the
saved Ghidra project read-only; the Image was not re-imported or reanalyzed.
The selected `shrink_page_list()` caller at `0xffffff80083ab810` passes
`reclaimed=true`. Lock/refcount freeze, dirty-page rollback, swap-cache
uncharge/deletion/slot release, file-cache shadow handling, page-cache removal,
and the optional `a_ops->freepage` callback order match active
`mm/vmscan.c:878–967` at bounded scope. Captured config branches (`THP=n`,
`FS_DAX=n`, `DEBUG_PAGE_REF=n`) explain compile-time-absent alternatives but
are not cryptographically bound to this Image. The other caller, a data
reference, runtime page/refcount/swap state, indirect callback and object
parity remain open. No source discrepancy or patch. Row 845 remains Partial.
Evidence: `page-alloc-remove-mapping-image-source-review-20261213.md` and the
indexed raw/pseudocode/xrefs/KALLSYMS lookup. Static only; no
build/test/config generation/device/boot/flash.

**2026-12-13 allocator trace addendum (row 845):** Factory
`__alloc_pages_nodemask()`'s inlined `reclaim_retry_zone` tracepoint at
`0xffffff8008398a48..0xffffff8008398b28` now has event-specific proof. A
read-only Ghidra 12.2 ReferenceManager pass links the factory callsite to
descriptor key `0xffffff8009f5d480` and callback list
`0xffffff8009f5d498`; factory KALLSYMS and Image bytes identify the descriptor
and initial `reclaim_retry_zone` name. The callback arguments, static-key and
CPU-online gates, callback-list stride/dispatch and cleanup match active
`mm/page_alloc.c`, `include/trace/events/oom.h` and generic tracepoint macros at
bounded scope. Evidence: `reclaim-retry-zone-tracepoint-image-source-review-20261213.md`,
`reclaim-retry-zone-tracepoint-xrefs-20261213.txt`,
`reclaim-retry-zone-tracepoint-image-data-20261213.txt`, and
`reclaim-retry-zone-kallsyms-lookup-20261213.txt`. No discrepancy or patch;
initial zero key/list does not establish runtime enablement. Row 845 remains
Partial for other allocator/migration/accounting branches and the remaining
GIC descriptor-allocation consumer path. Static only; no build/test/config
generation/device/boot/flash.

**2026-12-13 direct-reclaim trace addendum (row 845):** Factory
`try_to_free_pages()` at `0xffffff80083ac1e8` now has event-specific coverage
for both `mm_vmscan_direct_reclaim_begin` and `..._end`. Read-only Ghidra xrefs
link the exact key and funcs reads at `0xffffff80083ac464/0xffffff80083ac4b8`
and `0xffffff80083ac55c/0xffffff80083ac5a0`; factory KALLSYMS and Image words
identify both descriptors and strings. Callback arguments and begin → reclaim
→ end ordering match active `mm/vmscan.c`, `include/trace/events/vmscan.h`
and generic tracepoint source at bounded scope. Evidence:
`direct-reclaim-tracepoint-image-source-review-20261213.md`,
`try-to-free-pages-tracepoint-xrefs-20261213.txt`,
`try-to-free-pages-tracepoint-image-data-20261213.txt`, and
`try-to-free-pages-tracepoint-kallsyms-lookup-20261213.txt`. No discrepancy or
patch; runtime registration and callback state remain unknown. Row 845 remains
Partial for other allocator/migration/accounting and GIC descriptor-allocation
edges. Static only; no build/test/config generation/device/boot/flash.

**2026-12-13 GIC descriptor kmalloc class addendum (row 845):** Factory
`alloc_desc()` at `0xffffff80082ac578` loads `kmalloc_caches + 0x48` and calls
`kmem_cache_alloc_trace` with GFP value `0x6080c0` and size `0x1c0`. KALLSYMS
identifies table base `kmalloc_caches` at `0xffffff8009b90248`; read-only
Ghidra xref confirms the code load at `0xffffff80082ac594` targets slot
`0xffffff8009b90290`. Active `kmalloc_index(0x1c0)` selects index 9, whose
`kmalloc_info` entry is `kmalloc-512`; with captured `CONFIG_NUMA` unset, the
active `kzalloc_node` wrapper lowers to the Image's non-node
`kmem_cache_alloc_trace` path. Evidence:
`irq-desc-kmalloc-sizeclass-image-source-review-20261213.md`,
`irq-desc-kmalloc-cache-slot-xrefs-20261213.txt`, and
`irq-desc-kmalloc-cache-kallsyms-lookup-20261213.txt`. No discrepancy or
patch. Runtime cache pointer/geometry, slab hit/miss and page order remain
unknown; row 845 remains Partial for remaining allocator/migration/accounting
scope. Static only; no build/test/config generation/device/boot/flash.

**2026-12-13 `kmalloc-512` cache initialization addendum (row 845):** Factory
Image table entry 9 at `0xffffff8009d31350` contains the name pointer to
`kmalloc-512` and size 512. The ordinary bank's `create_kmalloc_caches()` path
calls `create_kmalloc_cache()` → cache initializer → `__kmem_cache_create()` →
`calculate_sizes(..., -1)`. Raw instructions, pseudocode, direct Ghidra xrefs,
table bytes and Image SHA are documented in
`kmalloc-512-cache-init-image-source-review-20261213.md` and adjacent exports.
The active `slab_common.c` / `slub.c` path matches at bounded source-control
flow scope; no discrepancy or patch. The resulting runtime order still depends
on effective flags, CPU cache geometry, SLUB tunables and boot arguments, so no
page order, slab hit/miss or allocation result is asserted. Row 845 remains
Partial for the wider allocator/reclaim/migration/accounting scope. Static
only; no build/test/config generation/device/boot/flash.

**2026-12-13 `kmem_cache_init()` caller addendum (row 845):** Factory
`kmem_cache_init()` at `0xffffff8009c471c8` passes zero flags to
`create_kmalloc_caches()` at `0xffffff8009c47264`. The normal cache index-9
creator therefore receives flags 0, and the factory cache initializer's
baseline 128-byte alignment matches active arm64 `ARCH_KMALLOC_MINALIGN=128`.
Evidence: `kmem-cache-init-caller-ghidra-export-20261213.txt`, its xrefs and
KALLSYMS lookup, and the appended section of
`kmalloc-512-cache-init-image-source-review-20261213.md`. This removes effective
cache flags from the open variables; boot-time min/max order and min-object
tunables plus CPU geometry remain unknown without exact factory LK/final-FDT
command-line binding. No source patch. Row 845 remains Partial. Static only;
no build/test/config generation/device/boot/flash.

**2026-12-13 SLUB command-line input boundary (row 845):** The factory Image
embeds fallback text containing `slub_max_order=0`; its chosen callback copies
that fallback only when incoming `/chosen/bootargs` is empty. The official
embedded factory base DTB and byte-verified offline base+DTBO merge both have
nonempty bootargs, but they are not the final post-LK FDT. The required missing
fact is the ordinary factory LK-produced final `/chosen/bootargs` and whether
it supplies any SLUB tuning token; do not use candidate pstore or require the
specific #103 FDT. Evidence: `slub-cmdline-image-fdt-inputs-20261213.txt`,
`early-init-dt-scan-callbacks-review-20261202.md`, and
`boot-dtb-dtbo-provenance-review-20261203.md`. Runtime slab order stays
unknown; row 845 remains Partial. Static only; no build/test/config/device/
boot/flash.

**2026-12-13 MTU3 `phys` supplier-gate continuation (rows 58–59):** Started
from retained raw listings and parser-table/FDT evidence. One read-only,
no-analysis Ghidra 12.2 batch supplied the missing pseudocode and direct entry
xrefs for `of_link_to_suppliers()` (`0xffffff8008e74e84`) and
`device_links_check_suppliers()` (`0xffffff800887e400`); their evidence facets
and hashes are in the address index. The checked outer property/child
aggregation and pre-callback mandatory-supplier defer match active
`drivers/of/property.c:1308–1323` and `drivers/base/core.c:684–719` at bounded
scope. This ties factory MTU3 `phys=<0xcb 3 ...>` through the USB2 child to the
compatible T-PHY parent and the `really_probe()` supplier gate. The fw_devlink
conclusion remains conditional on its default-enabled `of_devlink` runtime
setting; final LK command line, actual link creation/provider bind state and
any particular historical first defer are not inferred. No source discrepancy
or patch. Report: `mtu3-phys-fwdevlink-supplier-gate-image-source-review-20261213.md`.
Rows 58–59 remain Partial for broader loading/resource/runtime state; totals
remain 40 rows / 30 bounded-closed / 8 Partial / 2 historical/non-gating.
The SHA-256/address index has 320 functions / 911 unique artifacts; independent
path/hash validation found no missing files or mismatches.
Static only; no build/test/config/device/boot/flash.

**2026-12-13 LRU-size accounting addendum (row 845):** Factory helper `FUN_ffffff80083f5cfc` at `0xffffff80083f5cfc` (51 instructions, 24 recorded entry refs) is source/behavior-mapped to `mem_cgroup_update_lru_size()` using its embedded warning strings and the `__page_cache_release()` caller arguments. Negative-delta subtraction, one-time warning/BRK, clamp-to-zero, and positive-delta addition match active `mm/memcontrol.c:1170–1193`; with captured `CONFIG_DEBUG_VM=n`, `VM_BUG_ON(1)` compiles away while `WARN_ONCE` remains. Exact KALLSYMS name and runtime counter state are not claimed. Report and raw/pseudocode/xrefs are indexed in `lru-size-accounting-image-source-review-20261213.md`. No source patch. Row 845 remains Partial for allocator slowpath/reclaim and other paths. Static only; no build/test/config/device/boot/flash.

**2026-12-13 extcon role-switch lookup addendum (USB roles row):** The authenticated merged stock FDT and the captured live stock FDT both show `/extcon_usb` `dev-conn=<0xcc>` matching `/usb0@11201000` phandle `0xcc` with `usb-role-switch`. Factory `usb_role_switch_get()` calls helper `FUN_ffffff80088905d8` at `0xffffff8008cfefc0`; its 76-instruction body (six recorded entry refs) matches active `device_connection_find_match()` at bounded scope. A matching dynamic connection whose role-class endpoint is absent propagates `-EPROBE_DEFER`; no matching list entry returns NULL, a distinct outcome. This is downstream of MTU3 probe and does not explain MTU3's earlier PHY defer. Report/raw/pseudocode/xrefs are indexed in `factory-extcon-mtu3-role-lookup-image-source-review-20261213.md`. Exact #103 final LK FDT/list membership/role-class state and errno remain unknown; no source patch. USB roles row remains Partial. Static only; no build/test/config/device/boot/flash.

**Correction/addendum, 2026-12-13 (USB roles row):** The indirect callback target is now directly confirmed in the factory Image. `usb_role_switch_get()` forms callback CFI-table address `0xffffff8009260e78` (Image offset `0x11e0e78`), whose branch targets callback body `0xffffff8008cff00c` (Image offset `0xc7f00c`). Its two-reference Ghidra export shows a `class_find_device()` call using the role class, `con->endpoint[ep]`, and comparator thunk `0xffffff8009264370`; that thunk targets `0xffffff8008cff1ac`, whose body compares the requested name against `dev->init_name` with `kobj.name` fallback. These callback and comparator bodies match active `drivers/usb/roles/class.c:90–104`, including `-EPROBE_DEFER` when the endpoint device is absent. Raw/pseudocode/xrefs, the CFI entry listings, and the batched JSON are linked in the focused report and index seed. The earlier conclusion that the active matcher branch was only source-derived is superseded. Runtime connection-list/role-class membership and exact #103 post-LK FDT remain unknown; USB roles row remains Partial. Index regenerated to 322 functions / 920 artifacts; path/hash verification found zero missing files or mismatches. No source discrepancy or patch. Static only.

**2026-12-13 T-PHY callback addendum (rows 58–59):** Filled the missing factory pseudocode and direct xrefs for `mtk_phy_xlate` at `0xffffff8008685b44` from the saved Image project. Its 189 instructions and two recorded entry refs are indexed. For the authenticated V2 factory topology, one-cell USB2 type 3 matches the instantiated child, selects V2 USB2 banks and enters USB2 property parsing; USB3 type 4 selects V2 USB3 banks and bypasses USB2 properties. Invalid args/node/type/version return `-EINVAL`. The V2 SATA branch logs incompatibility but still returns the PHY, matching active helper/caller behavior. No xlate branch returns `-EPROBE_DEFER`; that defer must occur earlier in provider lookup/owner acquisition. Full comparison and limits: `mtk-tphy-xlate-bank-mapping-image-source-review-20261211.md`. No source discrepancy or patch. Index now has 323 functions / 925 unique artifacts; path/hash verification found zero missing files or mismatches.


**2026-12-13 platform DMA-configuration addendum (rows 58–59):** The factory `platform_bus_type.dma_configure` slot at `+0x88` dispatches through CFI thunk `0xffffff80092728b4` to `platform_dma_configure()` at `0xffffff8008889f70`. The callback passes `force_dma=true` to `of_dma_configure()` before the MTU3 driver callback. On the authenticated merged factory FDT, `/usb0@11201000` is a root child and has no `dma-ranges`, `iommus`, or `memory-region`. Factory `of_dma_get_range()` therefore returns `-ENODEV`; the forced-DMA branch falls back to zero address/offset. No `dma-coherent` exists on the node or root, and the captured factory config leaves `CONFIG_OF_DMA_DEFAULT_COHERENT` unset, so `of_dma_is_coherent()` supplies false; no IOMMU specifier means no provider xlate and no IOMMU defer; the checked DMA setup returns success. These branches match active `drivers/base/platform.c`, `drivers/of/device.c`, `drivers/of/address.c` and `drivers/iommu/of_iommu.c`; no source discrepancy or patch. Report `platform-bus-dma-configure-image-source-review-20261213.md`; five-function raw/pseudocode/xref batch is in the address index. This closes only the selected pre-callback DMA edge for the authenticated merged FDT. It does not identify a different LK-final FDT or any boot's runtime state. Rows 58–59 remain Partial for other probe, supplier and resource edges; checklist totals remain 40 rows / 30 bounded-closed / 8 Partial / 2 historical/non-gating. Static only; no build/test/config/device/boot/flash.


**2026-12-13 MTU3 IRQ lookup addendum (rows 58 and 869):** Filled the missing factory pseudocode and direct-xref facets for `platform_get_irq()` (`0xffffff8008888d7c`, 57 instructions, 50 recorded refs) and `of_irq_get()` (`0xffffff8008e793d4`, 46 instructions, 9 recorded refs) in one saved-project read-only Ghidra batch. MTU3 calls IRQ index 0 at `0xffffff8008ca6820`; the authenticated FDT supplies named tuple `<0 0x80 4>` and inherited GICv3 parent, translating to hardware INTID 160, level-high. The Image tries wired then any domain and returns `-EPROBE_DEFER` if no domain is found, matching active `drivers/base/platform.c:89–131` and `drivers/of/irq.c:287–407`. Report `mtu3-platform-get-irq-chain-image-source-review-20261213.md`; batch JSON and split raw/pseudocode/xrefs are indexed. No source discrepancy or patch. Runtime virq, descriptor allocation, IRQ request and delivery remain outside the static claim. Rows 58 and 869 remain Partial for broader probe and allocation paths; totals remain 40 / 30 / 8 / 2. Static only.


**2026-12-13 MTU3 gadget-init DMA-mask addendum (row 58):** The previously missing factory pseudocode and direct entry xrefs for `ssusb_gadget_init` (`0xffffff8008ca67dc`, 567 instructions, three recorded refs) are now exported from the saved project read-only/no-analysis. Its expanded body reads `U3D_MISC_CTRL` at MAC offset `0xc84`; bit 31 selects the 36-bit DMA-mask attempt (`0xfffffffff`), with fallback to 32-bit (`0xffffffff`) if it fails. If the capability bit is clear, the no-36-bit path retains the already configured 32-bit DMA mask. This matches active `mtu3_core.c:850–868`, `mtu3_hw_regs.h:90,227–228`, and the earlier factory `of_dma_configure` fallback branch. The runtime register bit is unknown; no taken-branch claim. Full export and details: `ssusb-gadget-init-source-review-20261202.md`; all facets now indexed. This closes only the DMA-mask parity slice. MTU3 startup row 58 remains Partial for remaining helper/CFI/resource and broader startup closure; totals remain 40 / 30 / 8 / 2. No source discrepancy or patch. Static only.

**2026-12-13 MTU3 QMU allocation caller addendum (row 58):** The newly exported `ssusb_gadget_init` pseudocode shows its inlined endpoint/FIFO allocation path calling factory `mtu3_qmu_init` at `0xffffff8008cac91c`. On helper failure it frees the endpoint array, returns `-ENOMEM`, and exits hardware init before DMA-mask and IRQ setup; endpoint-array allocation failure also returns `-ENOMEM`. This matches active `mtu3_core.c:505–550,810–837` and the previously checked `mtu3_qmu_init()` implementation in `mtu3_qmu.c:595–609`. The selected error/unwind branch is now source-mapped; runtime allocation outcome remains unknown. See `ssusb-gadget-init-source-review-20261202.md` and `mtu3-qmu-init-source-review-20261202.md`. Row 58 remains Partial for other probe/start/OTG edges. Static only; no source patch.


**2026-12-13 MTU3 QMU helper direct export (row 58):** Saved only the missing Ghidra pseudocode and direct xrefs for factory `mtu3_qmu_init()` at `0xffffff8008cac91c` (raw listing already existed): its 19-instruction body makes `QMU_GPD` DMA pool size `0x900`, alignment `0x10`, boundary 0, stores at `mtu+0x90`, and returns `-ENOMEM` on allocation failure. Two refs are recorded, including the direct `ssusb_gadget_init` call at `0xffffff8008ca6c1c`. Active `mtu3_qmu.c:595–609` matches; the caller frees endpoint memory and exits before later setup on error. Report `mtu3-qmu-init-source-review-20261202.md`; helper JSON/raw/pseudocode/xrefs are indexed. Runtime allocation outcome remains unknown; row 58 remains Partial. No source discrepancy or patch. Static only.


**2026-12-13 QMU pool-create helper addendum (row 58):** The QMU helper's previously unnamed Image callee is now function-exported as `FUN_ffffff80083ec038`, source-mapped to `dma_pool_create()` at active `mm/dmapool.c:131–212`. It receives `QMU_GPD`, `mtu->dev`, size `0x900`, alignment `0x10`, boundary 0; initializes metadata and per-device pool/sysfs registration, but does not allocate a DMA backing page yet. NULL can arise from metadata allocation or first-pool sysfs-file creation and maps to the caller's `-ENOMEM` unwind. Report `mtu3-qmu-dma-pool-create-image-source-review-20261213.md`; 116-instruction pseudocode/raw/xref export is indexed. Runtime outcomes remain unknown. Row 58 remains Partial for later `dma_pool_alloc` and remaining MTU3 startup paths. Static only; no source patch.

**2026-12-13 QMU coherent-memory branch addendum (row 58):** Factory `dma_pool_alloc()` calls `FUN_ffffff80082c4b04` at `0xffffff80083ec520` before the `dma_map_ops->alloc` fallback. Its 61-instruction body (36 recorded entry refs) maps by argument contract and bitmap/lock behavior to `dma_alloc_from_dev_coherent()`; null `dev->dma_mem` returns 0 to continue generic allocation, while an exclusive declared pool can suppress that fallback on allocation failure. Active `kernel/dma/coherent.c:163–225` and `include/linux/dma-mapping.h:522–545` match. The authenticated USB FDT lacks `memory-region`, so the standard OF reserved-memory route supplies no per-device pool declaration; runtime `dev->dma_mem` and non-DT writers are not proven. Report `dma-pool-coherent-backend-image-source-review-20261213.md`; JSON, raw, pseudocode, xrefs indexed. The following DMA ops backend remains open; row 58 remains Partial. No source discrepancy or patch. Static only.

**2026-12-13 QMU ARM64 atomic-DMA branch addendum (row 58):** Factory `arm64_swiotlb_dma_ops` table `0xffffff8009a073b0` slot `+0` points through CFI thunk `0xffffff800925ab20` to KALLSYMS `__dma_alloc` at `0xffffff8008220344`. Because the saved Ghidra project has no function object at that KALLSYMS entry, only the bounded raw body `0xffffff8008220344..0xffffff80082207a0` and entry xrefs were exported; pseudocode remains unavailable. For the reviewed QMU `0x1000` request (`GFP_ATOMIC|__GFP_ZERO`) and FDT-derived `coherent=false`, the Image enters the nonblocking atomic-pool branch and calls `gen_pool_alloc()`. Factory `atomic_pool_init()` at `0xffffff8009c2f9dc` (121 instructions, three refs) matches active `arch/arm64/mm/dma-mapping.c:405–463`, including CMA-or-DMA32 backing pages, gen_pool/remap setup and error unwind. Pool init success, effective `coherent_pool=` size override, CMA route, remaining capacity at probe and actual allocation remain unknown. Report `mtu3-qmu-arm64-atomic-dma-pool-image-review-20261213.md`; raw/pseudocode/xrefs/table/KALLSYMS artifacts indexed. No source mismatch or patch. Row 58 remains Partial. Static only.
**2026-12-13 CMA input refinement (row 58):** For the 2026-11-25 capture, same-run post-LK FDT SHA-256 `335c89b66fe697eb462b7c58dfcea316b11b6e3667039b6c160d568c4c61c231` and official package base+DTBO FDT SHA-256 `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5` have no `linux,cma-default` or `cma=`; post-LK FDT has no `coherent_pool=`. Captured autoconf SHA-256 `905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb` enables CMA/DMA_CMA with 16-MiB sizing, but is not cryptographically bound to Image. Thus Image default reserve requests 16 MiB for these captured inputs. If a default CMA area exists, atomic pool requests 64 pages/order 6 (256 KiB); absent a default area it tries DMA32, while failure from an existing CMA area returns `-ENOMEM` without DMA32 retry. Reserve/activation success and actual pages remain unknown. See `mtu3-qmu-arm64-atomic-dma-pool-image-review-20261213.md`, `dma-cma-arm64-fixup-review-20261202.md`, `cma-declare-contiguous-review-20261202.md`, and `cma-activate-area-review-20261202.md`. No source patch; row remains Partial.
**2026-12-13 CMA/atomic-pool initcall order (row 58):** Factory descriptor inventory places `cma_init_reserved_areas` at level 1 (`0x01cb8090`) and `arm64_dma_init` at level 3 (`0x01cb8288`); factory `arm64_dma_init` calls `atomic_pool_init()`. Active source registration matches (`core_initcall` in `mm/cma.c`, `arch_initcall` in `arch/arm64/mm/dma-mapping.c`). This confirms ordering of CMA activation before atomic-pool initialization, not success of either operation. Report `mtu3-qmu-arm64-atomic-dma-pool-image-review-20261213.md`; descriptor inventory is indexed. Row 58 remains Partial.
**2026-12-13 `__dma_alloc` attribute-path correction (row 58):** Full factory raw range `0xffffff8008220344..0xffffff80082207a0` revealed active-source omissions outside the selected QMU `attrs=0` path: coherent override bits 15/16, strongly-ordered bit 10, and no-kernel-mapping bit 4 with sentinel `0x2222`, PTE alias clearing/restoration and TLB maintenance. The active `arch/arm64/mm/dma-mapping.c` now includes the confirmed branches and helpers. Report `mtu3-qmu-arm64-atomic-dma-pool-image-review-20261213.md` records Image/raw/xref/table hashes, addresses, branch ranges, donor corroboration, and limitations. No build/test was run. Broader ops/helper parity remains open; row 58 remains Partial.
**2026-12-13 `__dma_free` paired branch correction (row 58):** The paired factory callback at `0xffffff80082207a4` was raw-exported through the next KALLSYMS symbol boundary, with entry refs. It confirms force-coherency attrs, atomic-pool free early-return, NO_KERNEL_MAPPING sentinel handling, `vunmap` suppression and bitmask `0x410` PTE alias restoration before `swiotlb_free()`. The active reconstruction omitted these cases; they are now restored in `arch/arm64/mm/dma-mapping.c`. Report `mtu3-qmu-arm64-atomic-dma-pool-image-review-20261213.md` includes export hashes and exact branch range. Bounded static parity only; row 58 remains Partial.

**2026-12-13 `of_devlink` default and captured bootargs (MTU3 probe and OF population rows):** The saved Ghidra project was queried read-only/no-analysis for the missing initialized-data facet only: `of_devlink` at Image offset `0x1e9c1e0` / Ghidra VA `0xffffff8009f1c1e0` contains byte `1`; its read site is `of_fwnode_add_links()` at `0xffffff8008e74e30`. Active `drivers/of/property.c:1327–1339` has the same `true` default and `core_param` override. The official base+DTBO and same-run post-LK 2026-11-25 FDT bootargs contain no `of_devlink` token; captured stock autoconf enables bootloader command line and does not force/extend the built-in string, but is not cryptographically bound to the Image. This supports the enabled Image-default branch for those captured inputs, not a runtime parameter observation or proof of link/provider creation. Report and Ghidra export: `of-devlink-default-captured-bootargs-image-review-20261213.md`; `mtu3-vbus-normal-get-image-source-review-20261213.md`, `of-devlink-control-data-ghidra-20261213.txt`. No discrepancy/patch. MTU3/OF-population rows remain Partial for other static probe/resource/population edges; checklist disposition remains 40 rows / 30 bounded-closed / 8 Partial / 2 historical/non-gating. Static only.

**2026-12-13 MTU3 OTG `vbus` normal-get edge (row 58):** Factory `mtu3_probe` at `0xffffff8008ca33a4` passes the device and exact `"vbus"` string to `devm_regulator_get`; authenticated stock FDT selects `dr_mode="otg"` and has no `vbus-supply`. The shared Image `_regulator_get()` branch and active `NORMAL_GET` source match: only `-ENODEV` reaches dummy fallback under full constraints; other lookup errors propagate. This bounds what the absent property means, but does not establish a dummy result or exclude a matching runtime supply alias/map. Exact call/source/FDT evidence and needed remaining facts: `mtu3-vbus-normal-get-image-source-review-20261213.md`. Row 58 remains Partial; no source patch. Static only.

**2026-12-13 factory `vbus` supply-alias call graph (row 58):** Saved-project Ghidra direct refs for `regulator_register_supply_alias` and `regulator_bulk_register_supply_alias` identify their wrappers and the single bulk callsite in `mfd_add_device`; that helper creates MFD cell children. The captured MTU3 node is root-level and OF-populated, so this MFD path does not establish a `11201000.usb0/vbus` alias. Exported callers/body SHA, KALLSYMS names, source joins, and limits: `regulator-vbus-supply-alias-image-source-review-20261213.md`. The separate regulator map/name fallback and runtime provider state remain open; row 58 remains Partial. Static only.
**2026-12-13 MTU3 `vbus` map/name fallback addendum (row 58):** Ghidra direct refs to the exact factory `"vbus"` string at `0xffffff8009797f70` are only parameter uses from MTU3 (`0xffffff8008ca339c`), XHCI and MTK extcon probe; no static provider/map data ref appears. Captured FDT has no `vbus-supply` or `regulator-name="vbus"`. Factory regulator registration caller inventory plus the bounded MFD alias path supports an exhausted lookup (`-ENODEV`) for these captured inputs, then the normal-get dummy branch if full constraints and dummy registration hold. Indirect/dynamically constructed maps/aliases, dummy registration outcome and final runtime FDT remain unknown. Evidence: `mtu3-vbus-map-name-fallback-image-fdt-review-20261213.md`. Row 58 remains Partial. Static only.

**2026-12-13 MTU3 compatible-node lookup addendum (row 66):** The exact Image calls in `mtu3_regs_init()` at `0xffffff8008ca5c18` and `0xffffff8008ca5c2c` resolve via validated factory KALLSYMS to `of_find_compatible_node()` at `0xffffff8008e70524`, not merely an inferred OF-compatible ABI. Arguments are NULL/NULL plus `mediatek,MT6893`, with `mediatek,MT6853` fallback only after NULL. Active `drivers/of/base.c:1010–1025` agrees with the observed caller contract; helper body binary/source parity remains open. See `mtu3-of-compatible-lookup-symbol-image-source-review-20261213.md` and the saved symbol lookup. Row 66 stays Partial; the three custom MAC register identities and broader startup parity remain open. No source patch. Static only.

**2026-12-13 factory `device_node` layout correction (rows 66/67):** The newly exported factory `of_find_compatible_node` body (Image VA `0xffffff8008e70524`, 50 instructions, 169 recorded incoming refs) reads `parent/child/sibling` at `+0x68/+0x70/+0x78`. Independent saved Image reports establish `properties+0x58`, embedded `kobj+0x80`, flags `+0xe0`, and `sizeof(device_node)=0xf0`. Active `include/linux/of.h` previously placed these fields 0x20 bytes early. Added four `ANDROID_KABI_RESERVE` qwords immediately after embedded `fwnode`; resulting source offsets match all Image anchors. Source SHA-256 `39b5782d3581064e7de3d211e5d7ee2c79e1c10340b6c5f6653068ce4107a446`. Full report `device-node-fwnode-gap-image-source-review-20261213.md`; Ghidra export with raw/pseudocode/xrefs `of-find-compatible-node-ghidra-readonly-export-20261213.txt`, SHA-256 `01a0ffdaf3e95bbc4831892cc91aedef9005a2a5a0b3959d8f11e3dcf5bacc06`. Four reserve names are the reconstruction choice; original vendor member names/semantics are unknown. This closes only the reviewed layout/caller slice; OF and MTU3 rows remain Partial. No build/test/config/device/boot/flash.

**2026-12-13 `of_find_compatible_node()` body comparison (row 66):** Compared the retained raw/pseudocode at exact factory KALLSYMS VA `0xffffff8008e70524` against active `drivers/of/base.c`. Root selection, DFS successor traversal through child/parent/sibling, `_raw_spin_lock_irqsave`/unlock around the scan, compatibility matcher arguments/polarity, and returned node match source. The child/parent/sibling offsets agree with the corrected factory-backed `device_node` layout. Report `of-find-compatible-node-image-source-review-20261213.md`; export hash and Image SHA are recorded there and in the evidence index. No new source patch. The three custom MAC register identities and broader MTU3 startup/resource parity remain open; rows 66/67 remain Partial. Overall checklist remains 40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating. Static only; no build/test/config/device/boot/flash.

**2026-12-13 MTU3 compatible-lookup branch correction (row 66):** The saved hot listing ended at `0xc25e90` and omitted the cold target from `cbz x0` at `0xc25c30`. A bounded raw range through the exact next KALLSYMS symbol `mtu3_stop` confirms that both the matched and no-match paths join at `0xc25c48`; the no-match block first sets `+0x1610[9:8]` and `+0x30/+0x34[20]`. The active reconstruction previously skipped the shared `+0x1410[2]`, `+0x2414[10]`, `+0x1570[0]` tail on no-match. Moved those three writes outside the `else`; report `mtu3-regs-init-compatible-cold-branch-image-source-review-20261213.md` records Image/source/FDT hashes and branch proof. The authenticated package FDT lacks both searched compatible strings, so it selects no-match plus shared tail as a static input fact; final LK edits/runtime are not inferred. No build. Row 66 remains Partial for broader start/probe closure; overall totals remain 40 / 30 / 8 / 2.

**2026-12-13 MTU3 IRQ-request failure unwind (row 58):** Reused the retained raw listing and pseudocode for `ssusb_gadget_init` (`0xffffff8008ca67dc`, Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`). A nonzero `devm_request_irq()` result at `0xffffff8008ca6cc4` joins the cleanup block at `0xffffff8008ca6d6c`: device disable, QMU/endpoint free, parent `ssusb->u3d = NULL`, failure log, and original errno return. This matches the active `irq_err` fallthrough in `drivers/usb/mtu3/mtu3_core.c`; wakeup is not disabled on this branch because it is enabled only after a successful IRQ request. Focused addendum: `ssusb-gadget-init-source-review-20261202.md`. No discrepancy/patch and no runtime IRQ failure claimed. This closes only the selected unwind edge; row 58 remains Partial and totals remain 40 / 30 / 8 / 2. Static only.

**2026-12-13 factory `mtu3_stop()` Image/source comparison (row 66):** Using the saved Ghidra project in read-only/no-analysis mode, exported the exact KALLSYMS function at `0xffffff8008ca5f40` (60 raw instructions, pseudocode, four recorded entry refs; export SHA-256 `644ae35f7ffc2318548fcc872680e7f340815b172606ae5977f91ef9103bda1c`). The ordered interrupt-disable/status-clear writes, conditional `mtu3_dev_on_off(mtu, 0)` when packed bit 4 (`softconnect`) is set, packed bit 0 clear (`is_active`), and IPPC `+0x8` bit 0 set (`SSUSB_IP_DEV_PDN`) match active `mtu3_core.c:155–178,298–310` and the register definitions. In `ssusb_gadget_init`, its caller at `0xffffff8008ca6eb4` follows successful gadget setup on the `dr_mode == OTG` branch; the authenticated factory DT specifies `otg`. No source patch. The focused report is `mtu3-stop-image-source-review-20261213.md`; the new function and export facets are in `image-export-index.json` (340 functions / 1004 artifact paths, no completeness claim beyond explicit seeds). This closes only the `mtu3_stop()` slice; row 66 remains Partial and checklist totals remain 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.

**2026-12-13 MTU3 runtime-PM async-idle addendum (row 66):** The exact factory `rpm_resume()` body calls `rpm_idle(dev, RPM_ASYNC)` at `0xffffff8008894fdc` only after a nonnegative result. Exact factory `rpm_idle` at `0xffffff800889439c` has a saved raw/pseudocode/xref export and matches active `runtime.c:236–261,375–432`: suspend-eligibility and active/request gates precede `RPM_REQ_IDLE` plus conditional workqueue enqueue. The preceding MTU3 `pm_runtime_get_sync()` increments usage count; a positive count suppresses this idle path, but the count/state and whether work was queued are unknown. Report `mtu3-rpm-idle-after-resume-image-source-review-20261213.md`; export and KALLSYMS/QoS lookup artifacts are indexed. Row 66 remains Partial for broader probe/start closure; overall tally remains 40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating. No source discrepancy or patch. Static only; no build/test/config/device/boot/flash.


**2026-12-13 MTU3 async autosuspend fallback addendum (row 66):** The exact factory `rpm_idle()` call at `0xffffff800889461c` resolves to `rpm_suspend()` at `0xffffff8008893a90`; MTU3 caller flags form `RPM_ASYNC|RPM_AUTO` (9). The saved factory body matches active `runtime.c:491–617` at bounded scope for eligibility/status gates, autosuspend timer handling, pending-request cancellation, no-callback state update and asynchronous autosuspend-request enqueue. This route remains conditional on runtime-PM gates/state; no timer or workqueue outcome is claimed. Evidence: `mtu3-rpm-idle-suspend-fallback-image-source-review-20261213.md`, with raw/pseudocode/xrefs and KALLSYMS identity in the address index. Row 66 remains Partial; checklist totals remain 40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating. No source discrepancy or patch. Static only; no build/test/config/device/boot/flash.


2026-12-13 MTU3 async-suspend flag addendum (row 66): After pm_runtime_get_sync(), the factory Image tests packed PM flag bit 3 (is_prepared) and sets bit 1 (async_suspend) only when bit 3 is clear, then calls the first regulator_enable(vusb33). This matches inline device_enable_async_suspend() and active dev_pm_info declarations (include/linux/device.h:1179–1183, include/linux/pm.h:585–595). Report mtu3-async-suspend-flag-image-source-review-20261213.md; actual is_prepared state remains unknown. Row 66 stays Partial; totals remain 40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating. No discrepancy or patch. Static only.

**2026-12-13 MTU3 endpoint record layout addendum (row 66):** Retained factory Image field accesses from `mtu3_config_ep` (`0xffffff8008ca6030`), `mtu3_deconfig_ep` (`0xffffff8008ca6518`), and GPD ring alloc/free (`0xffffff8008cab200` / `0xffffff8008cab254`) anchor `struct mtu3_ep` fields at `+0x60..+0xd5`; the Image allocation stride is `0xd8`. Manual source layout for AArch64 LP64 with captured stock `CONFIG_ARCH_DMA_ADDR_T_64BIT=y` derives the same `sizeof(struct mtu3_ep)==0xd8`, with nested ring at `+0x98`. Report `mtu3-endpoint-field-layout-image-source-review-20261213.md` includes raw listing/source/config hashes and limits. Config is not cryptographically bound to Image; no compiler-emitted layout evidence. No source discrepancy or patch. Row 66 remains Partial; totals remain 40 / 30 / 8 / 2. Static only.

**2026-12-13 MTU3 endpoint initialization helper addendum (row 66):** Saved-project Ghidra `-readOnly -noanalysis` export for the two-call target at `0xffffff8008caa254` yielded 96 instructions, pseudocode and three recorded entry refs. Its args/branches/field writes match active `init_hw_ep()` at `mtu3_gadget.c:682–722`: EP0/non-EP0 packet limits, name and operation pointers, list initialization, gadget EP0/list registration, type and direction caps. `CONFIG_DEBUG_LIST=y` in captured config is consistent with Image's `__list_add_valid()` path; no runtime validation outcome is asserted. Report and export: `mtu3-init-hw-ep-image-source-review-20261213.md` and `mtu3-init-hw-ep-image-evidence-20261213.json`; both functions are indexed. No source patch. Row 66 remains Partial; totals remain 40 / 30 / 8 / 2. Static only.

**2026-12-13 USB endpoint maxpacket helper addendum (row 66):** Factory KALLSYMS decoded from the hashed Image resolves `0xffffff8008cda068` exactly to `usb_ep_set_maxpacket_limit`. Saved-project read-only/no-analysis export: 69 instructions, pseudocode, five recorded refs. Image stores one value to adjacent 16-bit endpoint fields at `ep+0x2e` before the tracepoint gate; active `drivers/usb/gadget/udc/core.c:62–69` sets `maxpacket_limit` and `maxpacket` from the same argument then calls the tracepoint. MTU3 caller arguments are 512 (EP0) / 1024 (nonzero endpoint). Focused report, KALLSYMS lookup and Ghidra export are indexed. No source discrepancy or patch. Runtime tracepoint state/list and full `usb_ep` layout remain open; row 66 Partial, totals 40 / 30 / 8 / 2. Static only.

**2026-12-13 MTU3 wakeup setup after IRQ request (row 66):** Factory KALLSYMS resolves `device_init_wakeup` at `0xffffff800889d688`; the one-function saved-project export has 60 instructions, pseudocode and 24 recorded refs. In `ssusb_gadget_init`, `device_init_wakeup(dev, true)` follows successful managed IRQ registration and precedes gadget setup; if setup fails, `device_init_wakeup(dev, false)` precedes hardware cleanup. Both returns are ignored. The Image true/false control flow matches active `drivers/base/power/wakeup.c:452–466`; no source discrepancy/patch. Focused report, KALLSYMS lookups and evidence are indexed. Runtime PM flags/list, sysfs and wakeup-source outcomes remain unknown. Row 66 stays Partial; totals unchanged at 40 / 30 / 8 / 2. Static only.

**Correction, 2026-12-13 (rows 65 and 66):** The prior no-discrepancy statement covered the `device_init_wakeup()` wrapper only. Exact Image bodies for `device_wakeup_enable`, `wakeup_source_register/create/add/destroy/unregister`, and `wakeup_source_sysfs_add` exposed missing factory behavior: wakeup-source IDA allocation/free, `id` and `dev` fields, conditional per-source sysfs creation/removal, and passing `dev` into registration. The active reconstruction now restores these semantics in `drivers/base/power/wakeup.c` and `include/linux/pm_wakeup.h`; factory offsets support `id +0x08`, list `+0x10`, lock `+0x20`, timer `+0x30`, sysfs device `+0xc0`, active state `+0xc8`, allocation size `0xd0`. Evidence and source hashes: `mtu3-device-init-wakeup-image-source-review-20261213.md`; seven functions are indexed with their Ghidra/KALLSYMS artifacts. This supersedes the earlier no-patch statement for the delegated helper chain. It closes only this bounded source slice: rows 65/66 remain Partial and totals remain 40 / 30 / 8 / 2. Runtime path flags and sysfs/IDA outcomes are unknown. Static only; no build/test/config/device/boot/flash.


**2026-12-13 `device_add()` kobject-add failure unwind (row 65):** Reused indexed factory `device_add()` raw/pseudocode/xrefs (Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; entry `0xffffff800887fad0`). The call at `0xffffff800887fcb0` passes `(kobj, parent, NULL)` to exact `kobject_add` VA `0xffffff800922c60c`; nonzero return at `0xffffff800887fcb4` goes to glue-dir-if-applicable cleanup, then parent/private/device reference cleanup while preserving errno. This branch skips `KOBJ_REMOVE` and `kobject_del()` because registration failed. It matches active `drivers/base/core.c:2563–2574,2659–2667`; MTU3 OF selects the classless platform parent. Report: `device-add-kobject-add-error-unwind-image-source-review-20261213.md`; no new Ghidra export, source patch, build or test. Row 65 remains Partial for other unwind/nested sysfs paths; tally remains 40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating. Static only.

**2026-12-13 MTU3 OTG gadget-init caller failure edge (row 66):** Reused factory `mtu3_probe` raw listing and pseudocode (Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; probe VA `0xffffff8008ca2b8c`; gadget-init VA `0xffffff8008ca67dc`). At call VA `0xffffff8008ca30d4`, nonzero return branches through the `failed to initialize gadget` log to common `ssusb_rscs_exit()` and runtime-PM put/disable cleanup; caller does not invoke `ssusb_gadget_exit()` on this edge. Authenticated merged factory FDT selects `dr_mode="otg"`. This matches active `mtu3_plat.c:539–544,566–576`; gadget-init internal unwind is separately reviewed. Report `mtu3-probe-gadget-init-error-image-source-review-20261213.md`; raw/pseudocode/xref facets already existed, so no Ghidra query or source patch was needed. No runtime failure is inferred. Row 66 remains Partial; tally remains 40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating. Static only.

**2026-12-13 `device_add()` initial uevent-file failure unwind (row 65):** Reused factory `device_add()` instruction/pseudocode export (Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; entry `0xffffff800887fad0`). The `sysfs_create_file_ns(dev, dev_attr_uevent, NULL)` call at `0xffffff800887fd3c` branches on nonzero at `0xffffff800887fd44` to the `KOBJ_REMOVE` CFI call, `kobject_del()` and common reference/private cleanup. It skips `device_remove_file(uevent)`, which belongs to the later symlink-failure label after the file was successfully created. Matches active `drivers/base/core.c:2577–2579,2648–2667`; report `device-add-uevent-file-error-unwind-image-source-review-20261213.md`. No new Ghidra export or source patch; no runtime sysfs failure claimed. Row 65 remains Partial; tally remains 40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating. Static only.

**2026-12-13 MTU3 successful-probe DP work initialization (row 66):** Reused factory `mtu3_probe` listing/pseudocode (Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; function VA `0xffffff8008ca2b8c`). The common success block at `0xffffff8008ca3358` stores `WORK_DATA_INIT`, self-linked list pointers, and the callback CFI target at `ssusb+0x168..0x187`, then returns success. On the authenticated factory `dr_mode="otg"` route this follows successful gadget, host and OTG-switch initialization. The inline stores match active `INIT_WORK()` at `mtu3_plat.c:562–564`, `struct ssusb_mtk::dp_work` at `mtu3.h:301`, and `workqueue.h:103–115,235–255`; work layout and the later D+ pull-up worker have separate reviews. Report `mtu3-probe-dp-work-init-image-source-review-20261213.md`, added to the `mtu3_probe` index seed. No Ghidra export, discrepancy, patch, or runtime work execution claimed. Row 66 stays Partial; tally remains 40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating. Static only.

**2026-12-13 PSI memstall wrappers (row 942):** Reused factory `psi_memstall_enter` (`0xffffff8008299350`) and `psi_memstall_leave` (`0xffffff80082993dc`) raw instructions/pseudocode/xrefs from the hashed Image export. Their enabled/nested gates, `PF_MEMSTALL` save/set/clear, IRQ-protected runqueue lock, and `psi_task_change(..., TSK_MEMSTALL, ...)` order match the BL8000 donor helper bodies at `kernel/sched/psi.c:816–867` at bounded semantic scope; donor code is not treated as factory authority outside this checked slice. The direct-reclaim caller already matches the Image bracket. Added just these two verified function bodies to active `kernel/sched/psi.c` (SHA-256 `d3f6dd4b53f2013f8982bd712e062b3994c47d5ca99ccb16bf3e96f3bab54e85`); the file is deliberately not yet wired into Kbuild because `psi_disabled`, `psi_task_change()`, the rest of the core and Image-specific `psi_period` marker semantics remain unrecovered. Report `psi-memstall-bracket-helper-image-source-review-20261213.md`; no new Ghidra query. Row 942 remains Partial; checklist tally remains 40 / 30 bounded-closed / 8 Partial / 2 historical/non-gating. Static only.

**2026-12-13 PSI task-state field correction (row 942):** Factory `psi_task_change()` at `0xffffff8008298d40` reads and updates a 32-bit state value at `task+0x8d8` (`psi-task-change-stock-export-20261212.txt`, export SHA-256 `89648c67edbbfb5beeefac4cc483df37ea8f30b4f32ba43c54790390a107f537`; factory Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`). Active config selects `CONFIG_PSI=y` but `task_struct` lacked `psi_flags`; added `unsigned int psi_flags` under that guard after `ioac`, matching the corresponding location in the available BL8000 4.19 tree. This restores a required source member but does not prove the reconstructed compiled offset equals `0x8d8`; full task layout remains open. Report `psi-task-flags-image-source-correction-20261213.md`. Row 942 remains Partial; totals unchanged at 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.

**2026-12-13 PSI per-CPU group layout (row 942):** The same factory `psi_task_change()` export directly accesses `psi_group_cpu` fields at `seq +0x00`, three counters `+0x04..+0x0c`, `state_mask +0x10`, six time buckets `+0x14..+0x28`, and aligned `state_start +0x30`. Active `psi_types.h` declaration plus `seqcount_t` definition derives the same offsets for the declared enum sizes; no source patch. This is source-layout arithmetic, not compiler/DWARF proof, and does not close `psi_group` layout or runtime behavior. Report `psi-group-cpu-layout-image-review-20261213.md`; row 942 remains Partial and totals unchanged at 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.

**2026-12-13 PSI average-work offset correction (row 942):** Cross-reading factory `group_init()` and `psi_task_change()` shows `psi_group+0x60` is the `avgs_work` base: `group_init()` writes the `work_struct.data` sentinel there, initializes the list/callback fields at `+0x68..+0x78`, and initializes the delayed timer at `+0x90`; `psi_task_change()` checks pending state and queues that same delayed-work object at `+0x60`. Corrected the earlier `psi-cgroup-structure-image-review-20261212.md` interpretation that called `+0x60` an enabled marker and `+0x90` the work-item base. The Image's call passes CPU 8 (`WORK_CPU_UNBOUND` for captured `NR_CPUS=8`), `system_wq` global `0xffffff8009d731d0`, work `group+0x60`, and 501 jiffies (`0x1f5`, `2*HZ+1` for captured `HZ=250`). This agrees with active `psi_group.avgs_work` ordering and `schedule_delayed_work`/workqueue API at this call edge; runtime pending/wake/queue outcome remains unknown. Report `psi-average-workqueue-image-source-correction-20261213.md`; no source patch. Row 942 remains Partial; totals unchanged at 40 / 30 / 8 / 2. Static only.

**2026-12-13 PSI polling work helper recovery (row 942):** Reused the saved `psi_task_change` Image listing/pseudocode. The state-mask intersection with `psi_group.poll_states +0x264` gates cmpxchg `group+0x1b0` (target `0xffffff800864eb84`); on successful 0→1, the Image uses RCU to read `poll_kworker +0x1b8`, queues `poll_work +0x1c0` on non-NULL worker with delay 1 via `kthread_queue_delayed_work` (`0xffffff8008258bac`), or resets the scheduled flag if NULL. Added this bounded helper to active `kernel/sched/psi.c`; the caller-side gate remains pending with `psi_task_change()`. Report `psi-poll-work-scheduling-image-source-review-20261213.md`; no new Ghidra export. PSI remains Partial; totals unchanged at 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.

**2026-12-14 PSI polling worker recovery (row 942 remains Partial):** Recovered
`psi_poll_work()` at factory Image VA `0xffffff8008299e90` from saved raw
instructions and xrefs (the saved Ghidra database has no Function object or
pseudocode there). Confirmed collection of `PSI_POLL` deltas, changed-state
gate, trigger-window initialization and ten-period extension, expiry branch,
threshold/window/rate-limit event logic, event cmpxchg+wakeup, polling flag,
RCU worker lookup and delayed queue with converted deadline plus one jiffy.
Restored those paths and source-level window helpers in active `kernel/sched/psi.c`;
helper names/boundaries follow BL8000 4.19 comparison source while Image
instructions establish the behavior. Report
`psi-poll-work-image-source-recovery-20261214.md`; raw range SHA-256
`0dd896cc7376e28c68090ece02b4f0c3de56c02dcef05a9c3fcc31de292f3829`; active
psi.c SHA-256 `4b30f08cbdba431bf6aac4e5aedcf797d473ffb80656f62ddc38341af72b46ea`.
Checklist tally remains 40 / 30 bounded-closed / 8 Partial / 2 historical or
non-gating. Static only; no build/test/config/device/boot/flash.

**2026-12-14 PSI trigger destruction recovery (row 942 remains Partial):**
Restored `psi_trigger_destroy(struct kref *)` from the saved factory Ghidra
JSON for `0xffffff800829a180` (86 instructions, pseudocode, six incoming refs).
The source now preserves the disabled gate, wait-queue wake, locked unlink and
per-state counters, minimum-period recompute, final-worker detach, RCU grace
period, delayed-work cancellation and worker free. Report
`psi-trigger-destroy-image-source-recovery-20261214.md`; JSON evidence was
added to the address-keyed index. PSI interface/caller/Kbuild closure remains
open; checklist tally unchanged. Static only; no build/test/config/device/
boot/flash.

**2026-12-13 PSI record-times source recovery (row 942):** Factory `psi_task_change()` and `psi_memstall_tick()` both call `sched_clock()` before advancing per-CPU `state_start`; the donor `record_times()` instead uses `cpu_clock(cpu)`. Added `record_times(groupc, memstall_tick)` to active `kernel/sched/psi.c` using the factory clock source, Image-matched state-bucket accounting, and a one-jiffy memstall FULL sample (`4,000,000 ns` at captured HZ=250). Report `psi-record-times-image-source-review-20261213.md`, indexed under both factory functions. The helper is not yet connected to restored group/tick code; no Kbuild or test/build. Row 942 remains Partial; totals unchanged at 40 / 30 / 8 / 2. Static only.

**2026-12-13 PSI per-group task transition (row 942):** The inline Image body in `psi_task_change()` applies clear-counter decrements with the one-time `psi_bug` underflow diagnostic, then set-counter increments, recomputes all six state bits from the three counters, stores `state_mask`, and brackets the update with the per-CPU seqcount. Restored `test_state()` and `psi_group_change()` using the already recovered factory `sched_clock()`-based `record_times()`. Factory helper logic is inlined in this function; no separate binary symbol is asserted. Report `psi-group-change-image-source-review-20261213.md`; active `psi.c` SHA-256 `0d4d32f8475bdd5e793c5c6a6bcaf3aa0e81695e9e1adf1591793ed1daa6d6a8`. Caller integration/iteration remain open; no Kbuild/build/test. Row 942 remains Partial; totals unchanged. Static only.

**2026-12-13 PSI group iteration recovery (row 942):** Factory `psi_task_change()` walks task `cgroups` → css_set default cgroup, follows parents while excluding the hierarchy root, processes each embedded `cgroup.psi` group, then processes global `psi_system` once. Factory offsets are task `+0x910`, `dfl_cgrp +0x48`, cgroup parent `+0x108`, PSI group `+0x388`; global `psi_system` is `0xffffff8009dc1900`. Restored `iterate_groups()` and global storage in active `kernel/sched/psi.c`; restored missing `cgroup_psi()` inline/stub in `include/linux/cgroup.h`. Report `psi-group-iteration-image-source-review-20261213.md`; source hashes are in that report. This closes only the static iterator source slice, not runtime task membership or complete PSI caller integration. Row 942 remains Partial; totals unchanged. Static only; no build/test/config/device/boot/flash.


**2026-12-13 checkpoint addendum (PSI/workqueue dependency):** PSI source
closure remains Partial. Saved factory export
`wq-last-func-producer-image-evidence-20261213.json` (SHA-256
`52c7a3259942a7cdd5df4f039083c7d0790dbe0fee503e561d33af50096fa695`) records
`process_one_work` at `0xffffff800825397c` storing worker `+0x88` from
`current_func` before clearing it, and accessor `0xffffff800824e1a0` returning
`kthread_data()+0x88`. Active source has no `worker.last_func` member/update.
Finding is not yet a completed correction: inspect saved raw instruction window,
confirm source struct offset, then report and patch only if verified. No build,
test, config generation or device action.


**2026-12-13 correction — PSI workqueue dependency:** The earlier checkpoint
that left `worker.last_func` as an unpatched candidate is superseded. Saved
factory evidence confirms producer store at `0xffffff8008253da4` from
`worker+0x18` to `worker+0x88`, and accessor at `0xffffff800824e1a0` loads
`kthread_data()+0x88`. Active source now restores `last_func`,
`wq_worker_last_func()`, and the producer assignment in `workqueue_internal.h`
and `workqueue.c`. Source-layout arithmetic (`WORKER_DESC_LEN=24`) confirms
`+0x88`; compiled offset remains unverified. Report
`wq-worker-last-func-image-source-review-20261213.md`; export JSON and both
factory function keys are in `image-export-index.json` (363 functions / 1100
unique artifact paths; Image hash verified). This closes only this workqueue
slice. PSI row 942 remains Partial. Static only; no build/test/config/device/boot/flash.


**2026-12-13 PSI task-change and average-work callback recovery:** Restored
`psi_task_change()` and its scheduler-facing validation/update,
`worker.last_func` anti-ping-pong, cgroup/global iteration, per-CPU state
transition, poll gate, and 501-jiffy delayed-average gate from saved Image
export `psi-task-change-stock-export-20261212.txt`; report
`psi-task-change-image-source-recovery-20261213.md`. Also restored the
53-instruction factory `psi_avgs_work` callback from
`psi-avgs-work-stock-range-20261212.txt`; entry `0xffffff8008299128`, with
body calls to `collect_percpu_times` (`0xffffff80082997a4`) and
`update_averages` (`0xffffff8008299a20`), `PSI_NONIDLE` gate and converted
next-deadline queue; report `psi-avgs-work-image-source-recovery-20261213.md`.
Its Ghidra Function object/pseudocode is absent, so raw instruction mapping plus
existing bounded callee reviews support the reconstruction. Active `psi.c`
SHA-256 `c67538b59e9f2bbca79d295a6a8e3d97ff418db6dda55188cc92b6ace827b240`. `collect_percpu_times()` and `update_averages()` definitions,
PSI init/group setup and other interfaces remain open; row 942 remains Partial.
No build/test/config/device/boot/flash.


**2026-12-13 PSI per-CPU snapshot correction/recovery:** Restored active
`get_recent_times()` and `collect_percpu_times()` using the saved factory export
for `0xffffff80082997a4`. The factory inline snapshot uses `sched_clock()`; the
BL8000 donor helper uses `cpu_clock(cpu)`, so earlier generic match wording is
superseded. Restored factory seqcount snapshot, state deltas, `times_prev`,
NONIDLE weighting, totals and optional changed-state output. Report
`psi-collect-percpu-times-image-source-recovery-20261213.md`; active psi.c SHA
`ca635ebb77ffb983ba7687ae7ec8c62c8fe31d348807ddfe86bd5260863cce04`; function/export and report indexed. Next: restore `update_averages()`
with factory-specific fixed interval and enabled marker. PSI row 942 Partial;
static only.


**2026-12-13 PSI averaging recovery:** Restored `calc_avgs()` and
`update_averages()` from factory Image export `0xffffff8008299a20..0xffffff8008299beb`;
queried missing call target `0xffffff800827097c` once via the saved read-only
Ghidra project (27 instructions, pseudocode, 4 incoming refs). Its exact math
matches `calc_load_n`; the factory symbol name is not proven here and remains
explicitly inferred from the BL8000 API. Restored the external `calc_load_n()`
interface in active loadavg header/source. Report
`psi-update-averages-image-source-recovery-20261213.md`; relevant evidence and
report indexed. Factory fixed-2s/zero marker behavior and 32-bit sample cap
retained. Next restore Image-backed `group_init()` / `psi_init()`. Row 942
remains Partial; no build/test/config/device/boot/flash.


**2026-12-13 PSI init and cgroup lifecycle recovery:** Active PSI source now
restores `setup_psi`, `psi_init`, `group_init`, system per-CPU storage and
`psi_cgroup_alloc/free` from saved factory exports. Factory init marker remains
`psi_period=1` with fixed 2-second next-update interval; disabled branch enables
`psi_disabled`. Cgroup alloc/free restore disabled bypass, 0x80/0x40 per-CPU
allocation, `-ENOMEM`, group init, synchronous work cancel, free and trigger
leak guard. Reports `psi-init-group-init-image-source-recovery-20261213.md` and
`psi-cgroup-lifecycle-image-source-recovery-20261213.md`; cgroup old report
addendum supersedes its earlier active-gap status. Active psi.c SHA `7c50aaa8a1e9139d6cd8d8a63d00fd67974c6a114f1056bf2f09f75cee1e5f38`. PSI
row 942 remains Partial; no build/test/config/device/boot/flash.


**2026-12-13 PSI migration/tick caller continuation:** Restored factory
`cgroup_move_task()` (`0xffffff8008299530`) in active `kernel/sched/psi.c` with
PSI-disabled direct publish, task-rq lock, running/IOWAIT/MEMSTALL state clear,
RCU cgroup pointer publish, state restore and unlock. Restored
`psi_memstall_tick()` (`0xffffff80082991fc`), called from factory `scheduler_tick`,
walking cgroup/global groups and accounting the one-jiffy memory-full sample
through `sched_clock()`-based `record_times`. Reports
`psi-cgroup-move-task-image-source-recovery-20261213.md` and
`psi-memstall-tick-image-source-recovery-20261213.md`. Active psi.c SHA `c74ea04d97b36448fe6c24294db1eb85985ab5580479f6b8318aa4b5d1825d9d`;
functions/reports indexed. Row 942 remains Partial; no build/test/config/device/
boot/flash.


**2026-12-14 PSI trigger creation recovery (row 942 remains Partial):**
Restored factory `psi_trigger_create()` at `0xffffff8008299bec` from its saved
raw+pseudocode and three-incoming-reference export. The source preserves
disabled/error returns, parser/state/window/threshold validation, 0x78-byte
allocation, ns conversion, waitqueue/kref initialization, on-demand `psimon`
worker setup, trigger-list insertion, minimum-period update, and trigger
count/state-mask updates. Report
`psi-trigger-create-image-source-recovery-20261214.md`; the function now points
to that report in `image-export-index.json`. PSI write/reporting and final
caller/Kbuild closure remain open; tally unchanged. Static only; no
build/test/config/device/boot/flash.


**2026-12-14 PSI trigger replacement recovery (row 942 remains Partial):**
Recovered factory `psi_trigger_replace()` at `0xffffff800829a130` using one
read-only saved-Ghidra export with raw instructions, pseudocode and three
incoming refs. Restored the pre-gate old-pointer read, disabled early return,
RCU pointer publication and conditional kref release into the Image-backed
destroy callback. Report `psi-trigger-replace-image-source-recovery-20261214.md`;
evidence added to the address-keyed index. PSI file-operation and complete
caller/Kbuild closure remain open. Tally unchanged; static only, no
build/test/config/device/boot/flash.


**2026-12-14 PSI show recovery (row 942 remains Partial):** Restored factory
`psi_show()` at `0xffffff800829963c` from a focused read-only Ghidra export
with 90 instructions, pseudocode and seven incoming refs. It accounts
`PSI_AVGS`, refreshes averages at the Image deadline, and emits state lines
using the factory fixed-point fields and microsecond total. Report
`psi-show-image-source-recovery-20261214.md`; the export and report are in the
address-keyed evidence index. Remaining PSI seq-file wrappers, trigger file
operations, registration, callers and Kbuild closure stay open. Tally
unchanged; static only; no build/test/config/device/boot/flash.

**2026-12-14 PSI file operations and proc registration (row 942 remains
Partial):** Restored the Image-backed PSI trigger poll/write/open/release and
show wrappers, IO/memory/CPU file-operation tables, and `psi_proc_init()`.
Evidence includes the batched function export, focused proc-init export, raw
table dumps, and KALLSYMS target mapping; see
`psi-file-operations-image-source-recovery-20261214.md` and the address-keyed
index. The release wrapper calls `psi_trigger_replace(..., NULL)`; the helper's
disabled branch returns without detaching. This closes the bounded proc/file
operation slice, not whole-subsystem config/Kbuild/caller or boot closure.
Tally remains 40 / 30 / 8 / 2. Static only; no build/test/config/device/
boot/flash.
**2026-12-14 PSI object selection correction (row 942 remains Partial):**
Factory autoconf establishes `CONFIG_PSI=1`; factory `sched_init` calls
`psi_init`, the Image contains its implementation, and a level-6
`psi_proc_init` descriptor is present. Active `kernel/sched/psi.c` had been
restored but `kernel/sched/Makefile` did not select `psi.o`, so the source
could not enter the configured kernel object set. Added
`obj-$(CONFIG_PSI) += psi.o`. Basis and scope limits:
`psi-kbuild-linkage-image-source-correction-20261214.md`. This closes the
Kbuild object-selection edge only; PSI source/config/layout/link closure and
the overall audit remain open. Tally remains 40 / 30 / 8 / 2. Static only;
no build/test/config/device/boot/flash.
**2026-12-14 PSI group member offset reconciliation (row 942 remains
Partial):** Mapped factory offsets from `group_init`, `update_averages`,
`collect_percpu_times`, and `psi_poll_work` through trigger list and deadlines
to active type members. The 0x30 interval after delayed-work timer storage is
accounted for by active Android KABI reserves in `delayed_work`; no anonymous
padding or source edit was added. Review:
`psi-group-layout-arithmetic-image-review-20261214.md`. This is source type
arithmetic, not compiler/DWARF proof of full cgroup/task layouts. Checklist
tally unchanged at 40 / 30 / 8 / 2. Static only; no build/test/config/device/
boot/flash.

**2026-12-14 MTU3 mode-dispatch and extcon DR_SWAP source rechecks:** Row 66
now links `mtu3-dr-mode-image-source-recheck-20261214.md`: factory raw
instructions load `dr_mode` after IP reset without emitting a single-role
override, and the authenticated factory FDT's `otg` input selects gadget →
host → role-switch setup, matching active `mtu3_plat.c`. Row 68 links the
2026-12-14 addendum in `extcon-update-role-source-review-20261203.md`: the
TCPC DR_SWAP callback tests committed `c_role`, queues NONE then the requested
role, and does not synchronously update that field; active source has the same
ordering. A later notifier may see an older `c_role` while work is pending;
this is a static concurrency possibility, not runtime attribution. No source
patch. Rows 66 and 68 remain Partial; checklist tally remains 40 / 30 / 8 / 2.
Static only; no build/test/config/device/boot/flash.



**2026-12-14 FUSB304 CFI dispatch/state-tail addendum (row 68 remains Partial):** The FUSB descriptor's callback pointer `0xffffff80092542b8` is the factory CFI branch entry whose Image word branches to the KALLSYMS body `fusb304_switch_set` at `0xffffff80080fcfc8`. Its KALLSYMS type-id has the expected `int(typec_switch *, typec_orientation)` signature. `mtk_typec_switch_set` validates the callback against that same type range and invokes it at the accepted `blr` branch. Across the complete named probe/remove/callback bodies the Image allocates `0x58` bytes and accesses object fields only through `+0x30`; no references to `+0x38..+0x57` were found, matching the active reserved tail. Evidence, exact bytes, file/source hashes and limits: `fusb304-cfi-target-image-evidence-20261214.md`, with the focused KALLSYMS range in `fusb304-cfi-target-kallsyms-20261214.txt`. No source patch; no Ghidra export was needed after the saved listing, KALLSYMS extraction and direct Image-byte read supplied the required facets. Overall tally remains 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.


**2026-12-14 FUSB304 orientation callback addendum (row 68 remains Partial):** The saved factory body at `0xffffff80080fcfc8` conditionally selects `disable` for NONE, `enable` then `sel_up` for NORMAL, and `enable` then `sel_down` for REVERSE; unknown values do no pinctrl call. All selection results are ignored and every path returns zero. Active `fusb304.c` matches at bounded scope. Evidence: `fusb304-orientation-callback-image-source-review-20261214.md`; no new Ghidra export/source change. Runtime provider availability and callback outcomes remain unknown. Checklist tally remains 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.


**2026-12-14 MTK Type-C mux state CFI callback addendum (row 68 remains Partial):** Factory `mtk_typec_mux_set` at `0xffffff8008bd1a1c` traverses mux registrations, compares callback `mux+0x3b8` against canonical CFI entry `0xffffff80092522e8`, then calls the accepted entry indirectly and commits state at context `+0x1c`. Factory KALLSYMS identifies the CFI entry and `int(typec_mux *, int)` signature; the entry's raw branch reaches the named body. The provider probe passes the same CFI pointer in its descriptor. Active mux-switch and Type-C core sources match at bounded scope. Evidence: `mtk-typec-mux-set-cfi-dispatch-image-source-review-20261214.md` and the focused KALLSYMS file. No source patch/Ghidra export. Runtime mux operation and compiled parity remain open. Tally stays 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.

**2026-12-14 xHCI clock-enable helper addendum (row 66 remains Partial):** Factory `xhci_mtk_clks_enable` at `0xffffff80081182f8` matches active `xhci-mtk.c:244-281`: prepare/enable order is `ref_clk`, `sys_clk`, `mcu_clk`, `dma_clk`; each failure returns its errno and unwinds the earlier enabled prefix in reverse order. Factory CCF NULL-handle semantics match absent optional clocks becoming no-ops. No source patch; this does not establish regulator lookup, child binding, or first defer/retry. Evidence: `xhci-mtk-clks-enable-image-source-review-20261214.md` and its bounded raw/pseudocode/reference exports. Tally remains 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.

**2026-12-14 xHCI regulator lookup addendum (row 66 remains Partial):** Factory `xhci_mtk_probe` requests `vbus` then `vusb33` with `NORMAL_GET`; the Image call sites and shared regulator lookup chain match active source. On the authenticated factory child FDT neither supply phandle nor matching `regulator-name` exists. A missing phandle skips the OF supplier-defer branch; exhausted map/name lookup yields `-ENODEV`, then the full-constraints normal-get path selects the dummy regulator if registered. Static literal/reference checks show no matching direct provider/map or applicable alias for these names; dynamic maps, dummy-probe success, final LK FDT and runtime result remain unproven. Evidence: `xhci-regulator-vbus-vusb33-image-source-fdt-review-20261214.md` and the focused `vusb33` string xrefs. The following required `sys_ck` edge is covered in the adjacent addendum. Tally remains 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.

**2026-12-14 xHCI mandatory `sys_ck` addendum (row 66 remains Partial; slot outcome corrected 2026-12-15):** Factory `xhci_mtk_probe` requests mandatory `sys_ck` through `devm_clk_get` after both regulator gets; active source has the same error return. Captured FDT maps the child to `infracfg_ao_clk` phandle `0x45`, ID 51 `ifrao_ssusb_xhci`. If the OF provider-list entry is absent at lookup, the Image/source path propagates `-EPROBE_DEFER`. Correction: if the provider is present but ID 51 gate registration failed, the factory 63-slot allocator leaves `ERR_PTR(-ENOENT)`, which the mandatory lookup propagates; there is no in-range NULL-slot success branch. Factory initcall/populate order gives IFRAO an earlier registration opportunity, but provider-list presence and gate registration success at lookup are unproven. Evidence: `xhci-sys-ck-provider-defer-image-source-fdt-review-20261214.md`, `xhci-sys-ck-onecell-slot-image-source-correction-20261215.md`, and linked clock-provider audits. Tally remains 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.

**2026-12-14 xHCI optional-clock error correction (row 66 remains Partial):** Factory xHCI calls `devm_clk_get_optional()` for `ref_ck`, `mcu_ck`, and `dma_ck`; the Image wrapper converts only `-ENOENT` to NULL and preserves other errors, including devres `-ENOMEM`, which the caller returns. The active custom helper previously swallowed every error except `-EPROBE_DEFER`, so optional allocation failures were silently treated as missing clocks. Changed it to return `devm_clk_get_optional(dev, id)` directly. Evidence and old/new source hashes: `xhci-optional-clock-error-normalization-image-source-review-20261214.md`; the earlier broad no-discrepancy statement in the xHCI probe report is superseded by its correction addendum. No build/test run. Tally remains 40 / 30 / 8 / 2. Static only; no device/boot/flash.

**2026-12-14 save-point reconciliation:** The IFRAO ID 51 chain `ifrao_ssusb_xhci` → `fssusb_xhci_ck` → `ssusb_xhci_sel` is already documented by the saved factory clock-table parity, provider, mux-parent and IFRAO gate reports; no additional export was needed. Runtime provider-list membership and slot value at xHCI lookup remain unknown. Address index regenerated to 399 functions / 1173 unique artifacts against factory Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Aggregate checklist tally remains 40 / 30 / 8 / 2; USB rows 66/68 remain Partial. Next: choose one open static source branch from the Partial entries, consulting saved evidence first. Static only; no build/test/config/device/boot/flash.

**2026-12-14 xHCI host-enable addendum (row 66 remains Partial):** Factory `xhci_mtk_host_enable` at `0xffffff8008118458..0xffffff800811861b` matches active `xhci-mtk.c`. On the authenticated child FDT only `mac` is named, so the optional `ippc` resource branch sets `has_ippc=false`; the helper then returns zero before IPPC MMIO. The full conditional IPPC path (U3/U2 port loops, status mask, 20 ms poll and `-ETIMEDOUT`) also matches. Read-only Ghidra raw/pseudocode/refs and KALLSYMS evidence are indexed with `xhci-mtk-host-enable-image-source-fdt-review-20261214.md`. No source patch; no runtime binding/final-LK-FDT inference. Index now 400 functions / 1178 unique artifacts, all paths present. Checklist tally remains 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.

**2026-12-14 xHCI setup and timeout corrections (row 66 remains Partial):** `xhci_mtk_setup` (`0xffffff8008118950..0xffffff8008118a8b`) and `xhci_gen_setup` (`0xffffff8008cb079c..0xffffff8008cb0e6b`) match active control flow at bounded scope; see their Image/source reports. Factory `xhci_halt` uses a 64 ms deadline but `xhci_start` uses 32 ms; preserved the shared 32 ms macro and changed only `xhci_halt()` to a new 64 ms constant. Factory `xhci_reset` passes 1,000,000 us to both reset handshakes; changed the source's 10,000,000 us values to 1,000,000 us. Evidence/reports: `xhci-halt-timeout-image-source-correction-20261214.md`, `xhci-start-timeout-image-source-review-20261214.md`, `xhci-reset-timeout-image-source-correction-20261214.md`, plus indexed raw/pseudocode/refs. Address index 405 functions / 1203 unique artifacts; all paths and digests rechecked. Tally remains 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.

**2026-12-14 xHCI zero/init addendum (row 66 remains Partial):** Factory `xhci_zero_64b_regs` (`0xffffff8008cafb60..0xffffff8008cafe37`) matches the active quirk/IOMMU gate, 64-bit base clearing, bounded interrupt loop and 32 ms status poll. Factory `xhci_init` (`0xffffff8008cafe38..0xffffff8008caff07`) matches lock setup, Link TRB quirk, `xhci_mem_init()` and return. Factory body omits source's compliance-timer DMI branch; candidate config has EFI disabled and Kconfig DMI depends on EFI, but exact factory config provenance is unconfirmed, so no code patch. Reports: `xhci-zero64-image-source-review-20261214.md`, `xhci-init-image-source-config-review-20261214.md`. Index now 407 functions / 1213 unique artifacts. Next inspect `xhci_mem_init()` after checking saved evidence. Tally remains 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.



**2026-12-14 xHCI memory init/cleanup addendum (row 66 remains Partial):** The saved factory `xhci_mem_init` at `0xffffff8008cbb31c` has a shared failure tail at `0xffffff8008cbbb84` calling KALLSYMS-confirmed `xhci_halt`, `xhci_reset`, `xhci_mem_cleanup`, then returning `-ENOMEM`; this matches source `xhci-mem.c:2595-2599` at bounded scope. The next factory callee, `xhci_mem_cleanup` (`0xffffff8008cba930`), was exported read-only. Its standard cleanup calls broadly correspond to source, but it additionally walks/frees state at HCD-relative offsets `0x9e0`, `0x1a0`, and other indices. The active source layout does not establish these mappings; this is a confirmed reconstruction gap, not a basis for guessed-offset patching. Focused reports: `xhci-mem-init-failure-unwind-image-source-review-20261214.md` and `xhci-mem-cleanup-image-source-structure-delta-20261214.md`. Index now has 409 functions / 1223 artifacts; every indexed artifact path, size and digest was revalidated against factory Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Checklist tally remains 40 / 30 / 8 / 2. Next recover factory `xhci_hcd` extension/layout by pairing `xhci_mem_init` allocations with cleanup frees and resolving helper calls; then assess a field-level source correction. Static only; no build/test/config/device/boot/flash.


**2026-12-14 xHCI secondary event-ring addendum (row 66 remains Partial):** Factory `xhci_event_ring_init` (`0xffffff8008cbb214`) initializes a primary ring then allocates arrays from the HCS interrupter count; `xhci_sec_event_ring_setup` (`0xffffff8008cbb100`) selects a per-interrupter register set and calls shared `xhci_event_ring_setup` (`0xffffff8008cbaee0`). Cleanup iterates secondary indices through `xhci_sec_event_ring_cleanup` (`0xffffff8008cba594`), which drains via `xhci_handle_sec_intr_events` (`0xffffff8008cba3dc`) before freeing ERST/ring state. A contiguous 64-byte factory pointer table at `0xffffff80092ce438` contains the KALLSYMS-confirmed event/memory functions; the corresponding CFI entries branch to the cleanup/setup bodies. The active source only sets up the primary ring and contains no secondary-ring arrays, setup/cleanup, or handler. This is a confirmed behavior gap, but no partial patch was made pending caller/index flow and ownership/unwind recovery. Field mappings for bandwidth, ports, protocol caps, hubs and scratchpad were resolved separately by paired init/cleanup allocation sizes; they are not guessed offsets. Evidence: `xhci-secondary-event-rings-image-source-review-20261214.md`, adjacent Ghidra exports, and `xhci-secondary-event-ring-kallsyms-boundaries-20261214.txt`. Index: 415 functions / 1248 unique artifacts; all indexed paths and digests pending this checkpoint's validation. Checklist tally remains 40 / 30 / 8 / 2. Next trace the table owner and callsite flow for `xhci_sec_event_ring_setup`. Static only; no build/test/config/device/boot/flash.


**2026-12-14 xHCI ERST allocator addendum (row 66 remains Partial):** Factory `xhci_alloc_erst` at `0xffffff8008cba11c` allocates `num_segs * 16` bytes, returns `-ENOMEM` on failure, stores the entry count, and fills every segment address, 0x100 TRB segment size and reserved word. Active `xhci-mem.c:1797-1825` matches using `sizeof(struct xhci_erst_entry) == 16`, coherent allocation and the same loop. No correction. Evidence: `xhci-alloc-erst-image-source-review-20261214.md` plus indexed raw/pseudocode/refs. Index now 416 functions / 1253 unique artifacts. Next inspect `xhci_ring_alloc`, the direct allocator called by `xhci_event_ring_setup`. Tally remains 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.


**2026-12-14 xHCI ring allocator addendum (row 66 remains Partial):** Factory `xhci_ring_alloc` (`0xffffff8008cb75fc`) matches active source at bounded scope: 0x68-byte ring allocation, zero-segment return, segment-allocation failure unwind, non-event Link TRB toggle, ring cursor/cycle initialization, and conditional `trace_xhci_ring_alloc` callback. Factory KALLSYMS identifies the same tracepoint. Report: `xhci-ring-alloc-image-source-review-20261214.md`; indexed raw/pseudocode/refs. Index now 417 functions / 1258 unique artifacts. Next inspect `xhci_alloc_segments_for_ring`, called by this function. Tally remains 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.


**2026-12-14 xHCI segment-list builder addendum (row 66 remains Partial):** Factory `xhci_alloc_segments_for_ring` at `0xffffff8008cb77d8` matches source allocation order and `-ENOMEM` unwind. Its non-event Link TRB type and chain-bit conditions match `TRB_LINK`, `XHCI_LINK_TRB_QUIRK` bit 0 and `XHCI_AMD_0x96_HOST` bit 9 in active `xhci.h`. No correction. Evidence: `xhci-alloc-segments-for-ring-image-source-review-20261214.md`, indexed Ghidra/KALLSYMS facets. Index now 418 functions / 1263 artifacts. Next inspect `xhci_segment_alloc`. Checklist tally remains 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.


**2026-12-14 xHCI DMA segment allocator addendum (row 66 remains Partial):** Factory `xhci_segment_alloc` (`0xffffff8008cbc98c`) matches source's segment record, zeroed DMA-pool TRBs, optional zeroed bounce buffer, reverse failure unwind and cycle-bit initialization. Image flag `0x8000` is source `__GFP_ZERO` (`gfp.h`); it is passed to the DMA-pool allocator and `__kmalloc`, so the direct allocator symbol does not imply missing zeroing. No patch. Evidence: `xhci-segment-alloc-image-source-review-20261214.md`, indexed exports. Index now 419 functions / 1268 artifacts. The reviewed primary event-ring allocation subchain `xhci_ring_alloc` → `xhci_alloc_segments_for_ring` → `xhci_segment_alloc` and ERST allocation matches source. The secondary event-ring path remains a confirmed source gap awaiting its indirect caller/index and ownership flow. Checklist remains 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.


**2026-12-14 xHCI primary event-ring/ERST cleanup addendum (row 66 remains Partial):** Factory `xhci_event_ring_setup` (`0xffffff8008cbaee0`) matches the active primary setup sequence: one type-6 event ring, one ERST entry, ERST size/base masks, dequeue DMA and ERDP bits 0..2 preservation with EHB cleared. Factory `xhci_free_erst` (`0xffffff8008cba2d0`) matches `xhci-mem.c:1827-1838`, including `num_entries * 16`, coherent DMA free and entries-pointer clear. Reports: `xhci-primary-event-ring-setup-image-source-review-20261214.md`, `xhci-free-erst-image-source-review-20261214.md`. No patch. Index now 420 functions / 1274 artifacts. Secondary-interrupter support remains a confirmed source gap; runtime caller/index stays unresolved. Next continue the remaining primary ring cleanup/free path, then return to MTU3/provider evidence. Tally remains 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.


**2026-12-14 xHCI primary ring teardown addendum (row 66 remains Partial):** Factory `xhci_ring_free` at `0xffffff8008cb740c` matches source null handling, conditional tracepoint, TYPE_STREAM-only radix-map removal, segment DMA/bounce-buffer frees, and ring free. The reviewed primary setup/allocator/free chain and ERST allocator/free slices match active source. Reports include `xhci-ring-free-image-source-review-20261214.md`. Index now 421 functions / 1279 artifacts. The separate secondary-event-ring implementation is still missing from active source and has unresolved indirect caller/index flow; USB probe/provider state still cannot be attributed without the final LK FDT/provider-list evidence. Next select another statically checkable boot-critical checklist edge. Tally remains 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.

**2026-12-14 xHCI transfer-ring getter and stop-endpoint callbacks (row 66 remains Partial):** Saved factory raw listing for `xhci_get_xfer_ring_phys_addr` (`0xffffff8008cb4db8`) and raw/pseudocode/xrefs for `xhci_stop_endpoint` (`0xffffff8008cb4f98`) confirm their argument checks, ring/segment branches, SG/DMA path, command allocation/queue/wait/cleanup branches. The active definitions were absent. Restored both bodies and the factory-confirmed `xhci_hc_driver` slots `+0x180` and `+0x190` in `drivers/usb/host/xhci.c`; factory slot `+0x188` remains NULL. Focused comparison and limits: `xhci-transfer-ring-stop-endpoint-image-source-review-20261214.md`. The getter has no saved Ghidra pseudocode, so raw instruction mapping plus other-device source is corroboration only. Secondary-event-ring xHCI bodies/assignments and wider USB closure remain open. No build/test/config/device/boot/flash.

**Correction, 2026-12-14 — xHCI secondary event-ring recovery:** The earlier addendum above stating that secondary event-ring support remained absent is superseded. Restored `xhci_event_ring_init/setup/cleanup`, per-ring setup/cleanup, event drain handler, secondary phys getter, three `xhci_hcd` fields and the callback-table slots from retained BL8000 Image exports. Factory branch summary, source hashes and limits: `xhci-secondary-event-ring-image-source-recovery-20261214.md`. The strict-`>` getter bound is preserved as factory behavior. Runtime index/use remains unknown because saved xrefs do not identify an ordinary in-image indirect caller. This source slice is recovered; row 66 remains Partial for broader MTU3/provider, callback use and boot-path closure. Tally remains 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.

**2026-12-14 MTU3 DMA callback addendum (row 58; row 66 remains Partial):** The factory `arm64_swiotlb_dma_ops` table and saved read-only Ghidra exports now identify the `dma_supported` CFI slot (`+0x80`, thunk `0xffffff800925fb30`) and its body `__swiotlb_dma_supported` (`0xffffff8008221044`), plus the direct `swiotlb_dma_supported` callee (`0xffffff80082c6b60`). When reached through the NULL `set_dma_mask` slot (`+0x88`), factory behavior delegates to the range comparison only when SWIOTLB is active and otherwise returns supported; the active 4.19 wrappers and helper expressions match at bounded scope. Correct table mapping: `+0x78` / `0xffffff800925fb28` is `mapping_error`. The callee's device field at `+0x2a8` maps to `dma_pfn_offset` by cross-function comparison with the factory `arm64_dma_remap` body. For the authenticated merged FDT, factory zeroed MTU3 device construction, absent `memory-region`/`iommus`, and the MTK `add_device` null-fwspec branch resolve the expected static DMA ops table to `arm64_swiotlb_dma_ops`; SWIOTLB state and any mask result remain runtime unknowns. Focused report and retained raw/pseudocode/xrefs: `mtu3-swiotlb-dma-supported-callback-image-source-review-20261214.md` and `swiotlb-dma-supported*-ghidra-evidence-20261214.*`. This does not establish global SWIOTLB state, mask result, or #103 attribution. MTU3 startup row 58 and USB boot-path row 66 remain Partial. Export index: 438 functions / 1350 artifacts, independently verified with zero missing paths or digest/size mismatches. Overall tally unchanged at 40 / 30 / 8 / 2. No source discrepancy or patch. Static only; no build/test/config/device/boot/flash.


**2026-12-14 MTU3 OF fw_devlink supplier graph addendum (row 67 remains Partial):** Saved `of_link_to_suppliers()` raw/pseudocode/xrefs and parser-table evidence were applied to the authenticated merged factory FDT. Direct MTU3 `clocks` references resolve to phandles `0x45`/`0x7a`; `phys` indices resolve through USB2/USB3 children to the compatible T-PHY parent at `0x1d5`. The node has no local `interrupt-parent`, `*-supply`, `iommus`, or `extcon`; its `interrupts` property alone does not create an OF fw_devlink edge. Image/source agrees on the `-EAGAIN` missing-device path, property-level `-ENODEV` normalization, supplier wait-list retention, and population-time retry. This is static supplier-graph construction, not runtime provider-list/device-binding evidence. No source patch. See `mtu3-of-fwdevlink-supplier-graph-image-source-review-20261214.md`. Overall tally remains 40 / 30 / 8 / 2; row 67 remains Partial. No build/test/config/device/boot/flash.


**2026-12-14 `dpm_sysfs_add()` PM-group creation and unwind (row 65 remains Partial):** Reused the complete indexed factory Image raw/pseudocode and xrefs for `dpm_sysfs_add()` at `0xffffff8008890930`; no new Ghidra export was needed. The base PM group is created first; runtime, wakeup, and latency-tolerance groups are conditionally merged in that order; `pm_wakeup_source_sysfs_add()` follows. Each error branch unwinds only the groups reached, in reverse order, then removes the base group while preserving the failing errno. This matches active `drivers/base/power/sysfs.c:647–690`; no source discrepancy or patch. Runtime predicate values and sysfs outcomes remain unknown. Evidence: `dpm-sysfs-add-group-order-image-source-review-20261214.md`. Index: 441 functions / 1358 artifacts, independently checked with zero missing paths or size/hash mismatches; factory Image SHA verified. Tally stays 40 / 30 / 8 / 2. Broader `device_add()`/OF-population and MTU3 startup closure remain open. Static only; no build/test/config/device/boot/flash.


**2026-12-14 `device_add()` parent-selection error unwind (row 65 remains Partial):** Reused the complete indexed factory `device_add()` raw/pseudocode export. At `0xffffff800887fc30–0xffffff800887fc5c`, an `ERR_PTR` from `get_device_parent()` bypasses `kobject_add()`, preserves the encoded errno, releases the parent reference if present, frees and clears `dev->p`, and drops the registration reference. This matches `drivers/base/core.c:2552–2559,2663–2668`; no source discrepancy or patch. The MTU3 classless platform-parent route does not establish that this error branch is reachable for MTU3. Report: `device-add-get-device-parent-error-unwind-image-source-review-20261214.md`. Index: 441 functions / 1359 artifacts, independent path/size/hash validation clean; factory Image SHA verified. Tally unchanged at 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.


**2026-12-14 `bus_remove_device()` error-unwind helper (row 65 remains Partial):** The index previously had no body/export for the cleanup helper. Factory KALLSYMS resolves it at `0xffffff8008883dd4`; one read-only/no-analysis Ghidra export now contains its 89 raw instructions, pseudocode and three incoming references. The Image's null-bus gate, interface callbacks under mutex, two sysfs link removals, group removal, attached-klist guard, debug event, driver release and bus ref drop match active `drivers/base/bus.c:543–568`. Report: `bus-remove-device-image-source-review-20261214.md`; helper KALLSYMS map: `bus-remove-device-kallsyms-targets-20261214.txt`. One other callsite and a data ref remain unattributed; runtime callbacks/state are unknown. No source patch. Index: 442 functions / 1362 artifacts; independent path/size/hash check clean and Image SHA verified. Tally 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.


**2026-12-14 factory `device_del()` fwnode association cleanup (OF/device-model rows 65/67 remain Partial):** A batched saved-project Ghidra export for factory `device_del()` (`0xffffff8008880714`) and `device_unregister()` (`0xffffff8008880c10`) exposed an Image/source delta. Immediately after the dead-flag lock section, Image tests `dev->fwnode`, then `fwnode->dev == dev`, and clears that backpointer before the DEL notifier and PM removal. Active source omitted this branch. Restored the guarded clear at the matching position in `drivers/base/core.c`. Evidence, exact instructions, source hashes and limits: `device-del-fwnode-device-clear-image-source-correction-20261214.md`; batch export `device-del-unregister-image-evidence-20261214.json`. This prevents a removed device pointer from being retained by its firmware node; runtime removal/provider state is not asserted. Index 444 functions / 1365 artifacts, independent path/size/hash check clean; factory Image hash verified. Tally stays 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.


**2026-12-14 `device_links_purge()` supplier-wait removal (OF/device-model rows 65/67 remain Partial):** The saved factory `device_del()` body uses list deletion that unlinks `dev->links.needs_suppliers` at `dev+0xe0`, then stores `LIST_POISON1/2`; active `device_links_purge()` used `list_del_init()`, which self-reinitializes the node. The final source uses `list_del()` at `device_links_purge()` (`drivers/base/core.c:1167`); the earlier same-expression call in `device_links_driver_bound()` remains `list_del_init()`. Diff review caught and corrected an initial edit at the wrong call site. The subsequent reverse supplier/consumer walks, status warning conditions, `__device_link_del()` calls and write-unlock match active source at bounded scope. Evidence: `device-del-links-purge-image-source-correction-20261214.md` plus `device-del-unregister-image-evidence-20261214.json`. Current core SHA-256: `6d6d986d5c6cc92e1cbdc39d9a7e53bd28e85680a9633753802c5e3d7d24c21a`. Checklist tally unchanged at 40 / 30 / 8 / 2; export index is 444 functions / 1366 artifacts, independently validated. Static only; no build/test/config/device/boot/flash.

**2026-12-14 `sysfs_remove_group()` nested teardown helper (row 65 remains Partial):** The saved `sysfs_remove_groups()` wrapper and PM/device teardown reports referenced `sysfs_remove_group()` at `0xffffff80084b38a4`, but the address index had no body evidence. One focused read-only/no-analysis Ghidra export now retains its 60 raw instructions, pseudocode, and 58 exact-entry references. The Image's named-vs-unnamed node acquisition, missing-group WARN/trap branch, regular and binary attribute removal loops, named-group kernfs removal lock sequence, and final node put match active `fs/sysfs/group.c:23–34,247–277` plus `fs/kernfs/dir.c:1275–1352`. Report/evidence: `sysfs-remove-group-image-source-review-20261214.md` and `sysfs-remove-group-image-evidence-20261214.json`. A focused nested-body export then matched the subtree deactivation, drain, unlink, timestamp and reference-drop flow to active `__kernfs_remove()` at `dir.c:1275–1341`; the exact factory KALLSYMS label for that body remains unresolved. Evidence/report: `kernfs-remove-inner-image-evidence-20261214.json`, `kernfs-remove-inner-image-source-review-20261214.md`. No source patch. Other kernfs helper internals/refcount behavior, other callers, and remaining registration unwind branches remain open. Index is now 449 functions / 1377 artifacts; independent validation found zero missing paths or size/hash mismatches and verified the factory Image SHA. Overall tally remains 40 / 30 / 8 / 2; row 65 remains Partial. Static only; no build/test/config/device/boot/flash.

**2026-12-14 factory `device_add()` devtmpfs configuration branch (row 65 remains Partial):** Reused the complete indexed `device_add()` Image body. For nonzero major, factory code creates `dev_attr_dev`, then a `/dev` sysfs link; on success it proceeds directly to bus notification with no `devtmpfs_create_node()` call. Full 168,096-symbol factory KALLSYMS also has neither `devtmpfs_create_node` nor `devtmpfs_delete_node`. The matching stock boot capture has the same full `linux_banner` identity as the Image and reports `# CONFIG_DEVTMPFS is not set`; active header stubs return zero when the option is off, while active `bl8000_initramfs_defconfig` had it enabled. Changed only that selector to not set, matching the factory branch; no generated config/build/test. Detailed evidence, identity scope and limits: `device-add-devtmpfs-disabled-image-config-review-20261214.md`; KALLSYMS query: `device-add-devtmpfs-kallsyms-lookup-20261214.txt`. Row 65 remains Partial; overall tally unchanged at 40 / 30 / 8 / 2. Static only; no device/boot/flash.

**2026-12-14 factory `device_add()` `SysEntryError` full unwind (row 65 remains Partial):** Reused the complete indexed Image caller body and traced the failure of the devt `/dev` sysfs link through the exact shared cleanup labels. The original errno is saved in `w22`, the already-created `dev_attr_dev` is removed when the major remains nonzero, and cleanup proceeds through PM/DPM, bus membership, device/type/class groups, class/OF links, `uevent` file, `KOBJ_REMOVE`, `kobject_del()`, glue/parent/private cleanup and final reference release. The caller's gates/order and errno preservation match active `drivers/base/core.c:2600–2602,2643–2668`, with nested helpers already source-reviewed in the cited reports. Report: `device-add-sys-entry-error-unwind-image-source-review-20261214.md`. No source patch. Runtime branch reachability/operation results remain unknown; MTU3 with `devt==0` skips this block. Tally stays 40 / 30 / 8 / 2; row 65 remains Partial for remaining unwind and nested implementation closure. Static only; no build/test/config/device/boot/flash.

**2026-12-14 factory `device_add()` `BusError` caller unwind (row 65 remains Partial):** Reused the complete indexed Image body for the `bus_add_device()` error edge at `0xffffff800887ff1c–0xffffff800887ff40`. The original error is retained in `w22`; this edge skips PM registration and the devt block, removes only earlier device attributes/groups/class links/uevent/kobject state, and does not call `bus_remove_device()` because `bus_add_device()` performs its own partial groups/link rollback and bus-reference drop before returning failure. Caller order matches active `drivers/base/core.c:2585–2588,2651–2668`; nested bus rollback matches active `drivers/base/bus.c:478–512` and the existing helper report. See `device-add-bus-error-unwind-image-source-review-20261214.md` and `bus-add-device-image-source-review-20261213.md`. No source patch. Runtime failure point and outcomes remain unknown; MTU3 does traverse the source bus-add route but no failure is inferred. Tally remains 40 / 30 / 8 / 2; row 65 remains Partial. Static only; no build/test/config/device/boot/flash.

**2026-12-14 factory `device_add()` `DPMError` caller unwind (row 65 remains Partial):** Reused the full indexed caller body to trace `dpm_sysfs_add()` error from call `0xffffff800887ff2c`: original error is saved, successful bus registration is removed through `bus_remove_device()`, then earlier device attributes/class/sysfs and common kobject state are unwound. The Image correctly does not call `device_pm_remove()`/`dpm_sysfs_remove()` because `device_pm_add()` is after this failing call; `dpm_sysfs_add()` has its own reverse rollback for partially created PM groups. This matches active `drivers/base/core.c:2587–2593,2649–2655`, `drivers/base/power/sysfs.c:647–690`, and the separately reviewed bus-removal helper. Report: `device-add-dpm-error-unwind-image-source-review-20261214.md`. No source patch. Runtime outcomes remain unknown; MTU3 traverses the registration path but no failure is inferred. Tally remains 40 / 30 / 8 / 2; row 65 remains Partial. Static only; no build/test/config/device/boot/flash.


**2026-12-14 tally reconciliation:** A direct recount of the 40 primary table rows found 30 rows classified Closed, 8 Partial, and 2 historical/non-gating. This supersedes the earlier prose tally of 31 / 7 / 2, which did not match the row statuses. The combined-status UDC/ConfigFS/ACM row is counted Partial because runtime composition remains partial. No row disposition changed in this reconciliation.

**2026-12-14 MTU3 endpoint-drain helper:** Factory `mtu3_nuke_all_ep()` at `0xffffff8008ca9398` was exported from the saved corrected Ghidra project read-only/no-analysis (129 instructions, pseudocode, four entry refs) and compared with active `mtu3_gadget.c:49–80`. Busy marking, list-empty gates, non-EP0 QMU flush, EP0 then IN/OUT endpoint order, list drain and `-ESHUTDOWN` completion match. Report and split exports: `mtu3-nuke-all-ep-image-source-review-20261214.md`, `mtu3-nuke-all-ep-image-evidence-20261214.json`, and matching `*-instructions-20261214.s`, `*-pseudocode-20261214.c`, `*-xrefs-20261214.tsv`. No source patch. Row 66 remains Partial.


**2026-12-14 reserved-memory coordinator addendum (row 3):** Reused the retained raw Image listing for exact KALLSYMS `fdt_init_reserved_mem()` at `0xffffff8009c83cac`; no Ghidra export was needed because the missing pseudocode/xrefs are not needed for this bounded branch comparison. The `phandle`→`linux,phandle` fallback, cell conversion, zero-size-only dynamic allocation, skip-on-allocation-error, node-init call, ignored callback result and record iteration match active `drivers/of/of_reserved_mem.c:257–283`. Report: `fdt-init-reserved-mem-image-source-review-20261214.md`; focused 87-instruction slice is indexed. No source patch. Row remains Partial for wider reservation/resource and vendor callback closure.

**2026-12-14 reserved-memory dispatcher return edge (row 3 remains Partial):** The saved Image body for `__reserved_mem_init_node()` at `0xffffff8009c84208` was re-exported read-only/no-analysis because the function return facet was absent from the index. Raw/pseudocode/xrefs show the compatible-table iteration, indirect callback and success exit already described in the CMA/DMA report, plus no explicit `-ENOENT` return on exhaustion; Ghidra renders the body as `void`. Its direct caller at `0xffffff8009c83dec` discards `w0`, so the differing C `-ENOENT` expression is not observable on this checked path. One additional data reference points at a two-pointer data slot; its use remains unresolved. No source patch. Focused report: `reserved-mem-init-node-image-return-review-20261214.md`; JSON and split exports are indexed. Tally unchanged at 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.


**2026-12-14 allocator kswapd wake edge (row 944):** Factory `__alloc_pages_nodemask()` calls `wakeup_kswapd()` from both slowpath/retry sites at `0xffffff8008398580` and `0xffffff80083987a0`. Exact KALLSYMS target `wakeup_kswapd` is `0xffffff80083ad9e4`; its dedicated saved Ghidra export covers 141 instructions, pseudocode and three incoming references. The bit-22 `__GFP_KSWAPD_RECLAIM` gate, per-pgdat zonelist call, managed/cpuset checks, pgdat order/classzone updates, active-waitqueue gate, watermark/retry balance decision, conditional kcompactd wake, trace dispatch and interruptible kswapd wake match active `mm/page_alloc.c:3914–3926` and `mm/vmscan.c:3825–3867` at bounded source-semantic scope. See `wakeup-kswapd-image-source-review-20261214.md`; no discrepancy or source patch. Runtime branch/state and the broader allocator/reclaim/GIC closure remain open; row 944 remains Partial.


**2026-12-14 kswapd worker/PSI bracket (row 944):** A single read-only/no-analysis Ghidra batch exported factory `kswapd` (`0xffffff80083adcc4`, 660 instructions) and `kswapd_run` (`0xffffff80083adc18`, 43 instructions), including raw instructions, pseudocode and entry references. KALLSYMS resolves the worker callback and `kthread_create_on_node`, `wake_up_process`, `printk`, and `system_state`. The thread-create/wake/error path matches active `kswapd_run()`. In the factory worker, `psi_memstall_enter()` (`0xffffff8008299350`) brackets the balancing/reclaim worker body and `psi_memstall_leave()` (`0xffffff80082993dc`) closes it; active `mm/vmscan.c` lacked this pair. Restored the include, local flags and pair around `balance_pgdat()` in `kswapd()`; see `kswapd-worker-image-source-correction-20261214.md`. The expanded reclaim internals and whole allocator/GIC closure remain Partial; no runtime worker/reclaim result is inferred. Static only.


**2026-12-14 kswapd wait/sleep state machine (row 944):** Reused the same indexed `kswapd` worker export. Its waitqueue preparation and `pfmemalloc_wait` wake, failure/watermark sleep predicate, pgdat flag clearing, kcompactd wake, short `0x19` timeout, early-wake order/classzone restore, second sleep check, vmstat-threshold changes and quick-watermark-hit branches map to active `prepare_kswapd_sleep()` and `kswapd_try_to_sleep()` at `mm/vmscan.c:3416–3444,3642–3723`. The watermark and kcompactd helpers have separate bounded reports. No further mismatch found in this slice. This does not close the expanded reclaim internals; row 944 remains Partial.


**2026-12-14 kswapd scan-budget/order gate (row 944):** Reused the indexed factory worker body. The inlined path calls exact KALLSYMS `shrink_node` at `0xffffff80083af724` from `0xffffff80083ae500`, accumulates `max(zone high watermark, 0x20)` over managed zones through the active classzone, compares reclaimed pages against `2 << order` and lowers the reclaim order to zero at the same threshold as active `compact_gap(order)`, then follows the pfmemalloc-wake, freeze/stop and scan-progress priority gates. This maps to `kswapd_shrink_node()` and `balance_pgdat()` in `mm/vmscan.c:3454–3486,3583–3609`; see `kswapd-worker-image-source-correction-20261214.md`. No mismatch or additional patch. Deeper reclaim/helper and compiled layout parity remain open; row 944 stays Partial.

**2026-12-14 radix-tree cache initialization addendum (row 944):** The previously saved `start_kernel()` call edge reaches factory `radix_tree_init()` at `0xffffff8009c9b2a8` before `init_IRQ()`. Read-only/no-analysis Ghidra export now covers that body (31 instructions, two entry refs), `radix_tree_init_maxnodes()` at `0xffffff8009c9b328` (47 instructions), and the factory cache constructor `radix_tree_node_ctor$8c2c15f1224109d751ed12fa78e3a0ab` at `0xffffff80092314a4` (13 instructions). The `radix_tree_node` cache name, `sizeof`/`0x240` request, zero usercopy bounds, `SLAB_PANIC|SLAB_RECLAIM_ACCOUNT` (`0x60000`), CFI constructor, `height_to_maxnodes` recurrence and `CPUHP_RADIX_DEAD` nocalls registration match active `lib/radix-tree.c`, slab and CPU-hotplug wrappers at bounded scope. Report/evidence: `radix-tree-init-image-source-review-20261214.md`, `radix-tree-init-image-evidence-20261214.json`, `radix-tree-init-child-functions-image-evidence-20261214.json`, split `.s/.c/*-xrefs.tsv`, and focused KALLSYMS map. No discrepancy or source patch. Index: 476 functions / 1486 artifacts. This closes only the radix cache/table initialization sub-edge; allocator/reclaim breadth, runtime allocation and compiled layout/object parity remain open. Row 944 stays Partial; static only.

**2026-12-14 radix-tree slab-cache creation slice (row 944):** Reused the saved read-only Ghidra chain export for factory `kmem_cache_create_usercopy()` (`0xffffff80083c28ac`, 137 instructions, 173 recorded incoming refs) and `create_cache()` (`0xffffff80083c2ad4`, 147 instructions, 3 refs). `radix_tree_init()` supplies name `radix_tree_node`, size `0x240`, flags `0x60000`, zero usercopy bounds and the factory constructor thunk. The valid-input branch and cache creation flow map to active `mm/slab_common.c`; its `CONFIG_DEBUG_VM=n` sanity-check inline is consistent with the absence of emitted sanity-check code. Found and corrected one source mismatch in invalid usercopy handling: the Image clears `useroffset` in the wrapper warning branches and leaves final range normalization to `create_cache()`, while active source had zeroed `usersize` early. The source now preserves that two-stage behavior. See `radix-cache-create-image-source-review-20261214.md`; the exact JSON/raw/pseudocode/xrefs are indexed under factory SHA-256 + VA in `image-export-index.json`. The change does not affect the radix init call's valid zero-range arguments; no runtime outcome is claimed. This closes only this reviewed slab-cache slice. Row 944 remains Partial for allocator slowpath/reclaim breadth, GIC mapping and compiled ABI/layout. Tally unchanged: 40 rows / 30 bounded-closed / 8 Partial / 2 historical or non-gating. Static only; no build/test/config/device/boot/flash.

**2026-12-14 radix-tree node SLUB sizing input (row 944):** Reused the indexed factory `__kmem_cache_create()` and `calculate_sizes()` listings. Corrected the prior report's address wording: `0xffffff80083efb18` is the call instruction; the exact KALLSYMS `calculate_sizes()` target is `0xffffff80083f1688`, called with `forced_order=-1`. For the radix cache, the factory inputs are `object_size=0x240`, `align=8`, `flags=0x60000`, and non-NULL constructor. The constructor branch sets `inuse/offset=0x240` and final object slot `size=0x248`; the order-0 minimum is 7 objects, while selected automatic order depends on factory tunables/geometry and is not inferred. This maps to active `mm/slab_common.c::calculate_alignment()` and `mm/slub.c::calculate_sizes()`; no source mismatch or patch. Report: `radix-cache-slub-size-image-source-review-20261214.md`; the function addresses already have indexed raw/pseudocode evidence. Row 944 remains Partial for broader allocator slowpath/reclaim and compiled ABI/layout. Static only; no build/test/config/device/boot/flash.

**2026-12-14 SLUB tunable default data correction (row 944):** The KALLSYMS symbol `slub_max_order` at `0xffffff8009ddaa18` maps to Image offset `0x1d5aa18`; the exact factory word is `3`, matching active source's `PAGE_ALLOC_COSTLY_ORDER` default. The prior scratch read at `0x1ddaa18` used a mistaken load base and is explicitly invalidated in `radix-cache-slub-tunables-image-data-20261214.txt`. The effective call-time value remains unknown because `slub_max_order=` can override it and final LK bootargs are not authenticated. No source patch. The data facet is now linked in the address index; row 944 remains Partial.

### Save checkpoint — 2026-12-14

No checklist disposition changed at this checkpoint. Current tally: 40 total, 30 bounded-closed, 8 Partial, 2 historical/non-gating. Rows 66 and 944 remain Partial. The current xHCI secondary-event-ring implementation in the active tree must be reconciled against saved factory Image evidence before updating row 66; prior report statements that this implementation is absent may be stale. See `RESUME-20261214-reboot.md`.

### 2026-12-14 xHCI secondary-event-ring source restoration correction (row 66 remains Partial)

The earlier row-66 references to `xhci-get-sec-event-ring-phys-addr-image-source-review-20261214.md` and `xhci-secondary-event-ring-usb-hcd-dispatch-image-source-gap-review-20261214.md` contain stale “missing implementation” conclusions from a pre-restoration snapshot. Current `xhci.c`, `xhci-mem.c`, and `xhci.h` hashes match `xhci-secondary-event-ring-image-source-recovery-20261214.md`; the bounded Image-backed getter, callback table, secondary ring setup/handler/init/cleanup source is present. The factory callback slots and CFI targets are documented in the recovery report. This corrects the source-gap status for that slice only; no runtime caller/index/use is inferred, and row 66 remains Partial for broader USB startup/provider closure. No checklist tally change.

**2026-12-14 CCF prepare/VDD unwind addendum (row 42 remains Partial):** Factory `clk_core_prepare()` at `0xffffff80086b6bdc` calls exact KALLSYMS `clk_vote_rate_vdd()` at `0xffffff80086b08ec`. A nonzero vote result preserves its errno, unprepares the parent through `clk_core_unprepare()` at `0xffffff80086b6894`, and returns without the runtime-PM put path. Active `drivers/clk/clk.c` has the same branch around lines 924–950, including the same runtime-PM behavior; no source patch. Focused raw slice/report: `clk-core-prepare-vdd-unwind-image-instructions-20261214.s`, `clk-core-prepare-vdd-unwind-image-source-review-20261214.md`. This is a generic CCF failure branch, not evidence that a selected USB clock exercised it. Remaining provider/helper and inner parent/rate parity keep row 42 Partial. Static only; no build/test/config/device/boot/flash.

**2026-12-14 MT6877 USB clock VDD unwind correction (row 42 remains Partial):** Factory `clk_update_vdd()` at `0xffffff80086b05f0` routes `regulator_disable()` failure through an attempted restore of the current regulator voltage before reverse-unwinding earlier regulators. Active `drivers/clk/clk.c` previously skipped that current restore at target level 0. Removed the `level` guard; the separate `regulator_set_voltage()` failure route already skipped current and matched the Image, so it remains `goto restore_previous`. Evidence and new source hash: `clk-update-vdd-image-source-correction-20261214.md`. This closes only the bounded error unwind; it does not claim a USB clock has VDD metadata or that the failure ran. Row 42 remains Partial. Static only; no build/test/config/device/boot/flash.

**2026-12-14 MTU3 initial OTG `USB_ROLE_NONE` composition (row 66 remains Partial):** Joined the exact factory `mtu3_probe()` → `ssusb_otg_switch_init()` → `ssusb_role_sw_set(dev, NONE)` → ID_FLOAT mailbox path with the authenticated stock merged FDT. For `dr_mode=otg`, Image seeds host state; the setter skips DEVICE and exits HOST. FDT booleans select `clk_mgr` depopulate and `spm_mgr` mode-0 call; the helper's mode-0 path returns without SMC. ID_FLOAT clears `is_host`/ID_GROUND, turns the port toward device, then the callback sleeps the IP block and powers off PHYs/clocks; it does not call `mtu3_start()` on the NONE transition. Active source hashes were rechecked against the saved reviews; no mismatch/patch. Exact result and limits: `mtu3-stock-otg-initial-none-fdt-flags-image-source-review-20261214.md`. No #103 runtime inference. Static only.

**2026-12-14 MTU3 host-init → xHCI OF child creation (row 66 remains Partial):** Followed the saved `ssusb_host_init()` call to `of_platform_populate(parent_dn, NULL, NULL, parent_dev)` and its direct factory child `/usb0@11201000/xhci0@11200000`. The FDT child has compatible, one MEM tuple, one GIC tuple and no child nodes. The Image's `of_platform_bus_create()` passes it to `of_platform_device_create_pdata()`; because `matches=NULL`, the subsequent `of_match_node()` returns NULL and no child recursion occurs. `of_platform_populate()` ignores per-child creation errors and returns 0 for the non-NULL root, so those errors do not propagate as MTU3 host-init failure. Existing allocator/helper reviews close the static resource construction; child registration, supplier readiness and xHCI probe/defer remain separate runtime gates. Active `platform.c`, `base.c` and `mtu3_host.c` hashes match the report; no patch. Details: `mtu3-host-of-platform-xhci-child-create-image-source-review-20261214.md`. Static only.


**2026-12-14 xHCI child clock fw_devlink edge (row 66 remains Partial):** Applied the retained factory `of_link_to_suppliers()` raw/pseudocode/xrefs and parser-table evidence to the authenticated xHCI child `clocks = <0x45 0x33>` property. The `clocks` parser resolves phandle `0x45` to IFRAO provider `/syscon@10001000`, ID `0x33`/51 (`ifrao_ssusb_xhci`); as a property on the child’s own node it creates a normal supplier edge (flags 0), not a descendant sync-only link. A missing provider device during OF population and an existing but unbound supplier at the device-link probe gate are distinct pre-callback wait/defer paths; xHCI’s later mandatory `devm_clk_get(sys_ck)` is a third, CCF-provider/slot lookup stage. The first boot-time stage/result cannot be chosen without provider population/bind and CCF provider-list/slot state. Active sources match the bounded Image behavior; no patch. Evidence: `xhci-child-fwdevlink-clock-supplier-image-source-review-20261214.md`; the later CCF branch remains documented in `xhci-sys-ck-provider-defer-image-source-fdt-review-20261214.md`. Row 66 stays Partial; tally remains 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.


**2026-12-14 IFRAO ID 51 gate constructor (row 66 remains Partial; slot outcome corrected 2026-12-15):** The saved full raw listing for factory `mtk_clk_register_gate()` at `0xffffff80086c000c` was compared with active `clk-gate.c:298–339`. Its 0x40-byte allocation, optional-parent `clk_init_data`, ORed `0x1004` flags, gate field offsets through `pwr_regmap@+0x38`, `clk_register(NULL, &cg->hw)` call, ERR_PTR free path and returned result match source. The IFRAO table maps xHCI `sys_ck` to ID 51. On constructor failure the loop continues and leaves the allocator's `ERR_PTR(-ENOENT)` sentinel in that slot; the provider may still publish. It does not leave an in-range NULL slot. No runtime provider/slot state is inferred. Report: `mtk-clk-register-gate-image-source-review-20261214.md`, corrected by `xhci-sys-ck-onecell-slot-image-source-correction-20261215.md`; raw listing and KALLSYMS target are indexed under factory SHA+VA. Row 66 remains Partial; tally 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.

**2026-12-14 xHCI OF child registration-error unwind (row 66 remains Partial):** Reused the complete saved raw body for `of_platform_device_create_pdata()` at `0xffffff8008e72bb8`. Image and active `drivers/of/platform.c:173–206` agree: unavailable/already-populated nodes return NULL without clearing another owner’s flag; after this call sets `OF_POPULATED`, allocation failure clears it; `of_device_add()` failure first calls `platform_device_put()`, then clears the flag and returns NULL; success returns the device and leaves the flag set. This connects xHCI child registration failure to the previously checked `of_platform_populate()` behavior, which ignores the per-child result and returns 0 for a non-NULL root. Runtime errno/retry is not inferred. No patch. Report: `of-platform-device-create-add-failure-image-source-review-20261214.md`. Static only.

**Clarification — child registration error versus deferred probe:** The saved `device_add()` error paths precede its final `bus_probe_device()` dispatch. Thus an `of_device_add()` error returned to the OF helper is cleaned up and does not create a registered child for the deferred-probe retry queue; the cleared `OF_POPULATED` flag only permits a later explicit OF population to retry it. A successful registration followed by fw_devlink supplier defer is a different branch: the device remains registered and `fw_devlink_resume()` can redispatch it. This is static control-flow distinction only, not a claim that either branch occurred. See the addendum in `of-platform-device-create-add-failure-image-source-review-20261214.md` and `device-add-fw-devlink-before-probe-image-source-review-20261212.md`.


**2026-12-14 xHCI `sys_ck` parent chain (row 66 remains Partial):** Applied the exact Image clock-table entries to the authenticated xHCI FDT request. IFRAO ID 51 `ifrao_ssusb_xhci` has parent TOP factor ID 100 `fssusb_xhci_ck`, which has parent TOP mux ID 155 `ssusb_xhci_sel`; the mux parent list and CLK_CFG_9 selector/gate/update fields match active `clk-mt6877.c`. The top provider registers factors before muxes, with CCF orphan reparenting handled by the already compared `clk_register()` path. The current mux selection, provider success, gate slot and enable state remain unknown. No source patch. Evidence: `xhci-sys-ck-parent-chain-image-source-review-20261214.md`, factory table exports, and `mt6877-clock-init-and-usb-supplier-audit-20261201.md`. Row 66 remains Partial; tally 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.


**2026-12-14 xHCI selector callback applied to TOP ID 155 (row 66 remains Partial):** Reused the retained Image export for `mtk_clk_mux_get_parent()` at `0xffffff80086c0790` and the ID 155 table row. The callback computes `(CLK_CFG_9 >> 8) & 3`; all four 2-bit values map to one of the four declared parents, so the invalid-index branch cannot occur for this mux. The selected gated ops treat gate bit 15 clear as enabled and open it by writing `BIT(15)` to clear register `0xa8`, without changing the selector. The source `set_parent` callback is a separate path; scoped USB/xHCI bring-up has no `clk_set_parent()` call. Actual selector and gate values remain unknown. Active source hashes match the prior mux callback review; no patch. Evidence: `xhci-sys-ck-parent-chain-image-source-review-20261214.md` and `mt6877-usb-mux-image-source-review-20261211.md`. Row 66 Partial; tally 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.


**2026-12-14 xHCI `sys_ck` enable recursion composition (row 66 remains Partial):** Joined the saved `xhci_mtk_clks_enable()` order (`ref_clk` then `sys_clk`) to the factory CCF parent-first enable path and the ID 51 → factor 100 → mux 155 table chain. On a zero enable count, the TOP mux callback runs before the IFRAO gate callback; nonzero counts skip the corresponding hardware callback. A gate callback failure rolls back any parent enabled in that attempt, then xHCI unprepares sys and unwinds the earlier ref clock. No live count/callback/state is inferred. No source patch. Evidence: `xhci-sys-ck-parent-chain-image-source-review-20261214.md`, `xhci-mtk-clks-enable-image-source-review-20261214.md`, `mtu3-usb-ccf-enable-chain-review-20261211.md`. Row 66 Partial; tally 40 / 30 / 8 / 2. Static only; no build/test/config/device/boot/flash.

**2026-12-14 xHCI TRB self-check helper chain (row 66 remains Partial):** Filled the missing saved-project facets for factory `xhci_test_trb_in_td` at `0xffffff8008cbcaa0` and batched raw/pseudocode/xrefs for its KALLSYMS callees `trb_in_td` (`0xffffff8008cbdfa8`) and `xhci_trb_virt_to_dma` (`0xffffff8008cbcf24`). The inlined `xhci_mem_init` harness passes eight simple and eight complex segment/DMA boundary vectors; helper comparisons, diagnostic retry, pointer-range tests, wrapped-TD path and DMA conversion match active `xhci-mem.c` / `xhci-ring.c` at bounded scope. No mismatch or patch. Evidence and active hashes: `xhci-trb-math-image-source-review-20261214.md`; raw, pseudocode, xrefs and KALLSYMS lookup are separately indexed by Image SHA+VA. No runtime self-test result is claimed. Checklist remains 40 / 30 / 8 / 2; row 66 Partial. Static only; no build/test/config/device/boot/flash.

**2026-12-14 xHCI root-hub port-array helper review (row 66 remains Partial):** Compared factory `xhci_create_rhub_port_array` (`0xffffff8008cbcbe8`; Image offset `0xc3cbe8`; Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`) from saved raw instructions, pseudocode and Ghidra xrefs with active `drivers/usb/host/xhci-mem.c:2492–2519` and slab macros. The Image's count*8 zeroed allocation, matching-hub filter, 0xff duplicate skip, sequential port numbering and pointer stores match. Its `__kmalloc` target is consistent with `CONFIG_NUMA=n`, but saved candidate configs are not authenticated as the exact factory config; the DATA xref at `0xffffff80092ce488` remains unclassified. No source discrepancy or patch; runtime allocation outcome is unknown. Report and evidence: `xhci-create-rhub-port-array-image-source-review-20261214.md` and `xhci-create-rhub-port-array-image-{instructions-20261214.s,pseudocode-20261214.c,xrefs-20261214.tsv}`. Index: 487 functions / 1528 artifacts, Image hash verified. Row 66 Partial; checklist tally 40 / 30 / 8 / 2. Static only.

**2026-12-14 xHCI Intel extended-capability helper (outside MTK startup path; row 66 remains Partial):** Factory `xhci_ext_cap_init` at `0xffffff8008cbcc98` was compared with active `drivers/usb/host/xhci-ext-caps.c:19–89`, `xhci-ext-caps.h:100–126`, and `include/linux/device.h:730–739`. Intel capability ID `0xc0` + role-switch bit gate, 0x400-byte MMIO resource construction, pdev add/error cleanup, devm unregister action and capability traversal match. Factory xrefs include an unclassified DATA ref and a CFI jump-table edge, not a proven BL8000 runtime caller. Active source's explicit invocation is the PCI path; authenticated BL8000 FDT selects `mediatek,mtk-xhci`, so this does not establish execution or close row 66. No source patch. Evidence: `xhci-ext-cap-init-image-source-review-20261214.md`, split Ghidra export/xrefs and KALLSYMS target lookups. Index: 488 functions / 1536 artifacts, Image SHA verified. Static only.

**2026-12-14 xHCI duplicate-port hub mapping (row 66 remains Partial):** Compared the inlined `xhci_add_in_port()` duplicate branch in factory `xhci_mem_init` (`0xffffff8008cbb31c`) from the saved full raw/pseudocode caller export with active `xhci-mem.c:2465–2488`. First ownership assignment increments the selected hub count; cross-hub duplicates decrement the old count only once and receive `hcd_portnum=0xff`; the reviewed root-hub array helper skips that marker. Source matches; no patch and no runtime port map is inferred. Report `xhci-port-duplicate-hub-map-image-source-review-20261214.md`, indexed under `xhci_mem_init`. Index: 488 functions / 1537 artifacts, factory hash verified. Row 66 Partial; tally 40 / 30 / 8 / 2. Static only.

**2026-12-14 xHCI zero-root-hub-port failure branch (row 66 remains Partial):** Factory `xhci_mem_init`'s inlined final gate at `LAB_ffffff8008cbc7f8` sends the both-counts-zero case to the shared `xhci_halt` → `xhci_reset` → `xhci_mem_cleanup` → `-ENOMEM` tail. Active `xhci_setup_port_arrays()` returns `-ENODEV` at `xhci-mem.c:2592–2595`, and its `xhci_mem_init()` caller normalizes that through the same fail tail at `2776–2794`. Caller-level behavior matches. The cleanup helper's internal layout/source delta remains unresolved; its side effects are not covered by this comparison. Report `xhci-mem-init-zero-port-failure-image-source-review-20261214.md`, indexed under `xhci_mem_init`. Index: 488 functions / 1538 artifacts, factory Image SHA verified. No patch/runtime claim; static only.

**2026-12-14 xHCI protocol-capability counting and arrays (row 66 remains Partial):** Compared the successful ID-2 extended-capability walk in factory `xhci_mem_init` (`0xffffff8008cbb31c`) with active `xhci-mem.c:2558–2591` and `xhci_find_next_ext_cap()` at `xhci-ext-caps.h:100–126`. Counting, `count*4` and `count*16` zeroed arrays, allocation-failure convergence and early completion when combined USB2/USB3 counts reach max ports match at bounded scope. Candidate `CONFIG_NUMA=n` supports the observed `__kmalloc` lowering but is not proven to be the exact factory config. No-capability handling, detailed per-capability decode, live MMIO list and runtime allocation remain unverified. Report `xhci-protocol-cap-array-setup-image-source-review-20261214.md`, indexed under `xhci_mem_init`. Index: 488 functions / 1539 artifacts, factory hash verified. No patch; static only.

**2026-12-14 xHCI no-protocol-capability error branch (row 66 remains Partial):** Factory `xhci_mem_init` logs the exact `No Extended Capability registers, unable to set up roothub` message from `0xffffff8008cbc51c`, then branches to the common failure tail at `0xffffff8008cbbb84`. Active `xhci_setup_port_arrays()` returns `-ENODEV` on no protocol cap; its caller takes the same halt/reset/cleanup/`-ENOMEM` tail. Focused saved-project string xref is `xhci-no-extcap-error-string-xrefs-20261214.tsv`; report `xhci-no-protocol-cap-failure-image-source-review-20261214.md`. Only caller-level outcome is compared; cleanup internals/runtime MMIO remain unknown. Indexed under `xhci_mem_init`; index 488 functions / 1542 artifacts, factory SHA verified. No patch; static only.

**2026-12-14 xHCI protocol-port and PSI decoder (row 66 remains Partial):** The inlined `xhci_add_in_port()` block in factory `xhci_mem_init` (`0xffffff8008cbb31c`) matches active `xhci-mem.c:2355–2463` for major/minor revision normalization, USB2/USB3 hub selection, port-offset/count bounds, port-cap record index/stride, PSI allocation/failure behavior, PSIV unique-ID counting, USB2 cache and LPM support flags. Factory `__kmalloc` for PSI uses size `count*4` and flags `0x6080c0`; the source is `kcalloc_node(..., GFP_KERNEL, ...)`, with exact factory config provenance still absent. Report: `xhci-port-cap-psi-decode-image-source-review-20261214.md`, indexed under `xhci_mem_init`. Runtime MMIO and probe result remain unknown. Index 488 functions / 1543 artifacts; Image SHA verified. No patch; static only.

**Superseding cleanup parity note, 2026-12-14 (row 66 remains Partial):** Rechecked saved factory `xhci_mem_cleanup` pseudocode (`0xffffff8008cba930`) against current active `xhci-mem.c:2079–2171`, its paired allocation/free field map, and `xhci_event_ring_cleanup`. Cleanup order and mapped field releases/resets match at bounded static scope, including the recovered secondary-event-ring cleanup. This supersedes the earlier addendum that treated offsets `0x9e0` and `0x1a0` as unresolved; they map to `rh_bw` and `scratchpad`, respectively. Report: `xhci-mem-cleanup-image-source-structure-delta-20261214.md`. No source patch; no runtime cleanup claim. Broader row 66 remains Partial.

**2026-12-14 xHCI scratchpad allocation and failure unwind (row 66 remains Partial):** Reused the saved `xhci_mem_init` raw/pseudocode for the count-zero gate, descriptor allocation, coherent DMA-address array, zeroed pointer array, per-page coherent buffers and reverse-prefix failure cleanup (`0xffffff8008cbbb18..0xffffff8008cbbd6c`). These match active `scratchpad_alloc()` at `xhci-mem.c:1649–1708`; nonzero return reaches the previously reviewed common halt/reset/mem-cleanup/`-ENOMEM` tail. Report `xhci-scratchpad-allocation-image-source-review-20261214.md`, indexed under `xhci_mem_init`. Runtime HCS count/DMA outcome and exact factory NUMA config remain unknown. No source patch; static only.

**2026-12-14 factory USB HCD registration branch (row 66 remains Partial):** Factory `usb_add_hcd` at `0xffffff8008c8ab44` matches active `drivers/usb/core/hcd.c:2803–2996` for the primary/skip-PHY gate, buffer/bus/root-hub setup, speed mapping, reset callback, IRQ request gate/arguments, start callback, root-hub/sysfs registration and rollback. `xhci_mtk_probe` calls it twice with common IRQ argument and flags `0x80`; only primary HCD requests the IRQ. Image cleanup tests the recorded IRQ for nonzero where source uses `>0`, equivalent for the reachable value domain because the field is stored only after successful IRQ request. No source patch. Exact xHCI driver table/callback identity and runtime callback/IRQ/root-hub outcomes remain open. Report `usb-add-hcd-image-source-review-20261214.md`, indexed at the factory Image hash/address key. Static only.

**2026-12-14 factory xHCI callback-table and `xhci_run()` path (row 66 remains Partial):** One batched saved-project export joins `xhci_mtk_init` → `xhci_init_driver` → `xhci_hc_driver` data → `xhci_run`. The factory init wrapper initializes destination `0xffffff8009d6e190` from generic table `0xffffff8009b149b0` and overrides `reset` with pointer `0xffffff800925bb04`, raw-branching to `xhci_mtk_setup` at `0xffffff8008118950`; the generic `start` slot points to `xhci_run.cfi_jt` `0xffffff800925bb08`, branching to `xhci_run` `0xffffff8008cae6d8`. The helper copy/override logic, MTK setup, generic setup, and bounded xhci_run primary/shared startup branches match active source. Candidate config-only debug/MSI call elision is left unresolved because exact factory config provenance is absent. Reports `xhci-hcd-callback-table-run-image-source-review-20261214.md`, `xhci-mtk-setup-image-source-fdt-review-20261214.md`, and `xhci-gen-setup-image-source-review-20261214.md`; function index seeded. No source patch or runtime init/callback result inferred. Next inspect the factory HCD IRQ callback slot and `usb_hcd_irq` → `xhci_irq()` dispatch path.

**2026-12-14 factory xHCI IRQ dispatch (row 66 remains Partial):** The factory HCD IRQ slot `0xffffff8009b149c8` contains `xhci_irq.cfi_jt` (`0xffffff8009253264`) and dispatches to `xhci_irq` (`0xffffff8008cbe1d4`). Factory `usb_hcd_irq` (`0xffffff8008c8a690`) matches active `hcd.c:2509–2523` for dead/inaccessible rejection, indirect driver IRQ callback and IRQ result normalization. The xHCI all-ones/no-EINT/fatal/normal/dying branches and bounded event-loop/ERST update path match active `xhci-ring.c:2741–2817`. Extracted factory table bytes at VA `0xffffff8009b14bbc` are `00 56 32 4c 4c 4c 5a`; unsigned byte offsets from target base `0xffffff8008cbe4d0` map indices/TRB types 32–38 to transfer, command-completion, port-status, shared unknown/vendor, and device-notification targets as detailed in `xhci-irq-switch-image-source-review-20261214.md`. The types 35–37 take the unknown warning path; 39–47 also warn; 48+ take vendor handling with the type-48 NEC quirk gate. The saved Ghidra 12.2 project was queried once with `-readOnly -noanalysis`: its Listing contains the unknown/vendor blocks and exact table bytes, but no pre-existing instructions/function at the transfer/port/device targets; those missing target bytes come from a separately labeled GNU AArch64 `objdump` export. REA's Ghidra-provider import timed out at 390000 ms; after increasing the named startup limit, a single-address call hit the client 450s timeout without Evidence. No source mismatch or patch. No runtime IRQ/event is claimed. Row 66 remains Partial; provider/probe/runtime USB outcomes are still outside this static comparison.

**2026-12-14 xHCI transfer-event validation/error path (row 66 remains Partial):** Factory transfer-event code in `xhci_irq` initializes status, decodes slot/endpoint, rejects a missing device (`0xffffff8008cbe4e4 → 0xffffff8008cbe684`) and disabled endpoint (`0xffffff8008cbe538 → 0xffffff8008cbe718`), then emits the detailed shared error log and reaches the event-handler continuation/dequeue path. This matches `handle_tx_event()` (`xhci-ring.c:2272–2300,2612–2621`) and `xhci_handle_event()` (`2630–2697`): a negative helper result leaves `update_ptrs=1`, advances the event ring unless dying, and allows the outer loop to continue. Helper targets and exact log strings are independently mapped from the factory Image. The saved Ghidra 12.2 Listing has no instructions in most target blocks; those bytes are separately labeled GNU AArch64 objdump output. No mismatch/patch; runtime error event is not claimed. Report: `xhci-irq-transfer-validation-image-source-review-20261214.md`; indexed under `xhci_irq`. Remaining ring-null, completion-code, TD-lookup, and successful-transfer paths remain open.

**2026-12-14 xHCI transfer event with missing endpoint ring (row 66 remains Partial):** Factory `xhci_irq`'s inlined `handle_tx_event()` ring-null branch matches `xhci-ring.c:2302–2321`: completion codes 4/6/10/34 run the halted-endpoint soft-reset helper, 14/15/27 take cleanup, and other values log unknown stream ring then reach `err_out`. The factory bit masks (`0x0000000400000450`, `0x0800c000`), helper targets (`xhci_alloc_command`, `queue_command`), exact error string and dequeue/continue behavior match the active source. Saved Ghidra project data table at `0xffffff8009b14bc4` is for the adjacent common completion-code dispatch at `xhci-ring.c:2330+` and remains for the next check; it was not treated as this ring-null switch. Missing Ghidra Listing bytes are labeled GNU AArch64 objdump. Report `xhci-irq-ring-null-completion-image-source-review-20261214.md`. No mismatch or patch; runtime reset/allocation not claimed. Common completion-code handling and successful transfer logic remain open.

**2026-12-14 xHCI common transfer completion-code switch (row 66 remains Partial):** Factory `xhci_irq` at `0xffffff8008cbe1d4` dispatches `trb_comp_code - 1` through the 36-entry table at VA `0xffffff8009b14bc4`, relative to `0xffffff8008cbe85c`; the bounds/default, case targets 1–36, log/status actions, vendor-info handling, and cleanup/shared-TD destinations match active `handle_tx_event()` at `xhci-ring.c:2329–2459`. The saved Ghidra table bytes are `xhci-irq-ring-null-table-ghidra-data-20261214.txt`; the read-only Ghidra 12.2 Listing window had only the shared continuation, so missing target instructions are GNU AArch64 objdump, retained separately. Report: `xhci-irq-completion-code-switch-image-source-review-20261214.md`. No mismatch or source patch; post-switch TD lookup/completion remains open and no runtime event is claimed.

**2026-12-14 xHCI common completion-code and TD-list branches (row 66 remains Partial):** The common 36-entry completion-code dispatch at `0xffffff8009b14bc4`, relative target calculation, default/vendor-info path and case actions match `handle_tx_event()` lines 2329–2459; see `xhci-irq-completion-code-switch-image-source-review-20261214.md`. Continued through lines 2461–2517: empty TD-list warning exemptions, skip-flag clearing, skipped-TD counter gate, first TD selection/`trb_in_td()` argument order, and stopped/invalid-length NULL-`ep_seg` cleanup match factory Image instructions; see `xhci-irq-td-list-empty-skip-stopped-image-source-review-20261214.md`. Undefined target bytes are GNU AArch64 objdump; reports preserve that provenance. No source mismatch/patch. Later `!ep_seg`, isochronous skip recovery and successful completion remain open; runtime outcomes are not inferred.

**2026-12-14 xHCI missing-`ep_seg` transfer branch (row 66 remains Partial):** Factory `xhci_irq`'s inline `skip_isoc_td()` path sets the selected ISO frame to zero length / `-EXDEV`, advances through `td->last_trb`, then calls KALLSYMS-resolved `xhci_td_cleanup` at `0xffffff8008cc46d4`. The non-isoc or non-skip branch checks `XHCI_SPURIOUS_SUCCESS` plus `last_td_was_short`; otherwise it logs the exact bad-DMA error, invokes `trb_in_td(..., true)`, and returns `-ESHUTDOWN`, consistent with the event caller's negative-return/dequeue behavior. Active-source parity is recorded in `xhci-irq-no-ep-seg-isoc-spurious-error-image-source-review-20261214.md`; raw instructions are exact-Image GNU objdump. No source discrepancy/patch; later transfer processing and runtime remain open.

**2026-12-14 xHCI non-null `ep_seg` No-op TRB branch (row 66 remains Partial):** The factory inline path recognizes transfer No-op type `0x2000`, updates/clears the short/skip flags, and matches the hard-reset guard: STALL unconditionally; completion codes 3/4/36 only if endpoint context is halted. The inlined `EP_HARD_RESET` helper checks port-error, allocates nonblocking command, marks halted/hard-clear-toggle, issues Reset Endpoint, calls KALLSYMS `xhci_cleanup_stalled_ring` (`0xffffff8008caffc4`), then rings the command doorbell. Matches active `xhci-ring.c:80–83,1798–1825,2546–2579`; report `xhci-irq-noop-hard-reset-image-source-review-20261214.md`. Exact-Image GNU objdump/KALLSYMS evidence retained. No patch/runtime claim; later transfer handlers remain open.

**2026-12-14 xHCI endpoint-type dispatch (row 66 remains Partial):** Factory `xhci_irq` reads endpoint descriptor `bmAttributes & 3`: value 0 branches to control handling, 1 continues into isoch handling, and 2/3 branch to bulk/interrupt handling. This matches active `handle_tx_event()` at `xhci-ring.c:2582–2589` and USB endpoint constants. See `xhci-irq-endpoint-type-dispatch-image-source-review-20261214.md`; target instructions are exact-Image GNU objdump. Handler bodies and their completion-code tables remain open; no runtime endpoint type is claimed.


## Latest continuation — factory bulk/interrupt event handler (2026-12-14)

Supersedes earlier next-step text. The factory bulk/interrupt transfer arm is now compared through its completion switch, actual-length calculation, overrun guard, and common `finish_td()` call. No discrepancy or source patch; row 66 remains Partial. Next inspect control (`0xffffff8008cbfb9c`) and isoch (`0xffffff8008cbfac8` vicinity) handler bodies, then the common factory cleanup target `0xffffff8008cc4840`. Static only; do not build, test, configure, run on-device, boot or flash.


**2026-12-14 xHCI control-transfer handler (row 66 remains Partial):** Factory `xhci_irq` control target `0xffffff8008cbfb9c`, completion table `0xffffff8009b14c66`, and stopped-TRB-type table `0xffffff8009b14cae` match active `process_ctrl_td()` (`xhci-ring.c:1979–2076`) for success/short/stall/manual halted-error cases, stopped and stopped-length-invalid handling, nested SETUP/NORMAL/DATA/STATUS outcomes, control-stage URB length and common `finish_td()` routing. Evidence/provenance and computed-xref/Ghidra Listing limitations are in `xhci-control-transfer-processing-image-source-review-20261214.md`. No mismatch or source patch; no runtime control transfer inferred. Index was independently validated after regeneration: 494 functions / 1612 artifacts, no missing/size/SHA errors; factory Image and active source hashes unchanged. Isochronous handler and full factory `finish_td()` remain open.


**2026-12-14 xHCI isochronous transfer handler (row 66 remains Partial):** Factory `xhci_irq` isoch arm and 31-entry table at `0xffffff8009b14c28` match active `process_isoc_td()` (`xhci-ring.c:2081–2163`) for all meaningful completion classes: success/residue/`XHCI_TRUST_TX_LENGTH`, short packet, overrun/protocol errors, non-final USB transaction-error return, stopped variants/default, frame status/actual-length updates and URB length accumulation. Report: `xhci-isoc-transfer-processing-image-source-review-20261214.md`; table bytes and empty table-start Ghidra xref lists are recorded separately. No discrepancy/source patch; no runtime isoc transfer inferred. Full factory `finish_td()` and wider USB/provider closure remain open.


**2026-12-14 xHCI common `finish_td` checkpoint (row 66 remains Partial):** Factory KALLSYMS `finish_td` at `0xffffff8008cc4840` was compared with active `xhci-ring.c:1914–1958`, including cleanup call to `xhci_td_cleanup` at `0xffffff8008cc46d4`. The saved Ghidra export covers 125 instructions and pseudocode; exact-image direct call path and function-pointer table context were checked. Completion-code early returns (26/27/28), halt/reset cleanup cases, dequeue advancement and final TD cleanup match the active source in the bounded paths reviewed. One DATA pointer to the function is recorded, but table consumer/role is unknown. Ghidra models the function return as void while source declares int; checked direct callers ignore the return, so ABI return equivalence is not asserted. No discrepancy/source patch. Report: `xhci-finish-td-image-source-review-20261214.md`.

Index regenerated and independently revalidated: **495 functions / 1622 unique artifact paths**, zero missing/size/SHA errors. Corrected the `finish_td` seed path for its JSON export; data-table evidence now reports present, xrefs partial. Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; active `xhci-ring.c` SHA-256: `b9b8175984b5b10e8b29a968a1b098ecb28641791e3e92e37d6b37d5d11f33cb`. Checklist count remains 40 / 30 bounded-closed / 8 Partial / 2 historical or non-gating; USB/xHCI row 66 remains Partial. Next: resume the wider row-66 USB audit from the saved checklist, focusing on the nearest provider/defer/retry edge with sufficient factory evidence; if that edge lacks final LK FDT/provider inventory, record the precise missing artifact and take the next verifiable branch. Static audit only; no build/config/test/device/boot/flash.


**2026-12-14 MTU3 PHY provider/deferred-retry chain (row 66 remains Partial):** Joined the already-retained exact-Image and Ghidra evidence into one bounded source chain: `mtu3_probe` VA `0xffffff8008ca2b8c` requests PHY index 0 at `0xffffff8008ca2e44` as `(dev,node,0)`; factory FDT phandle `0xcb`, argument 3 resolves to the enabled USB2 direct child of the enabled T-PHY provider; `devm_of_phy_get_by_index` (`0xffffff8008685058`) → `_of_phy_get` (`0xffffff8008684998`) preserves distinct parse/disabled/translator errors versus no-provider/provider-owner defer; T-PHY probe (`0xffffff8008685780`) registers `mtk_phy_xlate` at its successful tail through managed/core provider registration; callback-level `-EPROBE_DEFER` releases devres in `really_probe` (`0xffffff8008885f80`), and successful bind trigger (`driver_bound`, `0xffffff8008885c00`) schedules worker retry (`deferred_probe_work_func`, `0xffffff80088870a0`) via `bus_probe_device()`. OF `fw_devlink_resume()` pre-callback redispatch remains a distinct path. Active source locations, exact factory/FDT identities, branch limits, and retained exports are in `analysis/vendor-artifacts/bl8000/early-boot/mtu3-phy-provider-defer-retry-chain-image-source-review-20261214.md`. No Image/source mismatch or patch. Exact #103 final LK FDT/provider-list/first numeric errno are missing historical runtime evidence and are not gates for this source comparison.

Address index regenerated and independently revalidated: **496 functions / 1624 unique artifact paths**, zero missing/size/SHA errors; factory Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Checklist remains 40 segments / 30 bounded-closed / 8 Partial / 2 historical/non-gating; row 66 remains Partial for broader boot-critical USB closure. Next: continue from the primary checklist's remaining Partial source rows, starting with the still-open MTU3/USB path after this PHY subchain; use the address index and current reports to identify a specific not-yet-compared factory branch before exporting anything. Static audit only; no build/test/config/device/boot/flash; preserve tree edits and do not stage/commit/reset/clean/revert.


**2026-12-14 IFRAO ID 36 registration-error clarification (row 42 remains Partial):** The exact factory helper bodies `mtk_alloc_clk_data` (`0xffffff80086be590`), `mtk_clk_register_gates` (`0xffffff80086be86c`), and `mtk_clk_register_gate` (`0xffffff80086c000c`) were batch-exported from the saved Ghidra project in read-only/no-analysis mode and compared with `clk-mtk.c:27–54,104–151` and `clk-gate.c:298–341`. ID 36 starts as `ERR_PTR(-ENOENT)`; if its gate constructor fails, the loop logs/continues and leaves that sentinel, then the provider probe can still publish the onecell table. The CCF onecell path propagates this selected-provider error as `-ENOENT`; no matching provider is the separate `-EPROBE_DEFER` path. This corrects the earlier application of the generic CCF NULL-slot possibility to this IFRAO allocator path. Report/export/xrefs: `mt6877-ifrao-gate-onecell-slot-error-image-source-review-20261214.md`, `mtk-clk-gate-register-batch-ghidra-readonly-20261214.txt`, `mtk-clk-gate-registration-xrefs-ghidra-readonly-20261214.txt`. No code patch. Exact #103 provider state remains unknown.

**2026-12-14 MTU3 gadget-ready property helper (`__of_add_property_sysfs`, row 66 remains Partial):** Factory KALLSYMS maps `of_add_property` to `0xffffff8008e71754` and `__of_add_property_sysfs` to `0xffffff8008e75d90`. The Ghidra body plus the post-BRK branch word from the exact-hash Image were compared with `drivers/of/kobj.c:14–17,63–89`, `include/linux/sysfs.h`, and the active WARN macro/ARM64 bug sequence. Factory `strncmp(..., "security-", 9)`, `of_kset`, attached-state bit, `safe_name`, mode `0400/0444`, size `0/pp->length`, read callback, `sysfs_create_bin_file`, and WARN-plus-return-rc control flow match in the checked paths. The branch at `0xffffff8008e75e78` rejoins the shared return epilogue; warning-table/runtime handling was not audited. No discrepancy or source patch. Exact exports, target map, source hashes and limits: `of-add-property-sysfs-helper-image-source-review-20261214.md`. No runtime execution inferred.

**2026-12-14 gadget-ready `of_add_property()` list/locking branch (row 66 remains Partial):** Factory `of_add_property` at `0xffffff8008e71754` matches active `drivers/of/base.c:1730–1770`: mutex then spinlock, clear `prop->next`, walk `np->properties` at the factory-backed `+0x58` anchor, duplicate-name `-EEXIST` unlock/return, append on success, call `__of_add_property_sysfs` with ignored return, unlock mutex, and return. The active dynamic-property notify compiles to a no-op with the archived `CONFIG_OF_DYNAMIC` unset; that config is supporting context only, not bound provenance. Report: `of-add-property-image-source-review-20261214.md`; its Ghidra and KALLSYMS evidence are indexed. No discrepancy/patch. The nested sysfs helper/`safe_name()`/binary-file wrapper have the adjacent focused reviews.

**2026-12-14 `safe_name()` duplicate-sysfs-name helper (row 66 remains Partial):** Factory KALLSYMS `safe_name` at `0xffffff8008e75e7c` was exported from the saved project read-only/no-analysis and compared with `drivers/of/kobj.c:40–60` plus active sysfs/kernfs wrappers. Its namespaced lookup with NULL namespace, `kernfs_put`, prior-candidate `kfree`, `kasprintf(GFP_KERNEL,"%s#%i",...)`, no-collision `kstrdup`, duplicate warning, and bounded loop match. Both perform at most 16 lookups (base through `#15`) and may return an untested `#16` suffix if every lookup collides. Exact exports/xrefs/target map and limits: `of-safe-name-image-source-review-20261214.md`; no source patch or runtime collision claim.

**2026-12-14 `sysfs_create_bin_file()` registration helper (row 66 remains Partial):** Factory KALLSYMS `sysfs_create_bin_file` at `0xffffff80084b2340` was exported from the saved project read-only/no-analysis and compared with active `fs/sysfs/file.c:247–323,531–547` and `lib/kobject.c:48–57`. Null-argument BUG checks, ownership lookup, callback-based kernfs-ops selection, `mode & 0777`, size/owner/namespace/key arguments to `__kernfs_create_file`, success/error propagation, and `-EEXIST` `sysfs_warn_dup` path match in the reviewed body. Exact ops-table identities are backed by same-Image KALLSYMS. Deeper `__kernfs_create_file` internals and runtime registration remain outside scope. Report/exports: `sysfs-create-bin-file-image-source-review-20261214.md`; no patch.


**2026-12-15 MTU3 clock/role/PM correction (row 66 remains Partial):** Rechecked the active tree and found `mtu3_resume()` had regressed to `ssusb_clks_disable()` on the PHY power-on error edge. The exact factory PM listing calls `ssusb_ip_sleep()` at VA `0xffffff8008ca389c` after reverse power-off of already-started PHYs, then returns the saved error. Restored that source call. The same focused note records clock-on state/order and the limits of role-switch clock xrefs. Report: `mtu3-clock-role-pm-image-source-correction-20261215.md`; source `mtu3_plat.c` SHA-256 `b91e0a04ad13b4e4a34c59d2acbc172b92cc58f6a014134f9fbecd96419c9f8d`. The address index now has 506 functions / 1658 unique artifacts and labels role-switch xrefs as partial; its pseudocode link points to `ssusb_clks_disable`, not the role callback. USB provider/FDT finalization and wider MTU3/xHCI parity remain open. No build/test/config/device/boot/flash.


**2026-12-15 MTU3 probe caller revalidation (row 66 remains Partial):** Reused `mtu3_probe` Image raw listing, pseudocode and xrefs. Rechecked the active caller after the PM-source correction. The `ssusb_rscs_init()` error edge correctly bypasses `ssusb_rscs_exit()` and reaches PM put/disable because the helper unwinds its own partial resource prefix. Success continues through IP reset and role dispatch; OTG order is gadget, host, switch, with reverse caller teardown on failures as documented. No new caller mismatch or patch. Revalidation and current source hash are recorded in `mtu3-probe-top-level-cfg-image-source-review-20261214.md`. Row 66 stays Partial for remaining factory/source startup and USB chain coverage. Static only.


**2026-12-15 xHCI IRQ callback chain (row 66 remains Partial):** Factory generic `xhci_hc_driver.irq` at `+0x18` contains `xhci_irq.cfi_jt`; `xhci_init_driver()` copies the full `0x1b8` table and overrides only reset/start. `xhci_mtk_probe()` passes platform IRQ to primary/shared `usb_add_hcd()`, whose reviewed Image path registers `usb_hcd_irq()` for nonzero IRQ. Static chain and limits are recorded in `xhci-irq-dispatch-chain-image-source-review-20261215.md`. This does not claim runtime IRQ delivery. Broader row-66 USB closure remains open.


**2026-12-15 xHCI `usb_add_hcd()` error unwind (row 66 remains Partial):** Revalidated the factory `xhci_mtk_probe` primary/shared HCD add failure branches against the active source. Primary add failure skips remove; shared add failure first removes the already added primary HCD. Both then release scheduler/HCDs, wakeup, clocks, LDOs and runtime PM, returning the saved error. No source patch. The focused addendum is in `xhci-mtk-probe-image-source-review-20261214.md`; indexed under `xhci_mtk_probe`. This is static error-path parity and does not indicate either failure occurred. Broader row-66 USB closure remains open.


**2026-12-15 xHCI `xhci_run()` primary/shared split (row 66 remains Partial):** Saved factory pseudocode maps the zero result of the primary-HCD predicate to `xhci+0x238` shared HCD and the USB3 short path; nonzero selects primary HCD and the USB2 path that enables ERST/interrupter/command interrupts. Active `usb_hcd_is_primary_hcd()` and `xhci_run()` agree in polarity and operations. Report: `xhci-run-primary-shared-image-source-review-20261215.md`. The predicate helper is identified by branch behavior and source correspondence; no Image symbol name is claimed. Runtime start/IRQ delivery remain unproven.


**2026-12-15 xHCI secondary event-ring allocation (row 66 remains Partial):** Factory `xhci_event_ring_init()` allocates `sec_ir_set`, `sec_event_ring`, then `sec_erst` and returns `-ENOMEM` on allocation failure. `xhci_mem_init()` routes errors through common cleanup; `xhci_event_ring_cleanup()` releases allocated arrays. Active source matches this ownership split. Report `xhci-event-ring-init-secondary-allocation-review-20261215.md`, indexed at `xhci_event_ring_init`. No runtime allocation failure is inferred.


**2026-12-15 xHCI event-ring setup failure unwind (row 66 remains Partial):** Factory `xhci_event_ring_setup()` allocates ring then ERST; ERST error returns without local ring free and is handled by `xhci_mem_init()` common cleanup. Active source follows the same ownership flow. Report `xhci-event-ring-setup-failure-unwind-review-20261215.md`, indexed at `xhci_event_ring_setup`. Runtime allocator failures are not inferred.

**2026-12-15 factory xHCI config provenance (row 66 remains Partial):** Extracted the gzip IKCONFIG embedded in the exact factory Image, verified its SHA-256 against the Image and retained the decompressed config as `factory-image-ikconfig-embedded-20261215.config`. The embedded config disables EFI; active arm64 Kconfig makes DMI depend on EFI. This confirms the factory build has DMI disabled and resolves the config uncertainty in `xhci-init-image-source-config-review-20261214.md`: the factory `xhci_init()` omission of the DMI compliance-timer branch matches this config. The address index now records a dedicated `configuration` evidence facet for `xhci_init`. This is config/source correspondence only; compiled-object and runtime startup proof remain open. No source patch; row 66 remains Partial.

**2026-12-15 xHCI TD cleanup (row 66 remains Partial):** Factory `xhci_td_cleanup()` at `0xffffff8008cc46d4` was exported from the saved Ghidra project read-only/no-analysis (91 instructions, pseudocode, two recorded incoming refs) and compared with active `xhci-ring.c:1868–1912`, helper logic at lines 106 and 113, and `xhci_giveback_urb_in_irq()` at line 631. Image KALLSYMS resolves the cleanup, bounce-unmap, list-validation, warning and giveback call targets. Actual-length recovery, both TD list unlinks, TD completion count/final-TD gate, debug condition, isoch status normalization and giveback arguments match at bounded static scope. A direct inline `xhci_irq` call is separately visible in raw Image instructions but absent from Ghidra Listing refs; the DATA pointer consumer also remains unknown. No source patch or runtime transfer claim. Report `xhci-td-cleanup-image-source-review-20261215.md`; indexed under `xhci_td_cleanup`. Next compare its exact factory giveback callee `xhci_giveback_urb_in_irq` with the active source.

**2026-12-15 xHCI HCD giveback wrapper (row 66 remains Partial):** Factory `xhci_giveback_urb_in_irq()` at `0xffffff8008cc2738` was exported read-only/no-analysis (97 instructions, pseudocode, five recorded incoming refs) and compared with active `xhci-ring.c:631–652`. Pipe-type zero is verified as `PIPE_ISOCHRONOUS`; the decrement, URB-private free, endpoint unlink, xHCI lock release/reacquire and tracepoint→HCD giveback argument order match. Exact Image IKCONFIG has PCI disabled; the active PCI-quirk header stubs `usb_amd_quirk_pll_enable()`, accounting for the missing AMD-only nested branch at config/source scope. Dynamic tracepoint callbacks, caller inventory, compiled-object identity and runtime giveback remain unproven. No source patch. Report `xhci-giveback-urb-in-irq-image-source-review-20261215.md`; function and config evidence indexed. Next inspect exact `usb_hcd_giveback_urb` at `0xffffff8008c87648` and its source/error/lock handoff.


**2026-12-15 generic USB HCD giveback routing (row 66 remains Partial):** Factory `usb_hcd_giveback_urb()` at `0xffffff8008c87648` was exported read-only/no-analysis (71 instructions, pseudocode, seven recorded entry refs) and compared with active `drivers/usb/core/hcd.c:1826–1857` and inline predicates in `include/linux/usb/hcd.h`. Unlink-status preservation, direct giveback gate (`HCD_BH`/root hub), high/low BH choice, locked URB queue insertion, running gate, and exact tasklet scheduling targets match. The full `__usb_hcd_giveback_urb()` callback body and runtime branch selection remain open. No source patch. Report `usb-hcd-giveback-urb-image-source-review-20261215.md`; indexed under `usb_hcd_giveback_urb`. Next compare exact `__usb_hcd_giveback_urb` at `0xffffff8008c890b4` and its callback path.


**2026-12-15 generic USB direct URB completion callback (row 66 remains Partial):** Factory `__usb_hcd_giveback_urb()` at `0xffffff8008c890b4` was exported read-only/no-analysis (91 instructions, pseudocode, three incoming refs) and compared with active `hcd.c:1736–1778`, `usb.h`, and `usb/hcd.h`. Short-transfer `-EREMOTEIO` selection, optional driver DMA-unmap callback/fallback, anchor operations, status store, IRQ-disabled `urb->complete` callback, wakeup/refcount and put path match. Exact factory config disables USB monitor; the corresponding helper is an active inline stub. LED trigger call is also compiled out through its active stub. Factory `xhci_hc_driver.flags` bytes at `0xffffff8009b149d0` are `0x45`, so HCD_BH `0x100` is clear; combined with generic HCD routing, a non-root xHCI URB takes the direct callback path. Report `usb-hcd-giveback-urb-direct-image-source-review-20261215.md`; flag bytes are saved separately and indexed. Runtime URB/callback and ACM response remain unproven. No source patch. Next continue the MTU3 gadget request completion edge from QMU/endpoint handling into the existing generic gadget giveback review; use saved evidence first.


**2026-12-15 MTU3 QMU request giveback (row 66 remains Partial):** Factory `mtu3_req_complete()` at `0xffffff8008ca91b4` received a focused saved-project Ghidra export (`-readOnly -noanalysis`: 121 instructions, pseudocode, 11 recorded refs). Exact TX/RX caller sites in the QMU ISR are `0xffffff8008cabfb4` and `0xffffff8008cac224`. List unlink/poisoning, conditional `-EINPROGRESS` status update, busy/trace ordering, non-EP0 DMA unmap, lock drop, generic gadget giveback and lock/busy restoration match active `mtu3_gadget.c`; no source patch. The exact embedded factory config has `CONFIG_TRACEPOINTS=y`. Report `mtu3-req-complete-image-source-review-20261215.md`; function is now in the address index. Combined with saved ACM TX/RX chains and generic giveback, this closes the bounded request-completion handoff only; no runtime ACM operation is inferred.

**2026-12-15 MTU3 UDC registration and bind handoff (row 66 remains Partial):** Focused read-only/no-analysis exports of factory `usb_add_gadget_udc_release()` (`0xffffff8008cdcb34`, 160 instructions, three refs) and `udc_bind_to_driver()` (`0xffffff8008cdd2b4`, 123 instructions, three refs) were compared with active `drivers/usb/gadget/udc/core.c:1169–1188,1198–1270,1370–1407`. Pending-driver no-match returns successful UDC registration without proving a driver is bound; a matching bind/start error is propagated after the Image-specific pending-list and device cleanup, while `-EPROBE_DEFER` retains the pending driver. `udc_start()` runs only after successful gadget `bind()`, and a start error invokes `unbind()` and clears installed driver pointers. Reports: `usb-add-gadget-udc-release-image-source-review-20261215.md` and `udc-bind-to-driver-image-source-review-20261215.md`; pseudocode, raw Listing, xrefs and report links are in the address index. No source discrepancy or patch. This is the gadget UDC path, not xHCI host initialization; no runtime callback outcome is inferred.

**2026-12-15 MTU3 gadget-start callback → `mtu3_start()` (row 66 remains Partial):** Factory `mtu3_start()` at `0xffffff8008ca5a14` was exported from the saved project read-only/no-analysis (85 instructions, pseudocode, seven recorded refs). The power-down clear, `mtu3_regs_init()` call, full-speed-only HS disable, interrupt-mask programming, `is_active` store and conditional `softconnect` pullup match active `drivers/usb/mtu3/mtu3_core.c:271–289` and its helpers; previously restored bit-10 init write remains documented in the prior source review. `mtu3_start()` returns `void`; the `udc_start` callback cannot propagate a register-init result through this call. Report `mtu3-start-image-source-review-20261215.md`, indexed with raw/pseudocode/xrefs. This is gadget/peripheral logic and does not establish xHCI host initialization or runtime callback reachability. No new source patch.

**2026-12-15 SSUSB role-switch `clk_mgr` gate and return correction (row 66 remains Partial):** Rechecked the exact saved `ssusb_role_sw_set()` listing (`0xffffff8008cad678–0xffffff8008cada3c`) against current `drivers/usb/mtu3/mtu3_dr.c`. On HOST entry the Image gates only clock enable on `clk_mgr`; PHY mode/power, IP reset, `ssusb_host_enable()` and `of_platform_populate()` follow outside that gate. The latter two returns are not tested, and the callback returns zero. The same incorrect gate grouping affected DEVICE entry and both exit paths: the Image gates only `ssusb_clks_enable()`, `mtu3_device_disable()`, or `of_platform_depopulate()` at their respective sites; the following role operations are outside the condition. Active source was corrected to restore all four branch boundaries. Current `mtu3_dr.c` SHA-256: `d566b31bc59961505252365abbe10b005f93763b181d3c24d4766babb8e7f586`. Report: `ssusb-role-switch-host-entry-image-source-correction-20261215.md`. This is a confirmed static correction, not evidence that any callback or xHCI ran. It does not change the separate probe-time `failed to initialize host` conclusion.

**2026-12-15 active-tree CCF disable/unprepare wrapper (row 42 remains Partial):** Factory `clk_core_disable_unprepare()` at `0xffffff80086b8204` was rechecked using its retained exact-Image raw listing against the active reconstruction's `drivers/clk/clk.c` (SHA-256 `7a3699dda6d9a6dba34844ff8179055a7612cae51ba76b4281aee2171d87ec12`). Image and active wrapper both take the enable-lock/`clk_core_disable()` path before prepare-lock/`clk_core_unprepare()`. The old 2026-12-02 report named a separate `kernel6` tree; the new focused report verifies the active tree and supersedes that source attribution. Pseudocode/xrefs were not available or required for this bounded wrapper; raw listing and KALLSYMS bounds suffice. Report `clk-core-disable-unprepare-active-tree-image-source-review-20261215.md`. No source patch; this does not establish that the wrapper ran for a BL8000 USB clock.

**2026-12-15 SSUSB HOST-entry PHY-mode loop (row 66 remains Partial):** Rechecked the exact raw loop at `0xffffff8008cad890..0xffffff8008cad8d8` against the corrected active `ssusb_phy_set_mode()` in `mtu3_dr.c`. For each `phys[i]`, the Image passes `(PHY_MODE_USB_HOST=1, submode=0)` to `phy_set_mode_ext`; a nonzero result logs and continues to the next PHY. Authenticated factory FDT maps index 0 to USB2 phandle `0xcb`, index 1 to USB3 phandle `0xd0`. Factory T-PHY callback performs the HOST tuning/register path for USB2; USB3 type returns zero without USB2 mode writes. The factory USB2 node omits `mediatek,host-eye-src`; the zero-initialized field and ignored property-read return are recorded as a source/FDT implication, not a measured register value. No source discrepancy or patch. Report: `ssusb-host-role-phy-mode-loop-image-source-review-20261215.md`; existing raw/generic-PHY/T-PHY evidence was sufficient, no new Ghidra export.

**2026-12-15 HOST-role PHY-power caller error policy (row 66 remains Partial):** At Image VA `0xffffff8008cad91c`, `ssusb_role_sw_set()` calls `ssusb_phy_power_on(ssusb)` and immediately reloads the argument for `ssusb_ip_sw_reset()`; it does not test or preserve the helper return. Thus the role callback continues to `ssusb_host_enable()` and child population even when the helper returns an error. The helper itself preserves its error and reverses earlier successful PHY powers, but this caller discards the result. The active role caller does the same; it is distinct from the probe-time resource-init path, which propagates this helper's error. Focused addendum: `ssusb-phy-power-image-source-review-20261211.md`; no source discrepancy/patch. Factory role invocation or PHY failure is not inferred.

**2026-12-15 SSUSB HOST-entry post-population IPPC/mailbox edge (row 66 remains Partial):** Factory `ssusb_role_sw_set()` at `0xffffff8008cad678` reads `ippc_base + 0x50`, clears U2_CTRL_0P bits 12:11, sets bit 11, writes it, then calls `ssusb_set_mailbox(&otg_switch, MTU3_ID_GROUND)` at `0xffffff8008cad980`; active `mtu3_dr.c` matches. In the factory ID_GROUND case (`ssusb_set_mailbox`, `0xffffff8008cacb84`), the host port-switch/clock-check path precedes optional VBUS regulator enable; regulator failure logs and is ignored, then noise-still-tr is applied and `is_host`/state bit 0 are set. Active helper/caller behavior matches. Report `ssusb-host-entry-ippc-mailbox-image-source-review-20261215.md`; no Ghidra export or source patch. This proves only bounded branch semantics, not role invocation, regulator success, xHCI binding, or USB operation.

**2026-12-15 CCF enable trace-hook closure (row 42 remains Partial):** Finished the previously bounded-only rcuidle instrumentation comparison in factory `clk_core_enable()` at `0xffffff80086b72b0`. Existing exact-Image raw instructions and pseudocode show the static-key check, preemption/SRCU handling, RCU IRQ bracketing, callback walk and cleanup around both enable tracepoints. The embedded exact-Image config has `CONFIG_TRACEPOINTS=y`; active event declarations and `__DO_TRACE()` implement the same order. No Ghidra re-export or source patch. Report `clk-core-enable-rcuidle-trace-image-source-review-20261215.md`. Runtime tracepoint activation/callback registration is not inferred.

**2026-12-15 MTU3 mandatory `sys_ck` defer/error distinction (row 42 remains Partial):** Revalidated the saved factory request at `0xffffff8008ca2d4c`, active `get_ssusb_rscs()`, authenticated FDT and IFRAO ID-36 provider path. `sys_ck` is requested before optional clocks and PHYs. The stock FDT specifier `<0x45 0x24>` resolves to IFRAO ID 36 (`ifrao_ssusb`). If the provider is absent from the CCF list, lookup preserves `-EPROBE_DEFER`; if it is published but ID-36 gate construction failed, the initialized onecell slot remains `ERR_PTR(-ENOENT)` and that error is propagated. MTU3 preserves either error. This establishes possible source branches and their order only, not the branch taken at runtime. Active-source hashes and detailed revalidation are appended to `mtu3-sys-ck-clock-lookup-image-source-review-20261212.md`; retained exports suffice, no new Ghidra export or source patch. The #103 final LK FDT and runtime provider/slot state are not source-parity gates.

**2026-12-15 MTU3 clock-enable helper revalidation (row 42 remains Partial):** Rechecked exact factory `ssusb_clks_enable()` at `0xffffff8008ca2880` against the current active `mtu3_plat.c` (SHA-256 `b91e0a04ad13b4e4a34c59d2acbc172b92cc58f6a014134f9fbecd96419c9f8d`). `clk_on` fast path, sys/ref/mcu/dma/host ordering, success flag store, reverse error unwind and diagnostic levels match. This covers the consumer helper only; it does not prove a valid handle/provider callback or gate hardware activity. Revalidation is appended to `ssusb-clks-enable-image-source-review-20261211.md`; no new Ghidra export or source patch.


**2026-12-15 CCF last-unprepare rollback (row 42 remains Partial):** Revalidated factory `clk_core_unprepare()` at `0xffffff80086b6894` using retained exact-Image instructions and pseudocode against active `drivers/clk/clk.c` SHA-256 `7a3699dda6d9a6dba34844ff8179055a7612cae51ba76b4281aee2171d87ec12`. Count/critical/rate-protection gates, optional provider unprepare, runtime-PM release, completion trace, conditional VDD vote decrement/restore and field clear, and parent recursion match in order. Report `clk-core-unprepare-rollback-image-source-review-20261215.md`; no new Ghidra export or source patch. No runtime failure is inferred.


**2026-12-15 CCF callback-failure parent disable (row 42 remains Partial):** Compared factory `clk_core_disable()` at `0xffffff80086b6fac` from retained raw instructions/pseudocode with active `drivers/clk/clk.c` hash `7a3699dda6d9a6dba34844ff8179055a7612cae51ba76b4281aee2171d87ec12`. The zero/critical guards, non-last count decrement, final disable callback, completion trace and recursive parent disable agree. This closes the bounded CCF cleanup edge used when a child enable callback fails; no runtime callback failure is inferred. Report `clk-core-disable-parent-rollback-image-source-review-20261215.md`; no Ghidra export or source patch.


**2026-12-15 OTG initial NONE revalidation against corrected source (row 66 remains Partial):** Rechecked the factory `mtu3_probe` → `ssusb_otg_switch_init` → `ssusb_role_sw_set(USB_ROLE_NONE)` composition against the authenticated FDT and corrected active `mtu3_dr.c` SHA-256 `d566b31bc59961505252365abbe10b005f93763b181d3c24d4766babb8e7f586`. With `dr_mode=otg`, `clk_mgr`, `spm_mgr`, and `usb-role-switch` set, successful role-switch registration seeds HOST state and immediately applies NONE; the setter attempts `of_platform_depopulate`, then ID_FLOAT, IP sleep, PHY/clock shutdown, and SPM mode 0 (unsupported, no SMC). Existing raw setter listing suffices; no pseudocode/xref re-export or source patch. This does not prove child creation/binding/removal or runtime callback success. Report `mtu3-stock-otg-initial-none-active-tree-revalidation-20261215.md`.

**2026-12-15 clarification of MTU3 host-init error boundary (row 66 remains Partial):** Separate platform-child creation (`of_platform_bus_create()` reached under `of_platform_populate()`) from later xHCI driver probe/binding. Factory `of_platform_populate()` ignores individual child-create returns and returns zero for the non-NULL root passed by factory MTU3; therefore neither an individual child-create error nor a later xHCI probe error explains the probe-time `failed to initialize host` branch through this reviewed return path. Neither stage's error result proves successful xHCI binding/operation. Detailed caller and wrapper evidence: `mtu3-host-init-populate-return-reachability-image-review-20261214.md`. No source patch.

**2026-12-15 return-value ownership clarification:** `ssusb_host_init()` discards the returns from `ssusb_host_enable()` (including its clock-check result) and `ssusb_set_vbus(..., 1)`. It tests only `of_platform_populate()`'s return. Therefore the `failed to initialize host` message identifies the OF-wrapper error edge; it is not evidence that the earlier clock/VBUS operations failed, and neither those failures nor a later xHCI `probe()` result reaches this log through the reviewed call chain. For the authenticated factory non-NULL root, individual child-create failures are ignored and the wrapper returns zero. This closes only the static return ownership/reachability edge; runtime hardware/provider/device outcomes remain unknown. Evidence addendum: `mtu3-host-init-populate-return-reachability-image-review-20261214.md`.

**2026-12-15 full factory `mtu3_regs_init()` body comparison (row 66 remains Partial):** Filled the missing saved-project pseudocode and direct-reference facets for `mtu3_regs_init()` at `0xffffff8008ca5b68` in one `-readOnly -noanalysis` Ghidra pass. Its interrupt clears; U3IP/compatible lookup and no-match branch; shared post-compatible register tail; speed clamp/specific writes; final tuning, force-VBUS request, and conditional QFCR clear match active `drivers/usb/mtu3/mtu3_core.c:595–647` at bounded semantic scope. Two recorded direct callers are `mtu3_start()` (`0xffffff8008ca5a60`) and `ssusb_gadget_init()` (`0xffffff8008ca6c60`). A DATA slot at `0xffffff80092cded8` points to this function and begins a contiguous sequence of MTU3 code addresses; its table owner/consumer remains unresolved, so no callback role is assigned. Report and exports: `mtu3-regs-init-full-image-source-review-20261215.md`, `mtu3-regs-init-ghidra-export-20261215.txt`, `mtu3-regs-init-ghidra-xrefs-20261215.tsv`, and `mtu3-regs-init-data-ref-inspection-ghidra-readonly-20261215.log`. No Image/source mismatch or patch; no runtime register/branch/caller outcome inferred. Static only.

**2026-12-15 pointer-sequence consumer check:** Queried all 12 pointer slots from `0xffffff80092cded8` through `0xffffff80092cdf30` in one saved-project read-only pass. No recorded ReferenceManager edge points to those slot addresses, so no direct consumer or table owner was recovered in that bounded window. Indexed/base-relative access remains possible; do not treat the absence of exact-slot xrefs as proof of non-use. Evidence: `mtu3-regs-init-pointer-sequence-xrefs-ghidra-readonly-20261215.log`, also linked from the `mtu3_regs_init` index entry. Retain the owner as unresolved and continue to another factory-verifiable USB source branch.

**2026-12-15 factory HOST-exit depopulation callback chain (row 66 remains Partial):** Saved-project Ghidra read-only/no-analysis exports close `of_platform_depopulate` (`0xffffff8008e734f0`) → `device_for_each_child` (`0xffffff8008880dc4`) → CFI entry `of_platform_device_destroy.cfi_jt` (`0xffffff8009267cb0`) → implementation (`0xffffff8008e7344c`). Factory control flow matches active `drivers/of/platform.c` and `drivers/base/core.c`: when the parent's OF-populated-bus flag is set, iterate children; for OF-populated children recursively visit populated buses, clear flags, and unregister platform/AMBA devices. The adjacent factory `xhci_mtk_remove` (`0xffffff8008117e04`) teardown matches active `xhci-mtk.c:592–613`. This establishes only conditional teardown semantics; no child existence, prior binding, HOST-exit runtime occurrence or remove callback is inferred. Report and exports: `mtu3-otg-host-exit-depopulate-image-source-review-20261215.md` and the `of-platform-depopulate-*20261215*`, `of-platform-device-destroy-*20261215*`, `xhci-mtk-remove-*20261215*` files. Address index now contains 520 functions / 1728 artifacts, independently checked with zero missing, size or SHA-256 errors. No source patch.

**2026-12-15 xHCI child unregister → platform-driver `.remove` dispatch (row 66 remains Partial):** Composed exact factory evidence from `of_platform_device_destroy()` through `platform_device_unregister()`/`device_del()`/`bus_remove_device()` to `device_release_driver_internal()`. The platform bus's factory `bus_type.remove` field at `0xffffff8009e28e90` is zero, so a bound device takes the driver-remove fallback. Factory `xhci_mtk_init()` passes exact `mtk_xhci_driver` object `0xffffff8009da07a0` to `__platform_driver_register()`, which installs generic `platform_drv_remove` at outer offset `+0x70`; the object's own `.remove` slot at `+0x8` is the CFI entry branching to `xhci_mtk_remove()` (`0xffffff8008117e04`). `platform_drv_remove()` dispatches through that slot; active source matches in `drivers/base/dd.c`, `drivers/base/platform.c`, `include/linux/platform_device.h`, and `xhci-mtk.c`. This proves only conditional reachability if the xHCI child exists and is bound when depopulated; no runtime remove is claimed. Report: `xhci-child-platform-driver-remove-dispatch-image-source-review-20261215.md`. Index: 525 functions / 1743 artifacts; independent path, size and SHA-256 validation found zero errors. No source patch.

**2026-12-15 BL8000 xHCI OF-match eligibility (row 66 remains Partial):** Followed the exact factory `mtk_xhci_driver` object at `0xffffff8009da07a0` to its `mtk_xhci_of_match` table at `0xffffff80099f3348`. The first entry contains `mediatek,mt8173-xhci`; the second entry at `+0xc8` contains `mediatek,mtk-xhci`. The authenticated merged factory FDT's enabled `/usb0@11201000/xhci0@11200000` child has the latter compatible. Active `drivers/usb/host/xhci-mtk.c` contains both entries in the same order. This establishes static matching eligibility only, not driver registration execution, binding, probe success, or supplier availability. Report and focused bytes: `xhci-mtk-of-match-image-source-review-20261215.md`, `xhci-mtk-of-match-table-image-bytes-20261215.txt`, `xhci-mtk-of-match-second-entry-image-bytes-20261215.txt`. Added to the address index under factory `xhci_mtk_init`; index now contains 525 functions / 1747 artifact paths and independent path, size, and SHA-256 validation found zero errors. No source patch.

**2026-12-15 xHCI probe-defer policy (row 66 remains Partial):** Exact factory `mtk_xhci_driver.prevent_deferred_probe` at object `0xffffff8009da07a0 + 0xd8` (`0xffffff8009da0878`) is zero in saved-project Image bytes. Factory `platform_drv_probe()` converts callback `-EPROBE_DEFER` to `-ENXIO` only when this flag is true; xHCI registers through ordinary `platform_driver_register()`, not the source helper that sets the flag. Thus a callback-returned `-EPROBE_DEFER` remains `-EPROBE_DEFER` for xHCI. Factory `really_probe()` then places that failed probe on the pending deferred list; existing `driver_bound()` and worker reports close the generic conditional retry via `bus_probe_device()`. This specifies policy, not which resource deferred on any boot or whether retry occurred/succeeded. Report and field bytes: `xhci-platform-probe-defer-policy-image-source-review-20261215.md`, `xhci-mtk-prevent-deferred-probe-image-bytes-20261215.txt`. Index: 525 functions / 1749 artifacts; independent path, size, and SHA-256 validation found zero errors. No source patch.

**2026-12-15 status correction for the old vbus next-step note:** The first `vbus` lookup was already closed by `xhci-regulator-vbus-vusb33-image-source-fdt-review-20261214.md`; the later xHCI probe-order entries above supersede that stale next-step note. No provider failure or runtime defer is inferred from that review.

**2026-12-15 xHCI driver initcall timing (row 66 remains Partial):** The exact factory descriptor table orders OF default population (level 3s), `mtu3_driver_init` (level 6), `xhci_hcd_init`, then `xhci_mtk_init` (level 6), with `deferred_probe_initcall` at level 7. Existing source reports establish synchronous built-in registration and the MTU3 OTG initial-HOST-exit/child-depopulate branch. This means a child may be created and removed before the MTK xHCI driver is registered; if a child exists when registration happens, the driver attach scan can match it, and later additions use normal bus probing. Deferrals may be retried by earlier `driver_bound()` triggers as well as the level-7 sweep; no single runtime sequence is inferred. Report: `xhci-driver-initcall-order-image-source-review-20261215.md`.

**2026-12-15 xHCI IRQ lookup branch (row 66 remains Partial):** Factory `xhci_mtk_probe` calls `platform_get_irq(pdev, 0)` at `0xffffff80081179fc` after `sys_ck`; the captured node tuple `<0 0x81 4>` selects root GICv3 SPI INTID 161, level-high. A missing OF IRQ domain yields `-EPROBE_DEFER`, which is returned directly by `platform_get_irq`, propagated by xHCI, preserved by the exact driver's zero `prevent_deferred_probe`, and queued by `really_probe`. Existing Image/source IRQ-domain reports and current active source hashes agree; no source patch. Linux virq allocation and domain/runtime state remain unknown. Report: `xhci-platform-irq-lookup-image-source-fdt-review-20261215.md`.

**2026-12-15 factory GICv3 domain-registration path (row 66 remains Partial):** New read-only exports close `start_kernel` → `init_IRQ` (`0xffffff8009c2c8c8`) → `of_irq_init` (`0xffffff8009c83888`) with `__irqchip_of_table` at `0xffffff8009d36800`; the `arm,gic-v3` entry's callback thunk branches to factory `gicv3_of_init` (`0xffffff8009c22afc`). On its success branch, that routine maps distributor/redistributor regions, calls `gic_init_bases` (`0xffffff8009c22d40`), and the latter calls `__irq_domain_add` with GICv3 domain ops/host data before setting the IRQ handler. Active `irq-gic-v3.c` matches the core sequence under source callback name `gic_of_init`; callback-name difference is not a behavioral delta. Confirmed source gap: factory then calls `mt_gic_ext_init` (`0xffffff8009c76ec8`) after PPI setup, absent from active source; it calls `irq_sw_mode_init` (`0xffffff8008be7acc`) and initializes additional resources/CPU-hotplug behavior. Full comparison: `gic-domain-registration-image-source-review-20261215.md`; Ghidra function, xref and table exports are indexed. The index contains 531 functions / 1762 artifact paths; independent path, size and SHA-256 validation found zero errors. No source edit yet because the extension's callback/shared-data dependencies still need closure; next trace those exact Image functions. This proves static ordering and code paths only, not runtime callback success or LK-final-FDT contents.


**2026-12-15 GIC extension callback dependency update (GIC/interrupt-domain
row remains Partial):** Saved Image exports now resolve the exact CPUHP and
CPU-PM callback bodies, notifier object/thunk, state ID, and MCUCFG register
bit operations for the factory-only `mt_gic_ext_init()` path. The active tree
has no definitions for these callbacks/shared state, while `mtk_idle.c` calls
the absent add/remove helpers around `go_to_rgidle()`. FDT resource indices
0/1 correspond to distributor/redistributor; extension globals and its
GICD_TYPER interrupt cap are recorded in
`gic-domain-registration-image-source-review-20261215.md`. Exact complete
source-unit/API wiring remains open; no patch or runtime claim.


**2026-12-15 factory GIC-extension config closure (GIC/interrupt-domain row
remains Partial):** Embedded factory IKCONFIG (`factory-image-ikconfig-
embedded-20261215.config`, SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`) sets both
`CONFIG_MTK_GIC_EXT=y` and `CONFIG_MTK_GIC_V3_EXT=y`. Active reconstruction
currently lacks these symbols, the ext-GIC Kconfig/Kbuild wiring, and the
shared header included by active callers. The early GIC callback exports
close only the boot-critical init/cpuhotplug subset; active SPM sleep, I2C,
and CMDQ call additional GIC-extension APIs whose Image/source parity is not
yet checked. Xiaomi is naming/build-layout reference only. Details and next
static step: `gic-domain-registration-image-source-review-20261215.md`. No
partial module patch was made.


**2026-12-15 GIC extension API body update (GIC/interrupt-domain row remains
Partial):** Batched saved-project Ghidra exports close the BL8000 behavior for
`mt_irq_unmask_for_sleep_ex` and record the enabled-mask save/restore
register sequences and IRQ-status dump path. `mt_irq_mask_all` and
`mt_irq_mask_restore` have no Function object; their raw bounded ranges show
12 saved/enabled words and the `0x3c` sentinel structure, while complete
function xrefs/pseudocode remain unavailable. These helpers, the earlier
CPUHP/notifier callbacks, and exact Image-enabled
`CONFIG_MTK_GIC_EXT=y` / `CONFIG_MTK_GIC_V3_EXT=y` confirm the active tree has
a broader missing unit than the init callback alone. See
`gic-domain-registration-image-source-review-20261215.md`; exports are indexed.
No source patch or runtime claim.


Index checkpoint for the GIC/API continuation: 540 indexed functions and
1,773 unique artifacts; all indexed files, sizes, and hashes validate. Overall
checklist disposition remains 40 / 30 bounded-closed / 8 Partial / 2
historical or non-gating. GIC row is still Partial pending complete enabled
extension source/interface/Kconfig/Kbuild closure.


**2026-12-15 GIC pending/sleep API update (GIC/interrupt-domain row remains
Partial):** Batched BL8000 Image exports cover `mt_irq_get_pending_hw`,
`mt_irq_get_pending`, `mt_irq_get_pending_vec`, both pending-set functions,
and sleep IRQ unmask/mask helpers. The per-CPU redistributor/distributor
split and exact register/threshold branches are recorded in
`gic-domain-registration-image-source-review-20261215.md`. The active tree's
`mt_irq_get_pending()` is only a weak zero-return fallback, despite a direct
modem caller and a strong factory Image body. The other helpers lack active
callers in the bounded source search. API/Kconfig/Kbuild closure remains open;
no runtime or dead-code conclusion.

**2026-12-15 GIC donor-source comparison (row remains Partial):** Compared candidate ext-GIC source in `linux-4.19.191-kernel110-platform-base` and `bl8000-linux-4.19` against saved BL8000 Image ranges. Mask-all/restore match: 12 words (`GICD +0x104..+0x130`, clear words `+0x184..+0x1b0`); `mask0` at struct offset `+4` is skipped and `mask1..mask12` occupy `+8..+0x34`. This corrects the earlier erroneous 13-word count. Confirmed candidate-source mismatches: Image `mt_irq_get_pending`, `mt_irq_set_pending`, `mt_irq_unmask_for_sleep_ex`, `mt_irq_mask_for_sleep`, and `mt_irq_dump_status_buf` resolve descriptors directly and trap on an absent descriptor; candidate wrappers use `virq_to_hwirq()`'s `WARN_ON`/`INTID_INVALID` fallback. Image `mt_irq_set_pending_hw` also checks `num_gic_irqs` before ISPENDR write, absent from the candidate. The candidate dump helper adds a distributor-null return branch not present in the reviewed Image body. Candidate trees remain comparison references, not authority. Active reconstruction still has no ext-GIC source/interface/wiring, so no transplant was made. Exact CFI target lookup and comparisons: `irq-to-desc-cfi-target-kallsyms-20261215.txt`, `gic-domain-registration-image-source-review-20261215.md`.

**2026-12-15 GIC IRQ-target mask comparison (row remains Partial):** Factory `mt_get_irq_gic_targets()` (`0xffffff8008be6e48`) was compared with the candidate source implementation at `mtk-gic-v3-extend.c:82–131`. At bounded semantic scope, both choose current CPU for INTIDs <32; otherwise read GICD_IROUTER, handle the IRM/all-CPU route or Aff1*4+Aff0 target, and populate only selected possible CPUs in the output cpumask. The Image has one recorded direct DATA reference to the function entry; indirect users remain unresolved. The active reconstruction has no definition/named callsite in the bounded search. Saved raw/pseudocode/xrefs and index entry: `mt-get-irq-gic-targets-ghidra-export-20261215.txt`, `mt-get-irq-gic-targets-ghidra-xrefs-20261215.txt`, `gic-domain-registration-image-source-review-20261215.md`. This is source-reconstruction evidence, not proof of runtime execution; no source patch.

**2026-12-15 factory GIC config/platform override (row remains Partial):** Embedded factory IKCONFIG selects platform `mt6853`, both `MTK_GIC_EXT` and `MTK_GIC_V3_EXT`, `CPU_PM`, and `ARM_PSCI_FW`. Candidate ext-GIC Kbuild selects the v3 implementation and platform subdirectory; its MT6853 strong `irq_sw_mode_support()` returns 1, matching Image `0xffffff8008be7ca8` and overriding the generic weak false fallback. `MTK_SYSIRQ`, `FAST_CIRQ_CLONE_FLUSH`, and `FIQ_GLUE` have no assignment in this embedded config, so their conditional branches are not included in the currently supported-enabled scope. Active reconstruction still lacks GIC extension Kconfig/Kbuild/header/source integration. Report: `gic-domain-registration-image-source-review-20261215.md`; no source patch or runtime claim.

**Correction/update, 2026-12-15 — BL8000 IRQ software-mode register branch (GIC/interrupt-domain row remains Partial):** Rechecked Image functions `add_cpu_to_prefer_schedule_domain()` (`0xffffff8008be79a4`) and `remove_cpu_from_prefer_schedule_domain()` (`0xffffff8008be7a38`) against retained raw instructions/pseudocode and the embedded config. They gate on `irq_sw_mode_support()==1` and a mapped MCUCFG base, then under `_raw_spin_lock` read MCUCFG `+0xaa88` and set/clear bit `cpu & 31`; the unlock target is `_raw_spin_unlock`. `LSL W10,W10,W19` supplies the low five shift bits for this 32-bit shift. `CONFIG_MACH_MT6853` is off, but `CONFIG_MACH_MT6877=y`; the candidate's grouped SoC branch includes MT6877, so it selects the same `+0xaa88` offset under the exact embedded config. This is not a confirmed donor/Image mismatch. The active reconstruction now makes the BL8000 offset explicit and uses `1U << (cpu & 31)` in `drivers/misc/mediatek/ext_gic/mtk-gic-v3-extend.c`; source SHA-256 `da6a9aa302691323caf7200c808fb52b4be421d53275d38d87da4af8ecf6e836`. This bounded static edge does not establish mapping or callback success at runtime. See `gic-domain-registration-image-source-review-20261215.md` and `irq-sw-mode-cpu-hotplug-ghidra-export-20261215.txt`. No build/test/device/boot/flash.

**2026-12-15 GIC descriptor-wrapper reconstruction (GIC/interrupt-domain row remains Partial):** The active ext-GIC source had left `mt_irq_unmask_for_sleep_ex()`, `mt_irq_mask_for_sleep()` and `mt_irq_dump_status_buf()` routed through `virq_to_hwirq()`. Factory Image entries `0xffffff8008be75e8`, `0xffffff8008be76c0`, and `0xffffff8008be773c` use `irq_to_desc.cfi_jt` (`0xffffff800924f598`) directly; valid descriptors supply hwirq, the sleep helpers reject `<16`, and the dump resolves the descriptor before its NULL-buffer branch. Updated the active wrappers to direct descriptor lookup, `BUG_ON(!desc)`, and `gic_irq()`; retained Image behavior does not include a distributor-null return in the dump body. Source hash is now `18724899b76362a008cf0b4b0e5ea11e7ccdf4d113bc3584a275a35414188613`. This restores the reviewed valid-descriptor branch and fatal trap class; exact custom Image diagnostic text/trap emission is not claimed. No runtime or register-change claim. See `gic-domain-registration-image-source-review-20261215.md` and the saved extension API raw export.

**2026-12-15 `mt_gic_ext_init()` source recheck (GIC/interrupt-domain row remains Partial):** Factory Image `mt_gic_ext_init()` at `0xffffff8009c76ec8` and active `drivers/misc/mediatek/ext_gic/mtk-gic-v3-extend.c:712–757` agree at bounded source/control-flow scope: GIC node lookup; resource 0/1 mapping and ERR_PTR checks; `irq_sw_mode_init()` after both pass; GICD_TYPER `+4` interrupt count formula and `0x3fb` cap; `-EINVAL` failure returns. Both retain NULL as a non-ERR_PTR mapping result. The factory GIC caller ignores this return; no runtime map success or final-LK-FDT selection follows from this comparison. The `CONFIG_MTK_SYSIRQ` resource extension is not factory-enabled per embedded config and is outside this branch comparison. See `mt-gic-ext-init-ghidra-export-20261215.txt` and the GIC profile report; current active source SHA-256 is `5d59fc50ceba6f2785bc096d3ed72271c8a361b1447a9bd373a43746f235f55b`. Static only.

**Correction, 2026-12-15 — CPU-hotplug registration warning (GIC/interrupt-domain row remains Partial):** The earlier checklist note incorrectly treated Image `brk #0x800` as fatal and `BUG_ON` as the matching source. Exact factory `__bug_table` entries for `irq_sw_mode_init` BRK `0xffffff8008be7b88` and allocator BRK `0xffffff800822f10c` both carry flags `0x0901` (`BUGFLAG_WARNING` set); arm64 `bug_handler()` resumes after warning BRKs. Restored active `WARN_ON(ret < 0)` in `mtk-gic-v3-extend.c:708` (source SHA-256 `18724899b76362a008cf0b4b0e5ea11e7ccdf4d113bc3584a275a35414188613`). The Image warning path continues; this does not show registration failed or succeeded at runtime. Exact entry bytes: `cpuhp-warning-bug-table-entry-decode-20261215.txt`; analysis: `gic-domain-registration-image-source-review-20261215.md`.

**2026-12-15 factory CPU-hotplug dynamic-state helper audit (GIC/interrupt-domain row remains Partial):** Factory `irq_sw_mode_init()` calls `__cpuhp_setup_state` at `0xffffff800822f2f8` with dynamic state `0xae`, label `irq_sw_mode:online`, `invoke=false`, add/remove callbacks, and `multi_instance=false`. Its wrapper takes the CPU-hotplug read lock and calls `__cpuhp_setup_state_cpuslocked` at `0xffffff800822f04c`. Raw instructions, pseudocode, recorded direct xrefs and exact KALLSYMS names are retained. The source matches the reviewed dynamic slot scan `0xae..0xcc`, callback-storage and no-callback return paths; successful setup returns the allocated positive state, while error paths return negative values. Slot exhaustion emits a warning and returns `-ENOSPC` in both Image and active `kernel/cpu.c`. Ghidra's no-return warning on the BRK is corrected by exact warning-flagged bug-table entries and active arm64 trap semantics. Report: `cpuhp-registration-return-image-source-review-20261215.md`. No `kernel/cpu.c` patch or runtime registration claim.

**Correction/update, 2026-12-15 — `mt_get_irq_gic_targets()` data pointer and active source (GIC/interrupt-domain row remains Partial):** A read-only/no-analysis pass on the existing saved Ghidra project queried the DATA reference cell `0xffffff80092c8ed8` and adjacent 24 pointer-sized entries. The cell bytes decode to factory function `mt_get_irq_gic_targets()` at `0xffffff8008be6e48`; the surrounding entries point into the factory GIC helper bodies. No direct reference to the cell itself or table owner was recovered, so consumption/runtime use remain unknown. Contrary to the earlier checklist sentence, active source already contains `mt_get_irq_gic_targets()` at `drivers/misc/mediatek/ext_gic/mtk-gic-v3-extend.c:83–132`; its current-CPU PPI, IROUTER SPI target, all-CPU route, and possible-cpumask population match the saved Image function at bounded semantic scope. No source patch. Data/xref exports: `mt-get-irq-target-data-xref-ghidra-export-20261215.txt`, `mt-get-irq-target-data-window-ghidra-export-20261215.txt`; focused report: `gic-domain-registration-image-source-review-20261215.md`. Source SHA-256 `5d59fc50ceba6f2785bc096d3ed72271c8a361b1447a9bd373a43746f235f55b`. Static only; GIC row remains Partial.

Address-index checkpoint after this export: 548 functions / 1,781 unique artifact paths. Independent path, size and SHA-256 validation found zero errors; factory Image SHA-256 remains `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.

**2026-12-15 GIC extension config/Kbuild source closure (GIC/interrupt-domain row remains Partial):** Embedded factory IKCONFIG selects `MTK_GIC_EXT=y`, `MTK_GIC_V3_EXT=y`, `MACH_MT6877=y`, and `MTK_PLATFORM="mt6853"`. Active extension Kconfig/Makefile and parent Kconfig/Makefile wire the V3 object plus platform `mt6853/plat_sw_mode.o`; `irq-gic-v3.c` calls `mt_gic_ext_init()` under V3 EXT after PPI and optional KVM setup. The active `bl8000_initramfs_defconfig` had omitted both GIC symbols; added the two exact factory settings. Defconfig SHA-256 `134518be71c442e5ba577ca105755676b9e754e3eee9107d0c80b72e0f2e9e0c`. No resolved config was generated. The imported `MTK_GIC_EXT` dependency `!MTK_GIC` is not a selection blocker despite no local `config MTK_GIC`: active `scripts/kconfig` creates absent symbols as `S_UNKNOWN`, evaluates them to tristate `n`, and then `!n` is true (`symbol.c:837,356`; `expr.c:1040`). This is source-semantic closure of the selector gate; no parser diagnostic or generated config is claimed. See the GIC profile report. Static only; no build/config generation/test/device/boot/flash.

**Correction/update, 2026-12-15 — active `mt_irq_get_pending()` source/linkage (row 66 remains Partial):** The earlier checklist statement that active source has only a weak zero-return fallback is stale. Current active source has the Image-matching strong implementation at `ext_gic/mtk-gic-v3-extend.c:277–294`, alongside the generic weak fallback at `ccci_util_dummy.c:58–62`. The exact BL8000 Image entry `0xffffff8008be7368` resolves virq through `irq_to_desc`, traps on missing descriptor, selects redistributor for hwirq <32 or distributor otherwise, and tests ISPENDR; active C expresses the same branch. Exact embedded config and active defconfig both select GIC V3 EXT; Kbuild includes the strong object, while CCCI dummy Kbuild includes the weak object. ELF strong-over-weak resolution is expected, but no build/link was run, so final symbol binding is not claimed. Image xrefs show a direct call from `0xffffff800894ec7c`; active `modem_sys1.c:511` is the named caller. Report: `gic-domain-registration-image-source-review-20261215.md`. No source patch or runtime pending-IRQ claim.

**2026-12-15 GIC pending-vector read (row 66 remains Partial):** Compared the retained raw range for factory `mt_irq_get_pending_vec()` at `0xffffff8008be73fc` with active `ext_gic/mtk-gic-v3-extend.c:296–325`. Redistributor/distributor selection, aligned single-word read, and unaligned adjacent-word shifts/OR match at instruction-to-source scope. Ghidra has no Function object at this entry; only raw range and entry DATA xref at `0xffffff80092c8f00` are available, so pseudocode and complete function xrefs are absent. No source patch; no runtime pending-state claim. Evidence: `gic-domain-registration-image-source-review-20261215.md` and `mtk-gic-pending-sleep-api-address-ranges-ghidra-export-20261215.txt`.

**2026-12-15 GIC pending-bit hardware read (row 66 remains Partial):** Compared factory `mt_irq_get_pending_hw()` raw instructions at `0xffffff8008be7308` with active `ext_gic/mtk-gic-v3-extend.c:261–275`. Per-CPU redistributor/distributor selection, ISPENDR word/bit calculation, and read at `+0x200` match. Ghidra has no Function object; a single entry DATA xref at `0xffffff80092c8ef0` is present, with no pseudocode or complete call xrefs. No source patch or runtime pending-state claim. Evidence: `gic-domain-registration-image-source-review-20261215.md` and `mtk-gic-pending-sleep-api-address-ranges-ghidra-export-20261215.txt`.

**2026-12-15 GIC pending-bit hardware write (row 66 remains Partial):** Compared factory `mt_irq_set_pending_hw()` at `0xffffff8008be7484` with active `ext_gic/mtk-gic-v3-extend.c:362–380`. hwirq upper-bound branch, redistributor/distributor selection, ISPENDR word/bit calculation and write agree. Image `dsb st` matches active arm64 `writel()` barrier path (`io.h` → `wmb()` → `dsb(st)`). Ghidra incoming record is a DATA table reference, not a callsite. No source patch or runtime pending-state claim; details in the GIC profile report.

**2026-12-15 GIC pending-bit virq write wrapper (row 66 remains Partial):** Factory `mt_irq_set_pending()` (`0xffffff8008be751c`) and active `ext_gic/mtk-gic-v3-extend.c:382–405` agree on `irq_to_desc`, missing-descriptor fatal path, upper-bound diagnostic/return, redistributor/distributor selection, ISPENDR write and arm64 barrier. The saved incoming reference at `0xffffff80092c8f10` is DATA-table evidence, not a callsite. No source patch or runtime IRQ claim. See the GIC profile report.

**2026-12-15 GIC sleep IRQ enable/disable bodies (row 66 remains Partial):** Factory `mt_irq_unmask_for_sleep()` (`0xffffff8008be7664`) and `mt_irq_mask_for_sleep()` (`0xffffff8008be76c0`) match active `ext_gic/mtk-gic-v3-extend.c:434–476` at body scope: `<16` rejection, GICD ISENABLER `+0x100` / ICENABLER `+0x180`, descriptor resolution/trap for virq mask, and `dsb st` then `dsb sy` barriers. Saved entry references are DATA-table references, not callsites. No source patch or runtime sleep/IRQ-state claim; see GIC profile report.

**2026-12-15 GIC mask-all/restore helper body closure (row 66 remains Partial):** Compared Image raw ranges `0xffffff8008be6fe8` / `0xffffff8008be7204` with active `mtk-gic-v3-extend.c:178–259` and `mtk-gic-extend.h:33–52`. Exactly 12 distributor enable words are saved/restored (`+0x104..+0x130`, struct `+8..+0x34`); the `mask0` word at `+4` is skipped; clear writes cover 12 words at `+0x184..+0x1b0`; NULL/sentinel checks and header/footer offsets match. Image has no Function objects at these starts and only raw-range evidence; recorded incoming references are DATA table links, not callers. No patch or runtime IRQ/suspend claim. See GIC profile report.

**2026-12-15 GIC diagnostic dump helper closure (row 66 remains Partial):** Factory `mt_irq_dump_status_buf()` (`0xffffff8008be773c`) and `mt_irq_dump_status()` (`0xffffff8008be7938`) match active source at bounded branch scope for descriptor/buffer checks, GICD_IIDR product-ID target-bit selection, SMC `0xc2000201`, negative-status handling, decoded fields, temporary buffer, conditional logging and free. Embedded config leaves optional `MTK_SYSIRQ` polarity output disabled. No exact format-string byte parity or runtime diagnostic is claimed; no source patch. See GIC profile report.

**2026-12-15 BL8000 GIC KALLSYMS census and API header cleanup (row 66 remains Partial):** Decoded and validated all 168,096 KALLSYMS entries from the factory Image (SHA-256 `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`); census saved as `gic-extension-factory-kallsyms-census-20261215.txt`. The factory API list has no `mt_irq_set_pending_for_sleep`; active-tree search found only its unused header prototype, no definition/caller. Removed the unsupported declaration from `mtk-gic-extend.h`. Header hash `1cdb701b3cea38b1f2fc9b3f160e8c1120ca112fc3185f8265aaa8ceb02e098b`; this removes no compiled behavior. `mt_irq_get_pol*` are likewise absent from factory KALLSYMS and guarded by factory-disabled `CONFIG_MTK_SYSIRQ`. Details and limits: GIC profile report.

**Correction/update, 2026-12-15 — remaining unsupported GIC header prototypes:** A second exact-Image KALLSYMS lookup plus whole-tree caller/definition search found `get_hardware_irq`, `mt_gic_set_priority`, `mt_set_irq_priority`, `mt_get_irq_priority`, FIQ/softirq hooks, and GIC primask declarations only in the active shared header, with no factory symbols or active definitions/callers. Removed those stale declarations and the unused FIQ typedef. Guarded `mt_irq_get_pol*` declarations with their existing `CONFIG_MTK_SYSIRQ` implementation guard; this option is absent from the factory config. Current header SHA-256 `6b9a517b79a130b90a03a8614d8face6ba41024c5a0e1fddbcdf7acddcda31cf`. Lookup artifact: `gic-extension-header-kallsyms-lookup-20261215.txt`. No function-body change or runtime claim.

**2026-12-15 factory GIC CPU-PM/PSCI config correction (row 66 remains Partial):** Embedded factory config enables `CPU_PM` and `ARM_PSCI_FW`; active defconfig had neither line, although arm64 Kconfig selects PSCI and selects CPU_PM when SUSPEND/CPU_IDLE is enabled (`SUSPEND=y` here). Added both exact settings so the defconfig explicitly represents the factory-enabled GIC CPU-PM notifier path. Defconfig SHA-256 `1a70392ba0208cb5350bb96156f74724f942dce9b9484fb854f5fd2231cf3ff2`. No generated config/build; report: `gic-domain-registration-image-source-review-20261215.md`.

**2026-12-15 BL8000 MediaTek cpuidle registration source restoration (row 66 remains Partial):** Factory Image `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35` contains `mtk_cpuidle_driver_init` at `0xffffff8009c7f2c0`, its level-6s initcall, `mtk_cpuidle_pm_drv_probe/remove`, the idle-state handlers at `0xffffff8008e2f704/0xffffff8008e2f754`, and the globals/tables at `0xffffff8009d303e8`, `0xffffff8009f1a3d0`, and `0xffffff8009d31a88`. Saved Ghidra raw/pseudocode/xrefs plus read-only table exports verify per-CPU descriptor allocation/registration and unwind, `-ENODATA` probe behavior, CPU-PM/arm-cpuidle handler branches, callback pointers and the `wfi`/DT match data. The active tree lacked this driver and its config/build wiring; restored `drivers/cpuidle/cpuidle-mediatek.c` using the Xiaomi file as scaffold, added `ARM_MTK_NEW_ARCH_CPUIDLE` Kconfig/Kbuild entries, and enabled the option in candidate defconfig. Factory `CPU_IDLE_GOV_MTK_MENU=y` is still not represented by active source; the `mtk_cpuidle_framework_init()` factory one-instruction stub also remains unmapped to active Kbuild/source. No build/generated config/runtime claim. Details and artifact hashes: `cpuidle-mtk-driver-init-image-source-review-20261215.md`. `image-export-index.json` now has 553 functions / 1796 artifact paths; independent path, size and SHA-256 validation found zero errors. Static audit continues.

**Correction/update, 2026-12-15 — MTK menu governor and notifier closure (row 66 remains Partial):** The immediately preceding cpuidle checklist note is stale on two points. The active source now includes `CPU_IDLE_GOV_MTK_MENU`, its Kconfig/Kbuild entries and candidate defconfig selection; `mtk_cpuidle_framework_init()` maps to the weak one-instruction stub in that source. Factory `init_menu` at `0xffffff8009c7f238` and framebuffer notifier callback at `0xffffff8008e2eb78` have been compared to the restored source. The callback handles only `FB_EVENT_BLANK`: POWERDOWN (4) sets `screen_on=false`, UNBLANK (0) sets it true, and other events/values leave it unchanged; it returns zero. The notifier pointer and CFI callback target agree. The attempted read of uninitialized BSS cannot establish the initial `screen_on` byte. MTK menu policy/state-selection remains open. Focused report: `cpuidle-mtk-driver-init-image-source-review-20261215.md`; raw/pseudocode, xrefs and notifier data exports are now indexed by Image SHA and VA. This is static correspondence, not proof the notifier ran. The retained MTU3 PHY lookup → provider publication → deferred retry source chain is already checked; the exact final LK-mutated FDT and runtime provider-list state are missing only for attributing a historical first defer, not for source parity. Next take a remaining source-verifiable Partial USB/xHCI edge. No build, test, generated config or device operation.

**2026-12-15 MTK menu policy/initialization callback update (row 66 remains Partial):** Closed bounded source comparisons for `menu_reflect` (`0xffffff8008e2f2c0`), `menu_select` (`0xffffff8008e2ec40`), and `menu_enable_device` (`0xffffff8008e2ebf8`) against active `drivers/cpuidle/governors/mtk_menu.c`. `menu_select` is confirmed by the exported `mtk_menu` governor object at `0xffffff8009da4540`, rating 100, and its `.select` CFI pointer `0xffffff80092518b0`; the same table ties `.enable` and `.reflect` to the corresponding callbacks. `menu_select`'s prediction, optional `menu_update`, correction-factor/typical-interval and latency/tick-state selection branches match source at bounded semantic scope. `menu_enable_device` zeroes the per-CPU structure then initializes all 12 correction factors to `1024*8`; its Ghidra Function object/pseudocode/xrefs are absent, but its bounded raw listing and governor `.enable` pointer are retained. The archived project was not modified; targeted exports used a disposable project copy. No discrepancy/source patch or runtime idle behavior is inferred. Details and artifact hashes: `cpuidle-mtk-driver-init-image-source-review-20261215.md`. The saved MTU3 PHY provider/defer/retry source chain remains statically closed; final LK FDT/provider-list runtime state is needed only for a historical first-defer attribution. Continue with the next source-verifiable boot-critical source-closure gap; static only.

Address-index checkpoint after the focused callback exports: **559 functions / 1811 unique artifact paths**, independently validated with zero missing-file, size or SHA-256 errors. Factory Image SHA-256 remains `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.

**2026-12-15 full GIC software-mode initializer comparison (row 66 remains Partial):** Compared factory `irq_sw_mode_init()` at `0xffffff8008be7acc` (factory Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`) using retained raw/pseudocode export `irq-sw-mode-init-ghidra-export-20261215.txt` (SHA-256 `aa82d8989cf9a3ab6eafcb414f04e28a535cff57ba8ad8767c9c9118b5fd7111`) against active `ext_gic/mtk-gic-v3-extend.c:685–710`. The support predicate gate, MCUCFG compatible lookup/resource-0 `of_iomap`, missing-node log-and-continue path, lock initialization, ignored CPU-PM notifier-registration return, and CPUHP state `0xae`/label/callback arguments agree. The notifier's Image per-CPU `cpu_number` read is semantically represented by active arm64 `smp_processor_id()` for the embedded config (`DEBUG_PREEMPT` is off). The negative CPUHP return branch is a warning, not a fatal trap: warning-table flags `0x0901` make the arm64 BRK recoverable; active `WARN_ON(ret < 0)` matches. The authenticated merged FDT contains `mediatek,mcucfg` resource 0 at `<0 0x0c530000 0 0x10000>`. This closes the initializer's bounded static branches; it does not prove mapping/registration success or callback execution. Details and limits: `gic-domain-registration-image-source-review-20261215.md` and `cpuhp-registration-return-image-source-review-20261215.md`. No build, test, config generation, or device operation.

**Correction, 2026-12-15 — xHCI IFRAO ID 51 clock-slot error (row 66 remains Partial):** Supersedes earlier xHCI provider notes that allowed an in-range NULL slot after an individual gate-constructor failure. Factory `clk_mt6877_ifrao_probe()` allocates 63 entries with `mtk_alloc_clk_data()` before table registration; all entries start as `ERR_PTR(-ENOENT)`. xHCI's IFRAO ID 51 is in range. If its constructor fails, the registration loop continues without overwriting the sentinel; if provider publication succeeds, the onecell getter returns `ERR_PTR(-ENOENT)`, which the mandatory `devm_clk_get("sys_ck")` path propagates. A missing provider remains a distinct `-EPROBE_DEFER` branch; a successfully registered clock is the other normal branch. Allocator failure is separate and the onecell getter has no NULL data guard, so it is not an in-range NULL-slot outcome. No runtime provider/slot state or historical #103 result is inferred. Report: `xhci-sys-ck-onecell-slot-image-source-correction-20261215.md`; source functions and exports are linked from the address index. No source code patch, build, test, config generation, or device operation.


**2026-12-15 MTU3 endpoint-layout config provenance correction (row 66 remains Partial):** The old endpoint-layout report said the `CONFIG_ARCH_DMA_ADDR_T_64BIT=y` config was not cryptographically bound to the factory Image. This is superseded: active `scripts/extract-ikconfig` run against `analysis/vendor-artifacts/bl8000/vendor-4.19.Image` (SHA-256 `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`) returned 161,612 bytes whose SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d` exactly matches the retained embedded config and contains `CONFIG_ARCH_DMA_ADDR_T_64BIT=y`. This authenticates the config condition used in the manual `struct mtu3_ep` layout derivation; it does not make `sizeof == 0xd8` a compiler/DWARF proof. No source patch/build/config generation/device operation. Focused addendum: `mtu3-endpoint-field-layout-image-source-review-20261213.md`.


**2026-12-15 MTU3 FIFO bitmap allocation helper closure (row 66 remains Partial):** From factory `mtu3_config_ep` at VA `0xffffff8008ca6030`, the first-fit zero-area allocator call at `0xffffff8008ca60dc` and bitmap setter call at `0xffffff8008ca60fc` were exported with the two internal bit-search helpers in two bounded Ghidra read-only/no-analysis passes. Factory Image hash: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`. `bitmap_find_next_zero_area_off`, `__bitmap_set`, and the `find_next_zero_bit` / `find_next_bit` helper behavior match active `lib/bitmap.c`, `lib/find_bit.c`, and the `mtu3_core.c:24–49` allocation caller at bounded static scope. For the MTU3 call, both alignment inputs are zero; no free run produces `start_bit >= limit`, `-EOVERFLOW`, then endpoint-level `-ENOMEM`. Ghidra labels the helpers `FUN_<address>` and exact KALLSYMS names are absent; source identifiers are inferred from behavior and body logic. Exports: `mtu3-fifo-bitmap-helpers-ghidra-export-20261215.txt`, `mtu3-fifo-bitmap-helpers-ghidra-readonly-20261215.log`, `mtu3-fifo-bit-scan-helpers-ghidra-export-20261215.txt`, `mtu3-fifo-bit-scan-helpers-ghidra-readonly-20261215.log`; focused comparison: `mtu3-fifo-bitmap-allocation-image-source-review-20261215.md`. No mismatch or source patch; no allocation/runtime claim.


**2026-12-15 MTU3 FIFO bitmap release helper closure (row 66 remains Partial):** Followed the reciprocal `mtu3_deconfig_ep()` edge to Image VA `0xffffff8008650cac` at caller `0xffffff8008ca66a4`. Its body was exported read-only/no-analysis with pseudocode, raw instructions and xrefs, then compared with active `__bitmap_clear()` at `lib/bitmap.c:276–295` and `ep_fifo_free()` at `mtu3_core.c:52–70`. The Image/source agree on the base/size guard, start-bit and bit-count calculation, bitmap clear, and clearing FIFO size/segment fields. Focused report: `mtu3-fifo-bitmap-allocation-image-source-review-20261215.md`; export: `mtu3-fifo-bitmap-clear-ghidra-export-20261215.txt`; log: `mtu3-fifo-bitmap-clear-ghidra-readonly-20261215.log`. This completes the bounded allocation/reservation/release helper slice; no discrepancy, source patch, runtime allocation or endpoint claim.


**2026-12-15 xHCI primary-HCD predicate body closure (row 66 remains Partial):** The saved `xhci_run()` body calls `0xffffff8008c8a710` at `0xffffff8008cae6ec` and `0xffffff8008cae710`. The exact KALLSYMS target lookup names it `usb_hcd_is_primary_hcd`; a one-pass Ghidra read-only/no-analysis export filled the prior raw/pseudocode/xref gap. The Image body returns true iff `hcd->primary_hcd` is NULL or equals `hcd`, matching active `drivers/usb/core/hcd.c:2729–2734`; both direct callers are present in xrefs. The former inference-only identity caveat in `xhci-run-primary-shared-image-source-review-20261215.md` is superseded. No mismatch or source patch; this does not establish xHCI run success or interrupt/runtime behavior.

**2026-12-15 xHCI capability page-size selection (row 66 remains Partial):** Factory `xhci_mem_init()` (`0xffffff8008cbb31c`, Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`) was compared using the retained raw listing and Ghidra pseudocode with active `drivers/usb/host/xhci-mem.c:2642–2659`. The Image scans supported-page-size bits 0–15 from `op_regs+8`, warns on an empty bitmap, logs the first supported size, then always selects 4 KiB for HCD allocations; active source matches at bounded semantic scope. No mismatch/source patch. Hardware register contents and successful probe are not established. Details and artifact hashes: `xhci-page-size-selection-image-source-review-20261215.md`. Static only.

**2026-12-15 xHCI maximum-slot CONFIG update (row 66 remains Partial):** Continued the same saved `xhci_mem_init()` export at `0xffffff8008cbb494..0xffffff8008cbb510`. The factory Image takes the low byte of HCS_PARAMS1, preserves CONFIG bits 8–31, writes the slot count into bits 0–7, and uses the observed MMIO read/write barriers. This matches active `xhci-mem.c:2662–2671` and `xhci.h:70–71`. No discrepancy/source patch; register contents and startup outcome remain unknown. Evidence: `xhci-max-slots-config-image-source-review-20261215.md`. Static only.

**2026-12-15 xHCI DCBAA allocation branch (row 66 remains Partial):** Factory `xhci_mem_init()` requests `0x808` bytes, tries `dma_alloc_from_dev_coherent()` then the device/default DMA ops allocator (GFP zone bits cleared, attrs zero), zeroes the result, stores the DMA handle at DCBAA `+0x800`, and programs DCBAAP. Missing/failed allocation reaches the common failure tail. This matches active `xhci-mem.c:2674–2685` plus `dma-mapping.h:522–577` at bounded semantic scope. No runtime backend/address/success or source patch is claimed. Details: `xhci-dcbaa-coherent-allocation-image-source-review-20261215.md`. Static only.

**2026-12-15 xHCI DMA-pool creation (row 66 remains Partial):** Factory `xhci_mem_init()` creates ring-segment, device-context, small-stream and medium-stream pools in that order with parameters `(4096,4096,page_size)`, `(2112,64,page_size)`, `(256,16,0)`, `(1024,16,0)`. It performs pairwise NULL checks after each pair and routes failure to the shared unwind. Active `xhci-mem.c:2696–2718` and `xhci.h` constants match at bounded callsite scope. No runtime allocation outcome/source patch. Report: `xhci-dma-pools-init-image-source-review-20261215.md`. Static only.

**2026-12-15 xHCI command-ring initialization (row 66 remains Partial):** Factory `xhci_mem_init()` calls `xhci_ring_alloc(xhci,1,1,5,0,flags)` (`5 == TYPE_COMMAND`); NULL reaches common failure. Success reads CRCR, retains its low six bits, combines the first segment's 64-byte-aligned DMA address and cycle state, then writes low/high dwords. Active `xhci-mem.c:2721–2737`, `CMD_RING_RSVD_BITS=0x3f`, and `xhci_write_64()` ordering match. No runtime ring/controller outcome or source patch. Details: `xhci-command-ring-init-image-source-review-20261215.md`. Static only.

**2026-12-15 xHCI LPM command allocation callsite (row 66 remains Partial):** Factory `xhci_mem_init()` calls `xhci_alloc_command_with_ctx(xhci,1,flags)`, stores the result, routes NULL to common unwind, and increments `cmd_ring_reserved_trbs` after success. Active `xhci-mem.c:2739–2747` matches, with `true` selecting completion allocation. Callee internals/runtime allocation are not established by this callsite check. No source patch. Details: `xhci-lpm-command-allocation-image-source-review-20261215.md`. Static only.

**2026-12-15 xHCI doorbell offset and event-ring init call (row 66 remains Partial):** Factory `xhci_mem_init()` masks `db_off` with `0xfffffffc`, sets `dba = cap_regs + masked_offset`, then invokes `xhci_event_ring_init()` with `GFP_KERNEL` (`0x6000c0`) and sends nonzero return to common failure. Active `DBOFF_MASK`, pointer arithmetic, GFP definitions and return gate match. Hardware offset/event-ring success is not known; no source patch. Report: `xhci-doorbell-offset-event-ring-init-image-source-review-20261215.md`. Static only.

**2026-12-15 xHCI mem-init success tail (row 66 remains Partial):** Factory Image at `0xffffff8008cbc8a0..0xffffff8008cbc8d8` reads operational `dev_notification` (`op_regs+0x14`), preserves upper 16 bits, sets low-field function-wake bit 1 and returns success. Active `xhci-mem.c:2783–2787` with `DEV_NOTE_MASK=0xffff` and `DEV_NOTE_FWAKE=2` matches. This register is distinct from capability-block `db_off` at the same relative offset. Runtime write/effect is not claimed. Report: `xhci-success-tail-function-wake-notification-image-source-review-20261215.md`; no patch, static only.

**2026-12-15 xHCI command + input-context allocator internals (row 66 remains Partial):** Filled the callee-body gap for factory `xhci_alloc_command_with_ctx` (`0xffffff8008cb84e0`) and its exact `xhci_alloc_command` helper (`0xffffff8008cba05c`) using one saved-project Ghidra 12.2 DEV `-readOnly -noanalysis` pass for raw instructions, pseudocode and ReferenceManager refs, plus a bounded data export of the referenced `kmalloc_caches` slots. For the LPM callsite's `true` argument, factory allocates/initializes the command and completion, creates an input-context descriptor with HCC-selected `0x420/0x840` size, allocates its bytes from the device DMA pool, and unwinds allocated objects on each failure. This matches active `xhci-mem.c:460–480,1738–1779`; the Image specializes the fixed input-context type and inlines both helpers. The selected cache-pointer slots appear zero in the static Image BSS snapshot, so no runtime allocator pointer is inferred. Report: `xhci-command-with-context-allocation-image-source-review-20261215.md`; raw, pseudocode, xrefs and data evidence are indexed by Image SHA-256 + VA. No mismatch or source patch. Runtime allocation/LPM execution remain unknown.

**2026-12-15 xHCI event-ring register success path (row 66 remains Partial):** Reused the retained exact-Image `xhci_event_ring_setup()` raw listing/pseudocode to compare the successful ERST/ERDP programming path with active source and architecture MMIO helpers. Segment count and preserved ERST-size bits, low/high base writes, dequeue pointer construction, DESI preservation/EHB clear, and warning gate match `xhci-mem.c`, `xhci.h`, `io-64-nonatomic-lo-hi.h`, arm64 `readl()`/`writel()`, and `xhci_trb_virt_to_dma()`. The DSB read/write ordering corresponds to source helper expansion; ERST-size accesses remain relaxed. Error unwind is documented separately. No new Ghidra export, mismatch, or patch. Report: `xhci-event-ring-register-programming-image-source-review-20261215.md`. Runtime registers/DMA/hardware response remain unknown.

**2026-12-15 xHCI URB enqueue callback (row 66 remains Partial):** Exported exact factory `xhci_urb_enqueue` body `0xffffff8008cb11c0..0xffffff8008cb179b` from the saved project read-only/no-analysis with raw instructions, pseudocode and ReferenceManager refs. Compared argument/primary-HCD validation, endpoint and HCD-state rejection, TD sizing, `urb_priv` allocation, control maxpacket/evaluate-context branch, lock/state gates, endpoint-type queue dispatch, failure cleanup and return/unlock path with active `drivers/usb/host/xhci.c`. No confirmed mismatch or patch. Pseudocode uses auto-generated names; conclusions were bounded against raw instructions/source. The presence of this callback in the Image does not prove driver binding, runtime URB submission or successful transfer. Report: `xhci-urb-enqueue-image-source-review-20261215.md`; export and config evidence are indexed by Image SHA-256 + VA. Next: inspect the four factory queue-helper bodies reached by the endpoint-type switch, beginning with bulk/interrupt and control/isoc dispatch. Static only.

**2026-12-15 xHCI queue-helper path (row 66 remains Partial):** A single read-only/no-analysis Ghidra batch exported factory bulk (`0xffffff8008cc051c`), interrupt (`0xffffff8008cc03b8`), control (`0xffffff8008cc1268`), isochronous prepare (`0xffffff8008cc1538`) and `prepare_ring` (`0xffffff8008cc1f2c`) bodies, with raw instructions, pseudocode and ReferenceManager refs. Exact identities are confirmed from the Image's 168096-symbol KALLSYMS table. The reviewed bulk TRB/bounce/DMA-map branches, interrupt→bulk delegation, control setup/data/status stages, isochronous frame scheduling/TRB cleanup and ring-state/expansion gates match active `drivers/usb/host/xhci-ring.c` at bounded static scope. The isochronous TD construction is present in the `xhci_queue_isoc_tx_prepare` Image body; the KALLSYMS `xhci_queue_isoc_tx` match is a CFI descriptor, not a separate code entry, so no standalone body identity is claimed. No confirmed mismatch or source patch. Reports/exports/symbol map are indexed by factory Image SHA + VA in `xhci-queue-helpers-image-source-review-20261215.md`. This does not establish runtime binding, ring availability, DMA mapping or USB transfer. Next check `prepare_transfer()` (`0xffffff8008cc0e2c`), shared by bulk/control/isoc paths. Static only.

**2026-12-15 xHCI TD/ring registration helper (row 66 remains Partial):** Exported exact KALLSYMS `prepare_transfer` at `0xffffff8008cc0e2c` from the saved Ghidra project read-only/no-analysis. Image/source match for endpoint-context and stream-ring lookup, missing-ring `-EINVAL`, `prepare_ring()` result propagation, initialization of TD list heads, first-TD `usb_hcd_link_urb_to_ep()` error return, and success insertion into the endpoint TD list plus `start_seg`/`first_trb` stores. The Image's explicit `__list_add_valid()` and guarded pointer stores match active `list_add_tail()` because the embedded factory config has `CONFIG_DEBUG_LIST=y`. Five refs are recorded (four direct calls, one data ref); computed/indirect refs remain outside xref completeness. Evidence: `xhci-prepare-transfer-image-source-review-20261215.md`, Ghidra export and KALLSYMS map. No discrepancy/source patch; no runtime ring/URB outcome. Next inspect the stream-ID-to-ring resolver called by this helper. Static only.
**2026-12-15 MTU3 host-init versus xHCI probe return ownership (USB row remains Partial):** Synthesized retained exact-Image evidence for `mtu3_probe` (`0xffffff8008ca325c`) → `ssusb_host_init` (`0xffffff8008ca533c`) → `of_platform_populate` (`0xffffff8008e73320`) and the existing `device_add`/OF-child-create reviews. For the authenticated non-NULL MTU3 OF root, `of_platform_populate()` ignores per-child creation returns and returns zero. If `device_add()` is reached, it dispatches `bus_probe_device()` whose return type is `void`; a synchronous xHCI probe result therefore does not become the `device_add()` result. This confirms those child-create/probe errors do not explain MTU3's `failed to initialize host` return branch. It does not prove child creation, binding, probe execution, defer/retry, or controller operation. Exact #103 final LK FDT/provider/runtime state remains unknown. Synthesis: `mtu3-host-init-vs-xhci-probe-return-chain-review-20261215.md`; source hashes and reused Image evidence are recorded there. No source patch. Static only.
**2026-12-15 earliest statically evidenced xHCI defer candidate (USB row remains Partial):** Composed retained factory probe order with the authenticated base+overlay FDT and CCF/regulator/IRQ source reviews. xHCI requests `vbus`, `vusb33`, mandatory `sys_ck`, optional clocks, enables supplies/clocks, then requests IRQ 0. The captured child has no direct regulator supply phandles; no static matching map/name was found, so those requests do not show a direct missing-OF-phandle defer path (dynamic alias/map/runtime outcome remains unproven). The first direct DT-provider defer candidate is `sys_ck=<0x45 0x33>` → IFRAO ID 51 `ifrao_ssusb_xhci`: absent provider can return `-EPROBE_DEFER`; failed gate slot under a present provider returns `-ENOENT`; registered slot can supply a handle. Missing GIC domain can defer at the later IRQ lookup. The exact xHCI driver preserves `-EPROBE_DEFER` and driver core can queue/retry conditionally. Initcall order means the child may be depopulated before xHCI driver registration or probed on later attach; no actual first attempt, errno, retry or success is established. Report: `xhci-earliest-static-defer-candidate-image-source-fdt-review-20261215.md`; source references and limits recorded there. No source patch. Static only.
**2026-12-15 current-worktree correction — GIC extension init slice now present (USB/GIC row remains Partial):** The older GIC-domain report described `ext_gic` as missing; current worktree inspection finds untracked `mtk-gic-v3-extend.c`, `mt6853/plat_sw_mode.c`, extension header, and Kconfig/Kbuild wiring. Compared retained factory exports for `mt_gic_ext_init` (`0xffffff8009c76ec8`), `irq_sw_mode_init` (`0xffffff8008be7acc`), support/add/remove callbacks, and CPU-PM notifier with those current files under exact config (`MTK_GIC_V3_EXT=y`, `CPU_PM=y`, `MTK_PLATFORM="mt6853"`, `MTK_SYSIRQ` unset). Checked init and callback branches match at bounded source scope. Factory `brk #0x800` on hotplug registration warning corresponds to `WARN_ON`'s warning-tagged BRK; arm64 handler advances past it. No source patch. The files remain untracked and compile/object parity plus other extension APIs/callers remain open. Report: `gic-extension-init-current-source-revalidation-20261215.md`. Static only.

**2026-12-15 xHCI endpoint-context address helper (row 66 remains Partial):** Exported exact factory xhci_get_ep_ctx at 0xffffff8008cb8038 from the saved Ghidra project read-only/no-analysis (14 instructions, pseudocode, 22 incoming references: 21 direct calls and one data ref). Conditional extra index for input contexts, HCC bit-2 selection of 32/64-byte stride, and final ctx->bytes offset match xhci-mem.c:514–528 and xhci.h context layout/macros. No confirmed mismatch/source patch. Runtime pointer validity, HCC value, probe/bind, and endpoint operation remain unknown. Report/export hashes are recorded in xhci-get-ep-ctx-image-source-review-20261215.md; computed references remain outside the xref view. Next follow one bounded consumer in prepare_transfer() and continue the xHCI transfer chain. Static only.

**2026-12-15 xHCI endpoint-context consumer edge (row 66 remains Partial):** Reused the indexed `prepare_transfer` export (Image VA `0xffffff8008cc0e2c`, export SHA-256 `b6a8c998d4a9d0be65332e959ccea9b6eb755b61cda2038cf4c9d1db5d53b46c`) to verify the call at `0xffffff8008cc0e6c`: x0 is xhci, x1 is loaded from xdev+8 (`out_ctx` in the active structure), and w2 carries ep_index. This matches the active `xhci_get_ep_ctx(xhci, xdev->out_ctx, ep_index)` call. The immediately following stream-ring lookup and NULL-to-`-EINVAL` gate also match source order. No new export, discrepancy, or source patch. Runtime object validity/transfer is not established. Report: `xhci-prepare-transfer-endpoint-context-callsite-review-20261215.md`. Next: continue a source-verifiable boot-path edge; keep #103/runtime attribution non-gating. Static only.

**2026-12-15 xHCI child-create helper missing-facets closure (row 66 remains Partial):** The saved Image had a raw listing and caller/FDT comparison for of_platform_device_create_pdata at 0xffffff8008e72bb8, but no dedicated pseudocode or full ReferenceManager xrefs. Exported only those missing facets from the saved Ghidra project read-only/no-analysis. Four incoming refs were recorded (three direct calls, one data ref); the xHCI child call is at 0xffffff8008e730c8. Pseudocode, raw listing and active drivers/of/platform.c:173–206 agree on the available/OF_POPULATED gates, allocation-failure clear, ignored reserved-memory init return, device_add failure put+flag clear, and success return. This distinguishes registration failure/NULL from a successful device_add followed by driver-probe defer; neither child creation nor probe execution is established at runtime. No mismatch/source patch. Report: of-platform-device-create-pdata-pseudocode-xref-review-20261215.md. Static only.

**2026-12-15 MTU3 initial role-NONE return into probe (row 66 remains Partial):** Reused the retained exact-Image setter listing for `ssusb_role_sw_set` (`0xffffff8008cad678`, Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`; raw SHA-256 `da34154bd47ab580758940b4e7551ee70435221495bc9cdb6b7e6c1c2f5ac6cb`). The factory setter's early op-mode return and common transition epilogue both return zero; active `mtu3_dr.c` matches. On the authenticated OTG/role-switch path, successful registration calls the initial `USB_ROLE_NONE` setter and propagates its return, so this callback cannot produce the caller's `failed to initialize switch` error. The preceding sysfs-group failure is logged and ignored; registration's error pointer remains the return source on this branch. A zero return does not prove its side effects succeeded. Focused note: `mtu3-initial-role-none-return-image-source-review-20261215.md`. No source patch; static only.

**2026-12-15 xHCI IFRAO ID-51 initcall chronology (clock row 67 remains Partial):** The exact Image places `clk_mt6877_init` at level 3s (`0x01cb8368`) immediately before `of_platform_default_populate_init` (`0x01cb8388`); MTU3 and MTK xHCI driver registrations are later at level 6. The authenticated FDT has enabled-by-default direct-root `/syscon@10001000`, compatible `mediatek,mt6877-infracfg_ao`, phandle `0x45`; its source match selects `clk_mt6877_ifrao_probe`. The factory init body passes NULL owner to platform-driver registration; combined with the reviewed built-in default synchronous attach policy, successful default population attempts the provider probe before level-6 USB consumers. Thus initcall timing alone does not explain an absent provider at the later consumer lookup. Driver registration, FDT population, provider-probe or `of_clk_add_provider()` failures remain conditional causes; individual ID 51 gate failure is distinct and yields `ERR_PTR(-ENOENT)` under the corrected IFRAO slot behavior. Report: `xhci-ifrao-provider-before-consumer-initcall-image-fdt-review-20261215.md`; `clk_mt6877_init` indexed by exact Image SHA/address. No source patch or runtime success claim. Static only.

**2026-12-15 IFRAO provider-probe return boundary (clock row 67 remains Partial):** Composed the retained clock-provider and driver-core reviews with current source. `clk_mt6877_probe()` returns a selected IFRAO callback error, but `device_add()` invokes `bus_probe_device()` through a void interface and retains its own registration result. OF population receives the registered device pointer, continues its walk, and returns success; `of_platform_default_populate_init()` ignores that return. Thus an IFRAO provider-probe failure does not abort level-3s OF population, but can leave no clock provider for later USB consumer lookup. A `-EPROBE_DEFER` may be queued separately; hard-error/no-provider state is not a runtime finding. Report and active-source hashes are recorded in `xhci-ifrao-provider-before-consumer-initcall-image-fdt-review-20261215.md`. No source patch. Static only.

**2026-12-15 IFRAO provider defaults rollback input (clock row 67 remains Partial):** The exact IFRAO `of_clk_add_provider()` call invokes `of_clk_set_defaults(node, true)`, but the authenticated merged factory base+DTBO FDT contains no assigned-clock parent/rate properties anywhere. Thus those defaults loops cannot cause the provider-add rollback branch for this captured tree. Provider-record `-ENOMEM` or earlier IFRAO probe/setup errors remain possible; this does not establish a successful provider. Evidence and FDT hash: `xhci-ifrao-provider-before-consumer-initcall-image-fdt-review-20261215.md`. Static only.

**2026-12-15 IFRAO probe masks data-allocation and gate-table setup errors (clock row 67 remains Partial):** Exact `clk_mt6877_ifrao_probe` raw instructions/pseudocode (`0xffffff80086c1cb8`) show that return values from `mtk_alloc_clk_data(63)` and `mtk_clk_register_gates(...)` are not checked; only `of_clk_add_provider()`'s result is returned. If the allocator returns NULL, the gate helper's `-ENOMEM` is ignored and the provider may be published with NULL callback data; the later onecell getter dereferences it. If `syscon_node_to_regmap()` fails with valid clock data, the gate helper's error is ignored, the table remains initialized to `ERR_PTR(-ENOENT)`, and a published provider can give xHCI `-ENOENT` rather than `-EPROBE_DEFER`. The syscon helper lazily calls `of_syscon_register()` on a cache miss, so cache timing alone is not a defer. Active source matches factory behavior; no corrective patch. Report: `mt6877-ifrao-probe-ignored-setup-errors-image-source-review-20261215.md`. Runtime occurrence is unknown. Static only.

**2026-12-15 correction — provider-probe return versus root-child population (clock row 67 remains Partial):** The authenticated FDT places TOP `/syscon@10000000` then IFRAO `/syscon@10001000` as direct root children, not under `/soc`. In active `of_platform_bus_create()`, a clock syscon platform device can be registered even when its synchronous driver probe returns an error because `device_add()` does not propagate `bus_probe_device()`'s void-dispatched probe result. Since the clock node does not match the default bus-match table, this helper returns without recursing into its children or setting `OF_POPULATED_BUS` on that node. The outer `of_platform_populate()` loop ignores that helper result and proceeds to the next root sibling. This corrects the prior report wording that said the clock-node helper walked children/set the flag; neither wording establishes a successful clock probe or provider. Exact source path and hashes are recorded in `xhci-ifrao-provider-before-consumer-initcall-image-fdt-review-20261215.md`. No source patch; static only.

**Correction, 2026-12-15 — TOP xHCI mux guard interpretation (clock row 67 remains Partial):** The earlier note claiming that `MT_CCF_MUX_DISABLE=0` excluded the factory TOP muxes was wrong: it overlooked the `#else` branch. At value 0, the active branch is the gated `MUX_GATE_CLR_SET_UPD` table, including ID 155 `ssusb_xhci_sel`; the exact-Image table comparison confirms 63/63 muxes and 21/21 composites with no mismatch. The source define is restored to `0`, so no source correction remains from that false alarm. Corrected analysis: `mt6877-top-probe-xhci-mux-error-image-source-review-20261215.md`. The separate IFRAO report VA typo is corrected to `0xffffff80086c1cb8`.

**2026-12-15 TOP provider/mux per-entry errors (clock row 67 remains Partial):** The TOP probe ignores the mux registrar's returned status. In the exact factory helper, a per-entry allocation or `clk_register()` error logs and continues without overwriting the onecell slot; ID 155 therefore remains its initial `ERR_PTR(-ENOENT)`. The provider-add attempt still follows. This is separate from xHCI's direct IFRAO ID 51 request; a failed TOP mux may leave the factor's parent unresolved but does not itself establish a direct `-EPROBE_DEFER` from xHCI. The TOP probe also ignores clock-data allocation failure: with successful regmap, the mux loop dereferences NULL; a regmap error returns before that dereference and is ignored by the caller. Active source matches these factory branches. No runtime failure is inferred. Raw instructions exist for TOP probe and mux registrar; saved pseudocode exists for TOP probe and allocator, while mux-helper pseudocode/xrefs are not retained and were unnecessary for the bounded branch. Report: `mt6877-top-probe-xhci-mux-error-image-source-review-20261215.md`. Static only.

**2026-12-15 xHCI IRQ lookup branch cross-check (USB row 66 remains Partial):** The existing `xhci-platform-irq-lookup-image-source-fdt-review-20261215.md` closes the xHCI call at `0xffffff80081179fc` through `platform_get_irq(pdev, 0)`: its OF path returns positive IRQs or `-EPROBE_DEFER` directly; other nonpositive OF errors can fall back to the resource table. The authenticated xHCI tuple `<0 0x81 4>` selects GIC SPI INTID 161, level-high. A negative result is preserved by `xhci_mtk_probe()` through clock cleanup and returned, so the driver core may queue/retry a defer. This lookup is after mandatory `sys_ck`; it is not the earliest xHCI provider-defer candidate. The existing report is sufficient; no duplicate export/report or source patch was needed. Domain registration, IRQ allocation, actual call execution and #103 result remain unknown. Static only.

**2026-12-15 xHCI regulator fallback prerequisite (USB row 66 remains Partial):** The xHCI probe requests `vbus`, then `vusb33`, before `sys_ck`. Neither supply phandle nor a static matching map/name is present in the authenticated factory FDT. A plain `-ENODEV` under full constraints selects the dummy regulator; this is not itself a provider defer. The factory regulator core-initcall invokes `regulator_dummy_init()` before level-6 USB drivers, but successful dummy registration is not established by initcall ordering. If dummy setup fails, its global may remain NULL or become an error pointer, and the normal-get fallback dereferences that pointer without a guard; this is a conditional source failure path, not runtime evidence. Thus the `sys_ck`-first defer ranking is conditional on safe completion of the earlier regulator gets. Details and hashes: `xhci-earliest-static-defer-candidate-image-source-fdt-review-20261215.md`. No source patch or new Ghidra export; static only.

**2026-12-16 allocator/GIC row — `__alloc_pages_nodemask()` instruction-range map:** Reused the retained factory Ghidra 12.2 export (Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`; 1,021 instructions / 99 incoming refs) and catalogued its five body ranges plus the focused source-review windows. Decoded the five instructions omitted from Ghidra body ranges directly from exact Image bytes: `0x83983d0` branches to the common NULL epilogue after the order warning trap; `0x839906c` compares order with 4; `0x8399070` branches below the costly-order limit to the NOFAIL fallback; `0x8399078` rejoins that fallback after its warning trap; `0x8399148` rejoins atomic-bit clearing after its warning trap. The latter was already covered by the 2026-12-13 report. These bounded continuations match active `mm/page_alloc.c:4351–4391` and entry guard `4453–4460`; no mismatch or source patch. Exact bytes/decode: `page-alloc-nodemask-unowned-instruction-gaps-20261216.s`; coverage map and limits: `page-alloc-nodemask-instruction-coverage-map-image-source-review-20261216.md`. This closes the missing raw-instruction facets only, not full instruction-to-source parity, allocator/GIC runtime outcome, or compiled-object/layout parity. The row remains Partial. Static only; no build/test/config/device/boot/flash.

**2026-12-16 allocator retry reserve-selection slice (same Partial allocator/GIC row):** Exact factory caller instructions `0x83987f4–0x8398888` and pseudocode were reused from the saved export. The inline `__gfp_pfmemalloc_flags()` branches, optional alloc-context nodemask reset, retry `get_page_from_freelist()` call, and `!can_direct_reclaim` / `PF_MEMALLOC` no-page gates match active `mm/page_alloc.c:3987–4003,4248–4283`; adjacent `wakeup_kswapds()` is already reviewed separately. No source discrepancy or patch. Report: `page-alloc-retry-reserve-flags-and-direct-reclaim-gate-image-source-review-20261216.md`. This is a bounded semantic slice; it proves no runtime task flags, page result, reclaim, or GIC IRQ outcome. Static only.

**2026-12-16 allocator initial slowpath retry setup (same Partial allocator/GIC row):** Reused the retained Image raw listing/pseudocode to compare the cpuset sequence-cookie read (`0x83984cc`, loop `0x83985d4–0x83985ec`), compiler-inlined `gfp_to_alloc_flags()` (including the non-contiguous RT/in-interrupt arm at `0x8398714–0x8398728`), `first_zones_zonelist()` result gate, kswapd walk, and first adjusted-flag freelist call (`0x8398618`) with active `mm/page_alloc.c:4168–4201`, `include/linux/cpuset.h:133–139`, `include/linux/gfp.h`, and `include/linux/mmzone.h:1014–1020`. The cpuset key is factory KALLSYMS `cpusets_pre_enable_key` at `0xffffff800a16d898`; read-seqcount/yield behavior matches the active inline. No mismatch or patch; runtime flags/sequence/zone/page are unknown. Report: `page-alloc-slowpath-initial-retry-setup-image-source-review-20261216.md`. Static only.

**2026-12-16 allocator slowpath local predicates (same Partial allocator/GIC row):** Factory `__alloc_pages_nodemask()` assignments at `0xffffff8008398410–0xffffff80083984c8` and their direct later uses match the active source: costly-order bit, compaction retry ceiling (16 or 4), costly+`__GFP_NORETRY` branch predicate, combined no-retry exit condition, RT/atomic allocation flags and CMA migration-class selection. Comparison uses the retained Image listing/pseudocode and active `mm/page_alloc.c`/flag definitions; no new Ghidra query, mismatch or patch. Report: `page-alloc-slowpath-local-predicates-image-source-review-20261216.md`. Runtime state and full function/object parity remain unproven; row remains Partial. Static only.

**2026-12-16 allocator retry-state initialization (same Partial allocator/GIC row):** Factory `__alloc_pages_nodemask()` converges after its first direct-compaction decision at `0xffffff8008398744`, initializes zero retry counters and the default or async compact priority, then enters the `__GFP_KSWAPD_RECLAIM` gate at `0x839875c`. This matches `mm/page_alloc.c:3914–3926,4168–4171,4222–4244` at bounded scope; the wakeup helper and following reserve path are covered separately. No discrepancy, new Ghidra query, or patch. Report: `page-alloc-slowpath-retry-state-init-image-source-review-20261216.md`. Static only; wider row remains Partial.

**2026-12-16 dynamic reserved-memory nodes without Image callbacks (row 3 remains Partial):** Authenticated factory FDT children `mediatek,consys-reserve-memory` and `mediatek,gps-reserve-memory` have size-only, no-`reg` dynamic definitions with alignment, `alloc-ranges` and `no-map`. Neither compatible occurs in the factory Image 14-row callback table. The Image still runs generic size allocation before the callback lookup; on success its `no-map` allocator branch removes the range from ordinary memblock memory, while no vendor-specific callback state is initialized. Active `drivers/of/fdt.c`, `drivers/of/of_reserved_mem.c`, and `arch/arm64/mm/init.c` match this bounded flow. No physical allocation result is inferred; no source patch. Report: `reserved-memory-consys-gps-generic-allocation-image-fdt-review-20261216.md`. Static only.

**2026-12-16 factory Wi-Fi shared-DMA pool edge (row 3 remains Partial):** The authenticated FDT defines `wifi-reserve-memory` as a dynamic `shared-dma-pool` (`no-map`, size `0xf20000`, alignment `0x1000000`, phandle `0x9e`) and `/wifi@18000000` (`mediatek,wifi`) references it with `memory-region = <0x9e>`. In the exact Image's ordered shared-pool callbacks, CMA first rejects this node because `reusable` is absent; the arm64 DMA callback then accepts the non-reusable node because its `CONFIG_ARM`-only no-map check is absent and stores `rmem_dma_ops`. The Image's generic OF platform-device path calls `of_reserved_mem_device_init_by_idx(dev, node, 0)` and ignores its return, so this phandle can reach the reserved-memory device-init path if the device is populated and allocation/setup succeeded. Active `kernel/dma/contiguous.c`, `kernel/dma/coherent.c`, `drivers/of/platform.c`, and `drivers/of/of_reserved_mem.c` match the reviewed behavior. No runtime allocation, device creation, proprietary Wi-Fi driver consumption, or binding is inferred; the active reconstruction tree has no vendor driver source matching this compatible. Report: `reserved-memory-wifi-shared-dma-pool-image-fdt-review-20261216.md`; retained Image/source evidence is cross-linked from the address index. No new Ghidra export or patch. Static only.

**2026-12-16 ADSP share dynamic reservation (row 3 remains Partial):** The authenticated FDT's `reserve-memory-adsp_share` node has compatible `mediatek,reserve-memory-adsp_share`, `no-map`, size `0x1000000`, alignment `0x10000`, and alloc range `[0x40000000,0x80000000)`; it has no `reg` or phandle. The exact factory 14-row callback table and active source contain no matching compatible, so this node follows the generic dynamic allocation path and has no vendor callback in the reviewed tree. The FDT's `adsp_common` `adsp-rsv-*` properties and `adsp_core0.system` tuple are separate inputs and do not provide a phandle edge to this reserved node; no ADSP consumer/use is inferred. Active generic scan/allocation/dispatch source matches. Report: `reserved-memory-adsp-share-generic-only-image-fdt-review-20261216.md`. No mismatch, patch, runtime allocation, or firmware-consumption claim. Static only.

**2026-12-16 GPS reserved-memory phandle with no callback ops (row 3 remains Partial):** In the authenticated FDT, `/gps@18c00000` references `gps-reserve-memory` by phandle `0x9f`; the dynamic node has `mediatek,gps-reserve-memory`, `no-map`, size/alignment `0x100000`, and bounded alloc range. The exact Image's 14-row table has no matching callback. If generic allocation succeeds and the platform-device path reaches the indexed helper, it resolves the record but returns `-EINVAL` at the missing-ops/device-init gate; `of_platform_device_create_pdata()` ignores that return and continues to `of_device_add()`. This is source-level behavior, not proof of device creation or GPS operation. Active generic sources match, but the active tree has no source matching `mediatek,mt6877-gps` or the reserved-memory compatible. No source patch is justified without the missing vendor consumer path. Report: `reserved-memory-gps-phandle-no-callback-image-fdt-review-20261216.md`. Static only.

**2026-12-16 Wi-Fi coherent-pool device callback and constructor (row 3 remains Partial):** Exact factory `rmem_dma_device_init$6cccb959f482fa40583b19b482fd37b8` (`0xffffff80082c4d64`) and `dma_init_coherent_memory()` (`0xffffff80082c490c`) were exported from the retained Ghidra project in read-only/no-analysis mode. The callback's lazy pool creation, error propagation, `use_dev_dma_pfn_offset` store and conditional `dev->dma_mem` assignment match active `kernel/dma/coherent.c`; the constructor's zero-size/map/allocation failures, descriptor layout and cleanup also match. The first two `rmem_dma_ops` pointer slots are retained as Image bytes and resolve to the callback CFI thunks. This closes the callback-body edge for the Wi-Fi shared-DMA pool only; allocation/device state, vendor Wi-Fi consumer behavior and broader reserved-memory closure remain unproven. Report: `rmem-dma-device-init-and-coherent-pool-image-source-review-20261216.md`; evidence is indexed at both factory addresses. No source patch. Static only.

**2026-12-16 allocator retry kswapd dispatch (allocator/GIC row remains Partial):** Reused the retained raw listing for factory `__alloc_pages_nodemask()` (`0xffffff800839815c`) to compare retry-loop addresses `0xffffff800839875c–0xffffff80083987f8`. The Image gates the inline zonelist wake walk on `__GFP_KSWAPD_RECLAIM`, filters according to the allocation context's nodemask, suppresses repeated dispatch for zones sharing a `zone_pgdat`, and passes zone/GFP/order/high-zone arguments to `wakeup_kswapd()`. Active `wake_all_kswapds()` and the retry label match. Callee behavior and `__next_zones_zonelist()` are separately reviewed; this addendum closes the caller's retry-loop slice only. No runtime kswapd/reclaim/page result is inferred; no discrepancy or source patch. Report: `page-alloc-retry-wake-all-kswapds-image-source-review-20261216.md`. Static only.

**2026-12-16 allocator cpuset pressure gate before reclaim (same Partial allocator/GIC row):** Exact Image bytes at `0xffffff800839888c–0xffffff8008398898` load `cpuset_memory_pressure_enabled` at `0xffffff8009d73308`, branch around the helper when zero, and call `__cpuset_memory_pressure_bump` otherwise. The address is derived from ADRP/LDR instruction bytes and corroborated by the exact KALLSYMS entry; the saved Ghidra text operand for ADRP is inconsistent and was not relied on. With factory `CONFIG_CPUSETS=y`, active `cpuset_memory_pressure_bump()` in `include/linux/cpuset.h` has the same global test and conditional call. No discrepancy or patch. This does not establish the runtime global value or that reclaim runs. Report: `page-alloc-cpuset-memory-pressure-gate-image-source-review-20261216.md`. Static only.

**2026-12-16 CFI runtime/module-source restoration (compiler/build row remains Partial):** Added active `kernel/cfi.c`, `include/linux/cfi.h`, `struct module::cfi_check` after `num_syms`, module load/free shadow hooks, and `obj-$(CONFIG_CFI_CLANG) += cfi.o`. Factory Image observations at `0xffffff80083728f8` (`update_shadow`), `0xffffff8008372ab8`/`0xffffff8008372b68` (shadow callbacks), `0xffffff8008372bc8` (`__cfi_slowpath`) and `0xffffff8008372d08` (`__cfi_check_fail`) support this source slice; checker pointer is stored at `module+0x108`. Placement after `num_syms` agrees with source-layout arithmetic under the captured config's Android KABI reserves, but is not a compiler/DWARF proof. Xiaomi Ruby is generic API/algorithm comparison only. Exact neighbor ordering is bounded by the saved call windows. LTO/CFI Kconfig and Android Clang 11.0.1 ThinLTO/CFI flags and exclusions remain missing, so do not mark build/config closure complete. Details/hashes: `cfi-module-lifecycle-image-source-gap-review-20261215.md`. `git diff --check` passes; no build/test/config generation/device/boot/flash.
