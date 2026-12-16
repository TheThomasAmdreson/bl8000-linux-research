# Factory GICv3 domain registration and source comparison — 2026-12-15

**Current-worktree status correction (2026-12-15):** The extension files and
Kconfig/Kbuild wiring described as missing later appeared in the active tree
as untracked source. The bounded init/software-mode/callback revalidation is
in `gic-extension-init-current-source-revalidation-20261215.md`; it supersedes
the “still need a source-level reconstruction” statement below for those
checked functions only. Other extension APIs and source/build closure remain
open.

## Scope and artifact identity

This review closes the static factory-Image path from `init_IRQ()` through the
`arm,gic-v3` OF match and the IRQ-domain creation call. It also records one
confirmed missing vendor extension in the active reconstruction. It does not
claim that a particular boot executed each callback.

- Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`
- SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`
- Image base: `0xffffff8008080000`
- Ghidra project: `analysis/vendor-artifacts/bl8000/ghidra-project/bl8000-vendor-4.19-corrected.gpr`
- FDT text artifact: `factory-stock-merged-fdt-dtc-20261213.dts`, SHA-256
  `46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`
- Active source hashes: `arch/arm64/kernel/irq.c`
  `d8827d833f0d689d27d982941e1719cc233d6c7196761501f17316b99294f543`;
  `drivers/irqchip/irqchip.c`
  `b23038e159a9347b92097ed95e6a832387e686874ee1d02fc48c78fb016a186f`;
  `drivers/of/irq.c`
  `c999bbf4870a39cf990960662c85acc04b57b92d4c5a650ac876cceaf0a5aebb`;
  `drivers/irqchip/irq-gic-v3.c`
  `77e2ebd3ba9a3966f9adfbc6b553f8d88aba30b94569beb1a80ca5de4982eb4d`.

All new Ghidra reads used the saved project with `-readOnly -noanalysis`.
Exports and their current facets are listed in `image-export-index.json`.

## Exact factory path

1. The retained `start_kernel` listing calls `init_IRQ` at
   `0xffffff8009c2c8c8` (`init_IRQ`) from call site
   `0xffffff8009c2a7b4`. The focused Ghidra export independently records that
   incoming call. Factory `init_IRQ()` at `0xffffff8009c2c8c8` calls
   `of_irq_init` at `0xffffff8009c83888`, passing the table address
   `0xffffff8009d36800`. It then checks the architecture IRQ handler and
   reaches the panic call if the handler pointer is zero. This matches the
   active `arch/arm64/kernel/irq.c:init_IRQ()` → `irqchip_init()` →
   `of_irq_init(__irqchip_of_table)` source path; the small `irqchip_init()`
   wrapper is folded into the factory caller.
2. Factory table bytes at `0xffffff8009d36800` contain the compatible string
   `arm,gic-v3` at offset `+0x40`. The pointer at `+0xc0` is
   `0xffffff8009254c6c`. Its first branch lands at
   `0xffffff8009c22afc`, exact KALLSYMS symbol `gicv3_of_init`. The authenticated
   merged FDT contains a root `interrupt-controller` with
   `compatible = "arm,gic-v3"` and three interrupt cells. Thus the factory
   table has a matching GICv3 initialization callback for this FDT node.
3. Factory `gicv3_of_init()` at `0xffffff8009c22afc` maps distributor region
   0, validates its GIC version, reads `#redistributor-regions` (default 1),
   allocates region descriptors, then for each redistributor calls
   `of_address_to_resource(node, i + 1, ...)` and `of_iomap(node, i + 1)`. It
   reads `redistributor-stride` (default 0) and calls
   `gic_init_bases()` at `0xffffff8009c22d40` with the distributor mapping,
   redistributor list/count/stride and `node->fwnode`. Errors unwind mappings
   and allocations. On success it populates PPI partitions, conditionally sets
   up KVM information, calls `mt_gic_ext_init()` at `0xffffff8009c76ec8`, and
   returns zero.
4. Factory `gic_init_bases()` at `0xffffff8009c22d40` calls
   `__irq_domain_add()` at `0xffffff80082b5010` with the GICv3 domain ops and
   GIC state as host data, stores the returned domain, sets the wired bus
   token, allocates per-CPU redistributor state, and checks allocation
   failures. The same function later calls `set_handle_irq()` and initializes
   GIC state. The active source's corresponding body is
   `drivers/irqchip/irq-gic-v3.c:gic_init_bases()` at line 1071; it creates the
   tree with `irq_domain_create_tree()`, updates the bus token, and sets the
   architecture handler. This matches the retained factory listing and the
   earlier bounded SPI mapping review.

The factory callback is named `gicv3_of_init`; the active tree names its
GICv3 callback `gic_of_init` at line 1273. Their reviewed control flow matches
through distributor/redistributor mapping, `gic_init_bases`, PPI population,
conditional KVM setup, and error cleanup. The different symbol spelling alone
is not treated as a behavioral discrepancy.

## Confirmed active-source gap

Factory `gicv3_of_init()` unconditionally calls `mt_gic_ext_init()` after the
GICv3 domain and PPI setup succeed. That call is absent from the active
`drivers/irqchip/irq-gic-v3.c`, and the active tree contains no corresponding
`drivers/misc/mediatek/ext_gic` source directory. The factory helper at
`0xffffff8009c76ec8` searches for an `arm,gic-v3` node, maps register regions
0 and 1, invokes `irq_sw_mode_init()` at `0xffffff8008be7acc`, derives and
stores an interrupt-line limit from distributor `GICD_TYPER`, and logs
success. Its error paths return `-EINVAL`, but the caller does not test this
return value. `irq_sw_mode_init()` in turn discovers `mediatek,mcucfg`, maps
its first resource, initializes software-mode state and registers CPU-hotplug
callbacks. The callback bodies and shared globals are not yet source-closed.

This is a confirmed static omission in the active tree, but this report makes
no partial source edit: restoring only the call without reconstructing the
extension and its CPU-hotplug dependencies would leave the source incomplete.
Next trace `irq_sw_mode_init()`'s predicate, callbacks, table/data references,
and the remaining `mt_gic_ext_init()` resources against the factory Image;
then restore the smallest complete source unit. No source patch was made in
this review.

## Limits

The `init_IRQ` position is before the normal initcall levels in factory
`start_kernel`, so the GIC domain-creation opportunity precedes MTU3/xHCI
driver initcalls. This is static ordering only. It does not establish that the
LK-passed final FDT selected this node, that mappings succeeded at runtime,
or that any specific xHCI probe executed. If `of_irq_init()` finds a matching
controller but its callback fails, it clears that node's populated flag and
continues; `init_IRQ()`'s missing-handler panic is a separate guard. No pstore
or attempt-#103 behavior is used as a source-parity criterion.

## Exports

- `gic-domain-registration-function-export-20261215.txt`: pseudocode and raw
  instructions for factory `init_IRQ`, `gic_of_init` (GICv2 symbol),
  `__gic_init_bases`, and GICv3 `gic_init_bases`.
- `gic-domain-registration-xrefs-20261215.txt`: exact incoming/outgoing
  ReferenceManager edges for those four functions.
- `gicv3-of-table-bytes-full-20261215.txt` and
  `gicv3-of-table-bytes-20261215.txt`: focused table bytes; full export reaches
  the callback pointer.
- `gicv3-of-callback-pointer-bytes-20261215.txt`: bytes at the pointer and
  named GICv2 CFI entry.
- `gicv3-of-init-callback-export-20261215.txt` and
  `gicv3-of-init-callback-xrefs-20261215.txt`: factory GICv3 callback body and
  references.
- `mt-gic-ext-init-ghidra-export-20261215.txt` and
  `mt-gic-ext-init-ghidra-xrefs-20261215.txt`: missing extension body and
  references.
- `irq-sw-mode-init-ghidra-export-20261215.txt` and
  `irq-sw-mode-init-ghidra-xrefs-20261215.txt`: first CPU-hotplug/software-mode
  dependency, still open for full source reconstruction.

The address index after these exports contains 531 functions and 1762 unique
artifact paths. Independent path, size, and SHA-256 validation found zero
errors; the recorded factory Image hash matches the binary.


## CPU hotplug and CPU-PM callback dependency closure (2026-12-15)

The saved read-only exports now close the callbacks registered by factory
`irq_sw_mode_init()` at `0xffffff8008be7acc`:

- `irq_sw_mode_support()` at `0xffffff8008be7ca8` is exactly `return 1`.
- `add_cpu_to_prefer_schedule_domain()` at
  `0xffffff8008be79a4` and `remove_cpu_from_prefer_schedule_domain()` at
  `0xffffff8008be7a38` both test that predicate and that the mapped MCUCFG
  base at `0xffffff800a5ee970` is nonzero. Under a raw spinlock stored at
  `0xffffff800a5ee978`, they read/modify/write MCUCFG offset `0xaa88`,
  setting or clearing bit `(cpu & 31)` respectively. Both return zero even
  when the predicate/base gate skips the register operation.
- Factory notifier `gic_sched_pm_notifier()` at
  `0xffffff8008be7b94` reads `cpu_number` at
  `0xffffff8009d3b028`. For `CPU_PM_ENTER` (event 0) it clears that CPU bit;
  for `CPU_PM_EXIT` (event 2) it sets the bit; other events return notifier
  value 1 without a register update. It uses the same predicate, base and
  lock. The constants are named by active `include/linux/cpu_pm.h`.
- The 96-byte object at `0xffffff8009e866c8` contains the callback pointer
  `0xffffff8009265c94`; its CFI thunk branches to the callback above. The
  notifier registration call is at `0xffffff8008be7b20`, passing notifier
  chain `0xffffff800a171c00` (`cpu_pm_notifier_chain`). The CPU-hotplug
  registration call is at `0xffffff8008be7b48`, state `0xae`, label
  `irq_sw_mode:online`, start callback `0xffffff800926549c` and teardown
  callback `0xffffff8009265434`. Their function bodies are the exported
  add/remove routines above. Registration failure logs and reaches a
  breakpoint; it is not returned to the GIC caller.

Active-tree comparison: no definitions for the predicate, callbacks, shared
MCUCFG mapping/lock or vendor notifier were found in the reconstruction tree.
`drivers/misc/mediatek/base/power/spm_v4/mtk_idle.c` calls
`remove_cpu_from_prefer_schedule_domain()` and
`add_cpu_to_prefer_schedule_domain()` around `go_to_rgidle()` (lines 1345 and
1357), but their implementations are absent. This is a confirmed source
closure gap, not evidence that the callback ran on a phone.

The authenticated merged FDT GIC node has one redistributor region and
`reg = <0 0x0c000000 0 0x40000 0 0x0c040000 0 0x200000>`. In the main GICv3
initializer, resource indices 0 and 1 are distributor and redistributor; the
extension repeats those lookups and stores mappings at globals
`0xffffff800a5ee960` and `0xffffff800a5ee980`. It also maps `mediatek,mcucfg`
resource 0 at `0xffffff800a5ee970`. The extension reads `GICD_TYPER` at
distributor offset 4 and stores `min(((TYPER & 0x1f) << 5) | 0x1f, 0x3fb)`
at `0xffffff800a5ee968`. This mapping interpretation is supported by the
main callback plus the factory FDT tuple; final LK-mutated FDT selection is
not established here.

This closes the exact callback bodies and resource-index mapping, but not a
complete source restoration: the hotplug state/API declarations, lock and
global definitions, vendor directory wiring, and exact integration unit still
need a source-level reconstruction. No source was changed in this pass.

Additional exports: `irq-sw-mode-cpu-hotplug-ghidra-export-20261215.txt`,
`irq-sw-mode-cpu-hotplug-ghidra-xrefs-20261215.txt`,
`gic-sched-pm-notifier-ghidra-export-20261215.txt`,
`gic-sched-pm-notifier-ghidra-xrefs-20261215.txt`,
`irq-sw-mode-notifier-table-ghidra-bytes-20261215.txt`, and
`gic-extension-pm-notifier-kallsyms-20261215.txt`.


## Factory GIC-extension config and active API consumers (2026-12-15)

The gzip IKCONFIG extracted from the hashed factory Image contains
`CONFIG_MTK_GIC_EXT=y` and `CONFIG_MTK_GIC_V3_EXT=y` (config SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`). In the active reconstruction, these Kconfig symbols are
absent; `drivers/misc/mediatek/Kconfig` does not source an ext-GIC Kconfig,
`drivers/misc/mediatek/Makefile` has no ext-GIC object directory, and
`include/linux/irqchip/mtk-gic-extend.h` is missing despite active includes.
This is a confirmed config/source/Kbuild closure gap for the Image-backed
extension.

The active-source include/callsite census also shows that the missing shared
interface is consumed beyond early GIC init: active SPM sleep code calls
`mt_irq_mask_all`, `mt_irq_unmask_for_sleep_ex`, and `mt_irq_mask_restore`;
I2C and CMDQ code call `mt_irq_dump_status`; the factory-Image-confirmed
`add_cpu_to_prefer_schedule_domain` and
`remove_cpu_from_prefer_schedule_domain` bracket `go_to_rgidle()`. These
callers identify required API names only. Their factory bodies/arguments and
behavior are not closed by the current GIC callback exports.

The Xiaomi tree supplies a matching header/Kconfig/Makefile naming pattern,
but its SoC-specific register definitions and broad helper implementations
are not used as BL8000 behavior evidence. Because the active shared header has
multiple consumers and both extension options are enabled by the factory
IKCONFIG, adding only the boot callback implementation would leave a knowingly
incomplete source unit. No active source patch was made in this pass.

Next static action: inventory the active header consumers and factory Image
KALLSYMS/functions needed by the enabled `MTK_GIC_V3_EXT` branch, then recover
only bodies confirmed in the BL8000 Image and define a complete source/Kconfig/
Kbuild unit. The fixed CPUHP state and exact callback behavior remain as
recorded above.


## Enabled MTK GIC API body pass (2026-12-15)

A single read-only/no-analysis Ghidra session exported the available
functions and xrefs for the active-source API consumers. Exact KALLSYMS names
and entry VAs, all tied to the Image SHA-256 above:

- `mt_irq_unmask_for_sleep_ex` `0xffffff8008be75e8`: calls `irq_to_desc(virq)`;
  a NULL descriptor reaches a diagnostic and `brk #0x800`; hwirq values below
  16 log and return. Otherwise it writes bit `1 << hwirq` to the corresponding
  GICD_ISENABLER word at distributor base + `0x100 + ((hwirq >> 3) &
  0x1ffffffc)`, with store/full barriers. Active SPM calls it with
  `SPM_IRQ0_ID`.
- `mt_irq_mask_all` `0xffffff8008be6fe8` has no Ghidra Function object, so
  pseudocode and a function-scoped xref list are unavailable. The raw range
  shows a NULL argument returns `-1`; otherwise 12 GICD_ISENABLER words
  (`+0x104..+0x130`, step 4) are saved at structure offsets `+8..+0x34`, and
  the 12 matching GICD_ICENABLER words (`+0x184..+0x1b0`) are written with
  all bits set. The structure's word at offset `+4` is not accessed by these
  routines. Sentinels `0xf1f1f1f1` / `0xf2f2f2f2` are stored at offsets 0 /
  `0x38`.
- `mt_irq_mask_restore` `0xffffff8008be7204` likewise has no Ghidra Function
  object. The raw range checks the pointer and both sentinels, returns `-1`
  when invalid, otherwise reads 12 saved words from structure offsets
  `+8..+0x34`, writes them back to GICD_ISENABLER `+0x104..+0x130`, and
  returns zero. The accessed layout spans `0x3c` bytes including the two
  sentinel words; the intermediate word at `+4` is skipped.
- `mt_irq_dump_status_buf` `0xffffff8008be773c` and
  `mt_irq_dump_status` `0xffffff8008be7938` are exported with pseudocode and
  recorded refs. The buffer helper looks up the IRQ descriptor, formats the
  GIC enable/group/priority/sensitivity/pending/active/target fields, and on
  failed secure-call status writes a bounded diagnostic string. The wrapper
  allocates/frees a temporary buffer and routes the resulting text to the
  factory logging helper. This is diagnostic behavior, not a GIC init gate.

The active tree has no corresponding extension implementation. The current
export closes key API bodies but not every symbol used under the factory
`MTK_GIC_EXT` / `MTK_GIC_V3_EXT` configuration, nor the hardware-specific
register semantics in all branches. For the two mask helpers, direct incoming
callers are not resolved by Ghidra's Function model; the range export records
visible instruction refs, and the index marks xrefs partial. Do not infer the
number or execution of runtime callers from those exports.

Saved exports: `mtk-gic-extension-api-ghidra-export-20261215.txt`,
`mtk-gic-extension-api-ghidra-xrefs-20261215.txt`,
`mtk-gic-extension-api-address-ranges-ghidra-export-20261215.txt`, and
`mtk-gic-extension-api-restore-xrefs-20261215.txt`.


Index checkpoint after the GIC API export: **540 functions / 1,773 unique
artifact paths**, with independent path/size/SHA-256 validation reporting zero
errors. The two mask helper pseudocode facets remain explicitly missing
(`mt_irq_mask_all`, `mt_irq_mask_restore`); their saved raw ranges include the
visible instruction-level references.

## Donor-source comparison for pending and mask helpers (2026-12-15)

Compared the retained BL8000 Image raw ranges with the candidate helper source
in `sources/linux-4.19.191-kernel110-platform-base` and the older
`sources/bl8000-linux-4.19` tree. These source trees are comparison material,
not the authority for the active reconstruction.

The mask helpers match at the bounded behavior reviewed here. The source
`struct mtk_irq_mask` has a header at offset 0, an unused `mask0` word at +4,
`mask1..mask12` at +8..+0x34, and footer at +0x38. Both source implementations
read 12 enable words at GICD `+0x104..+0x130`, clear the corresponding 12
words at `+0x184..+0x1b0`, and restore those 12 saved values. This agrees with
the Image listing. An earlier count in this report said 13 words and included
`+0x134/+0x1b4`; that count was wrong and is corrected above. The raw Image
range is the basis for this correction.

The pending and sleep wrappers expose concrete donor-source deltas that must
be fixed in any reconstruction. Factory `mt_irq_get_pending()` at
`0xffffff8008be7368`, `mt_irq_set_pending()` at `0xffffff8008be751c`,
`mt_irq_unmask_for_sleep_ex()` at `0xffffff8008be75e8`, and
`mt_irq_mask_for_sleep()` at `0xffffff8008be76c0` resolve virqs via
`irq_to_desc()` and take a diagnostic/`brk #0x800` path if the descriptor is
absent. The candidate wrappers use `virq_to_hwirq()`, whose header fallback
uses `WARN_ON()` and returns `INTID_INVALID` instead. For valid descriptors,
the observed hwirq and register paths agree at the reviewed scope.
Additionally, factory `mt_irq_set_pending_hw()` at `0xffffff8008be7484`
checks the hwirq against the Image's `num_gic_irqs` global before writing
ISPENDR; the candidate helper writes without that check.

Factory `mt_irq_dump_status_buf()` at `0xffffff8008be773c` also calls the
`irq_to_desc` CFI entry and traps on a missing descriptor. Its raw body checks
the output buffer, then reads GICD_IIDR through `GIC_DIST_BASE` without the
candidate's `IS_ERR_OR_NULL(dist_base)` early-return branch. The candidate's
guard is therefore not Image behavior. Exact KALLSYMS resolves the shared CFI
target `0xffffff800924f598` as `irq_to_desc.cfi_jt`; lookup is saved in
`irq-to-desc-cfi-target-kallsyms-20261215.txt`.

The active reconstruction still has only the weak zero-return
`mt_irq_get_pending()` fallback in `ccci_util_dummy.c`, not this missing
extension unit. These comparisons establish source-reconstruction
requirements, not a runtime call, missing descriptor, or GIC-map failure.

## IRQ target-mask helper comparison (2026-12-15)

Factory `mt_get_irq_gic_targets()` is at `0xffffff8008be6e48` in Image
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`. The
saved Ghidra export contains raw instructions, pseudocode and an exact-entry
ReferenceManager record. Its direct incoming reference is a DATA reference
from `0xffffff80092c8ed8`; this does not resolve indirect users.

Compared with the candidate function at lines 82–131 in
`sources/linux-4.19.191-kernel110-platform-base/drivers/misc/mediatek/ext_gic/mtk-gic-v3-extend.c`
and the matching older BL8000 source snapshot, the bounded behavior agrees:

- For INTIDs below 32, select the current CPU bit.
- For SPIs, read `GICD_IROUTER` at distributor `+0x6000+INTID*8`.
- If the IRM/“any CPU” bit is set, form the low-CPU mask from the possible-CPU
  count; otherwise form the target CPU bit from Aff1*4+Aff0.
- Clear the output cpumask and set only selected CPUs present in
  `cpu_possible_mask`.

The candidate source therefore supplies a useful reconstruction pattern for
this function, corroborated by the BL8000 Image. It is not evidence that the
helper ran on-device. A bounded source search found no definition or named
callsite in the active reconstruction; indirect registration/call behavior
remains unverified. No source patch was made because the extension's complete
API and configuration/build integration are still being reconciled.

Saved evidence: `mt-get-irq-gic-targets-ghidra-export-20261215.txt` and
`mt-get-irq-gic-targets-ghidra-xrefs-20261215.txt`.

## Refreshed evidence index

After adding the `mt_get_irq_gic_targets()` evidence record, the address index
contains 548 functions and 1,778 unique artifact paths. Independent path,
size, and SHA-256 validation found zero errors. Factory Image SHA-256 remains
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.

No source patch was made: the active tree has no extension unit to correct,
and the complete API/Kconfig/Kbuild dependency closure remains under review.
Next, reconcile every enabled Image API against the candidate source bodies
and exact Image configuration, then add the complete source unit with only
Image-supported behavior.

## Active-tree `mt_irq_get_pending()` linkage recheck (2026-12-15)

Correction to the earlier “only weak fallback” statements in this report and
the checklist: the current active tree contains the strong implementation at
`drivers/misc/mediatek/ext_gic/mtk-gic-v3-extend.c:277–294`; the weak zero
fallback remains separately at
`drivers/misc/mediatek/ccci_util/ccci_util_dummy.c:58–62`. The active
`bl8000_initramfs_defconfig` sets `CONFIG_MTK_GIC_EXT=y` and
`CONFIG_MTK_GIC_V3_EXT=y`. Parent Kbuild descends into `ext_gic/`, and its
Makefile includes `mtk-gic-v3-extend.o` for V3 EXT. The dummy Makefile also
includes its weak-object container. Under the normal kernel ELF weak/strong
symbol rules, the strong GIC definition is expected to satisfy callers in
preference to the weak stub. This is a source/Kbuild/config conclusion only;
no object or final link was produced, so actual symbol resolution is not
claimed.

The saved Image export at `0xffffff8008be7368` shows the strong behavior:
resolve virq with `irq_to_desc`, trap on a NULL descriptor, derive hwirq,
select redistributor for IDs below 32 or distributor otherwise, then test
the corresponding ISPENDR bit. Active source lines 277–294 express the same
branch and bit calculation. Image xrefs include a direct call at
`0xffffff800894ec7c`; active `modem_sys1.c:511` contains the corresponding
named caller. The Image hash is
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`; active
extension-source hash is
`5d59fc50ceba6f2785bc096d3ed72271c8a361b1447a9bd373a43746f235f55b`, and
defconfig hash is
`134518be71c442e5ba577ca105755676b9e754e3eee9107d0c80b72e0f2e9e0c`.

No source patch was needed for this function. The earlier stale statement
that the active source has no strong implementation is superseded. The other
pending/sleep APIs, mask helpers, complete enabled-unit closure and final
link remain open; no runtime modem IRQ or pending state is inferred.

## `mt_irq_get_pending_vec()` raw-range comparison (2026-12-15)

Compared the retained exact-Image raw range for
`mt_irq_get_pending_vec()` at `0xffffff8008be73fc` with active
`drivers/misc/mediatek/ext_gic/mtk-gic-v3-extend.c:296–325`. Ghidra did not
create a Function object at this entry, so evidence is bounded raw
instructions, the saved address-range export and its entry DATA reference at
`0xffffff80092c8f00`; there is no pseudocode or complete function xref set.

The checked branches agree: start IRQ below 32 selects the current CPU's
redistributor plus `0x10000`; otherwise the distributor is used. The Image
aligns the starting bit to a 32-bit word, reads one ISPENDR word when aligned,
and for a nonzero bit offset combines the current word shifted right with the
next word shifted left by `32 - offset`. The active source computes the same
`reg`, `MSB_num`, adjacent-word addresses and OR result. No source patch was
needed. This confirms the bounded register-window algorithm, not runtime
pending bits, caller execution, or out-of-range behavior beyond the inspected
instructions. Image SHA-256 remains
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.

## `mt_irq_get_pending_hw()` raw-range comparison (2026-12-15)

Compared the retained Image raw range for `mt_irq_get_pending_hw()` at
`0xffffff8008be7308` with active
`drivers/misc/mediatek/ext_gic/mtk-gic-v3-extend.c:261–275`. Ghidra has no
Function object at the entry; the retained evidence is the raw instruction
range and a DATA reference from `0xffffff80092c8ef0`, without pseudocode or a
complete call-xref set.

The Image uses the current CPU redistributor plus `0x10000` for hwirq <32 and
the distributor otherwise; it computes the 32-bit bit mask, selects the
ISPENDR word by `hwirq >> 5`, and tests the pending bit at offset `+0x200`.
The active helper uses the equivalent modulo/division arithmetic and
`GIC_DIST_PENDING_SET` offset. No source discrepancy or patch was found.
This verifies the bounded register-read algorithm only, not runtime pending
state or a callsite.


## Pending and sleep mask API body pass (2026-12-15)

The next batched saved-project Ghidra pass exported the seven remaining
KALLSYMS entries in this API cluster, using the exact factory Image
SHA-256 recorded above.

- `mt_irq_get_pending_hw` `0xffffff8008be7308` has no Function object. Its raw
  range selects per-CPU redistributor for hwirq < 32 and distributor otherwise,
  then tests the corresponding GICD/GICR_ISPENDR bit (`+0x200`).
- `mt_irq_get_pending` `0xffffff8008be7368` calls `irq_to_desc(virq)` and checks
  the descriptor's hwirq against the same pending register. hwirq < 32 uses
  `GIC_REDIST_BASE + cpu_number * 0x20000 + 0x10000`; other IDs use
  `GIC_DIST_BASE`. The descriptor-absent branch logs and reaches a breakpoint.
  Active `ccci_util_dummy.c` has only a weak implementation returning zero;
  factory Image has a strong KALLSYMS body. This is a confirmed active-source
  behavior gap for the API, independent of whether the modem caller runs.
- `mt_irq_get_pending_vec` `0xffffff8008be73fc` has no Function object. Its raw
  range reads the aligned pending word and, when the requested start ID is not
  32-bit aligned, combines adjacent words to return a 32-bit window beginning
  at that bit. It uses the same redistributor/distributor split.
- `mt_irq_set_pending_hw` `0xffffff8008be7484` and
  `mt_irq_set_pending` `0xffffff8008be751c` set the selected ISPENDR bit. The
  first takes hwirq directly; the second resolves virq through `irq_to_desc`.
  Both compare the ID to the stored maximum (`num_gic_irqs`), log and return
  when it exceeds that maximum, and use the per-CPU redistributor path for IDs
  below 32. The descriptor-absent branch in the virq wrapper logs and breaks.
- `mt_irq_unmask_for_sleep` `0xffffff8008be7664` takes hwirq directly, rejects
  IDs below 16, and writes the bit to GICD_ISENABLER (`+0x100`).
  `mt_irq_mask_for_sleep` `0xffffff8008be76c0` takes virq, resolves hwirq,
  applies the same <16 gate, and writes GICD_ICENABLER (`+0x180`).

These operations are observed Image semantics; they are not evidence that any
particular interrupt was pending, enabled, or changed at runtime. Active-source
search found only the weak `mt_irq_get_pending()` fallback implementation
(returning 0), a direct modem caller, and a declaration—but no call—for
`mt_irq_unmask_for_sleep()`. The other hardware/vector set-pending helpers
have no active source callsites in the bounded source search. Absence of a
source callsite does not prove the factory Image functions were dead code.

For `mt_irq_get_pending_hw` and `mt_irq_get_pending_vec`, Ghidra has no
Function objects; raw range and entry-reference evidence is saved, and
pseudocode/xrefs remain partial. The five other functions have pseudocode, raw
instructions, and saved-project direct ReferenceManager records. All xrefs are
partial because direct references do not exclude computed or indirect use.
Exports: `mtk-gic-pending-sleep-api-ghidra-export-20261215.txt`,
`mtk-gic-pending-sleep-api-ghidra-xrefs-20261215.txt`, and
`mtk-gic-pending-sleep-api-address-ranges-ghidra-export-20261215.txt`.

## Factory config and MT6853 platform override cross-check

The embedded factory config records `CONFIG_MTK_PLATFORM="mt6853"`,
`CONFIG_MTK_GIC_EXT=y`, `CONFIG_MTK_GIC_V3_EXT=y`, `CONFIG_CPU_PM=y`, and
`CONFIG_ARM_PSCI_FW=y`. The candidate ext-GIC Kbuild selects
`mtk-gic-v3-extend.o` under `CONFIG_MTK_GIC_V3_EXT` and selects the platform
subdirectory named by `CONFIG_MTK_PLATFORM`. Its MT6853
`plat_sw_mode.c:6–8` strong `irq_sw_mode_support()` returns 1, matching the
factory Image body at `0xffffff8008be7ca8`; the generic weak fallback returning
0 is overridden in that candidate layout. This corroborates the CPUHP/PM path
selection recorded earlier, while still not proving a runtime callback ran.

The exact factory config has no assignment for `CONFIG_MTK_SYSIRQ`,
`CONFIG_FAST_CIRQ_CLONE_FLUSH`, or `CONFIG_FIQ_GLUE`; those conditional API
branches are not established as enabled for this Image and are excluded from
the current MTK_GIC_V3_EXT reconstruction scope. Reconfirm them if a
provenance-matched configuration supplies different values.

The active reconstruction still lacks the ext-GIC Kconfig source, Makefile
entry, platform source directory, and shared header. The candidate wiring is
useful as a structural pattern, but active integration remains open until the
enabled function bodies and caller interface are all reconciled to Image.

## BL8000 IRQ software-mode register branch and active reconstruction (2026-12-15)

Rechecked factory `add_cpu_to_prefer_schedule_domain()` at
`0xffffff8008be79a4` and `remove_cpu_from_prefer_schedule_domain()` at
`0xffffff8008be7a38` using the retained Image SHA-256
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`, the
read-only Ghidra export `irq-sw-mode-cpu-hotplug-ghidra-export-20261215.txt`,
and the exact embedded config `factory-image-ikconfig-embedded-20261215.config`
(SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`).

Both Image functions first require `irq_sw_mode_support() == 1` and a
nonzero mapped MCUCFG base. On the surviving branch they take the shared lock,
read MCUCFG `+0xaa88`, set or clear one bit, and unlock. The `LSL W10,W10,W19`
instruction uses the low five shift bits for a 32-bit ARM64 shift, which
corroborates the decompiler's `(cpu & 31)` expression. The adjacent saved
KALLSYMS lookup resolves the lock calls at `0xffffff8009242b58` and
`0xffffff8009242cac` to `_raw_spin_lock` and `_raw_spin_unlock`.

The earlier donor-branch concern is narrowed: although the embedded config
has `# CONFIG_MACH_MT6853 is not set`, it has `CONFIG_MACH_MT6877=y`; the
candidate's grouped branch includes `CONFIG_MACH_MT6877` and therefore also
selects `+0xaa88` for that exact config. So this is **not** a confirmed
candidate/Image mismatch. The active reconstruction now states the
BL8000-confirmed offset directly and uses `1U << (cpu & 31)` in
`sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/ext_gic/mtk-gic-v3-extend.c:609–645`;
its SHA-256 after this edit is
`da6a9aa302691323caf7200c808fb52b4be421d53275d38d87da4af8ecf6e836`. This
removes unrelated donor SoC conditionals from this recovered constant; under
the embedded factory config the register offset remains the same.

Limits: this closes only the register-selection and bit-selection source
edge. It does not prove the callback ran, MCUCFG mapping succeeded, or that
the register had any particular runtime value. The broader extension unit,
enabled API callers and source/Kconfig/Kbuild closure still need their own
Image-backed review; no compile or runtime validation was performed.

## Active wrappers: direct IRQ-descriptor resolution (2026-12-15)

The saved Image exports show that `mt_irq_unmask_for_sleep_ex()` at
`0xffffff8008be75e8`, `mt_irq_mask_for_sleep()` at
`0xffffff8008be76c0`, and `mt_irq_dump_status_buf()` at
`0xffffff8008be773c` call the exact Image CFI entry
`0xffffff800924f598` (`irq_to_desc.cfi_jt`). On a null descriptor each logs
through the Image diagnostic helper and reaches `brk #0x800`. On a valid
descriptor, the first two load `irq_data.hwirq`, reject IDs below 16, and
write the selected GICD enable-set (`+0x100`) or enable-clear (`+0x180`)
word. The dump helper resolves hwirq before its null-output-buffer check,
then reads GICD_IIDR and continues into the SMC dump path.

The active reconstruction previously routed all three virqs through
`virq_to_hwirq()`. They now explicitly use `irq_to_desc()`, take
`gic_irq(&desc->irq_data)`, and preserve the dump helper's descriptor-before-
buffer check order at `drivers/misc/mediatek/ext_gic/mtk-gic-v3-extend.c:407–495`.
The dump body has no distributor-null early return, consistent with the
reviewed Image branch. Updated source SHA-256:
`18724899b76362a008cf0b4b0e5ea11e7ccdf4d113bc3584a275a35414188613`.

The source uses `BUG_ON(!desc)` as the fatal missing-descriptor guard. This
preserves a trap-class failure rather than the donor's `WARN_ON()`/invalid-ID
fallback, but exact Image diagnostic text and instruction-for-instruction
trap construction are not claimed. For the ordinary valid-descriptor path,
the lookup result, hwirq, threshold, register selection and output-null order
are aligned with the reviewed Image control flow. Static only; no claim that
these helpers ran or that any register changed at runtime. Evidence:
`mtk-gic-extension-api-ghidra-export-20261215.txt`,
`mtk-gic-pending-sleep-api-ghidra-export-20261215.txt`, and
`irq-to-desc-cfi-target-kallsyms-20261215.txt`.

## `mt_gic_ext_init()` active-source parity recheck (2026-12-15)

Rechecked factory `mt_gic_ext_init()` at `0xffffff8009c76ec8` using the saved
raw instructions/pseudocode in `mt-gic-ext-init-ghidra-export-20261215.txt`
against the now-present active reconstruction at
`sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/ext_gic/mtk-gic-v3-extend.c:712–757`.
The reviewed branches agree: find the `arm,gic-v3` node; map/store resource
0 as distributor and resource 1 as redistributor; accept non-ERR_PTR values
(including NULL, matching the Image's `CMN x0,#0xfff` range test); call
`irq_sw_mode_init()` only after both mappings pass; then read GICD_TYPER at
`GIC_DIST_BASE + 4`, compute `((TYPER & 0x1f) << 5) | 0x1f`, cap at
`0x3fb`, store `num_gic_irqs`, and return zero. The node/mapping failures
log and return `-EINVAL`. The factory caller's ignored return is separately
recorded in the domain-registration review.

The active `CONFIG_MTK_SYSIRQ` extra-resource branch is not included in the
factory-enabled comparison: the exact embedded Image config has no assignment
for that option. Updated source SHA-256 after this and the wrapper edits is
`18724899b76362a008cf0b4b0e5ea11e7ccdf4d113bc3584a275a35414188613`.
This verifies the helper's static source/control-flow edge only. It does not
prove a particular final LK FDT was selected, either `of_iomap()` succeeded
at runtime, or an interrupt descriptor was created on the phone.

## Correction: CPU-hotplug registration warning is recoverable (2026-12-15)

The earlier subsection titled “CPU-hotplug registration failure branch
correction” misclassified the factory `brk #0x800` as fatal and changed the
active guard from `WARN_ON` to `BUG_ON`. That interpretation was wrong. The
factory Image has `CONFIG_GENERIC_BUG=y`; its relative `__bug_table` entry for
the BRK at `0xffffff8008be7b88` is at file offset `0x1f4eb88`, with flags
`0x0901` (`BUGFLAG_WARNING` set). `arch/arm64/kernel/traps.c:778–789` handles
that warning trap by skipping the BRK and resuming. The preceding
`printk(CUT_HERE)` and warning-flagged BRK are the `WARN_ON` path. Restored
`WARN_ON(ret < 0)` in the active `irq_sw_mode_init()` at
`sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/ext_gic/mtk-gic-v3-extend.c:708`.
Current source SHA-256 is
`18724899b76362a008cf0b4b0e5ea11e7ccdf4d113bc3584a275a35414188613`.

This means the factory logs a warning on a negative registration return and
continues out of `irq_sw_mode_init()`; it does not prove that the registration
failed or succeeded at runtime. The `BUG_ON` change is superseded and must not
be treated as current reconstruction behavior. Evidence: retained
`irq-sw-mode-init-ghidra-export-20261215.txt`, exact Image warning-table decode
in `cpuhp-warning-bug-table-entry-decode-20261215.txt`, and active arm64 trap
source. No build or device operation was performed.

## `mt_get_irq_gic_targets()` data-pointer follow-up (2026-12-15)

The saved Ghidra export already contained raw instructions, pseudocode and a
single incoming DATA reference to factory `mt_get_irq_gic_targets()` at
`0xffffff8008be6e48`. To resolve that reference, one `-readOnly -noanalysis`
pass queried the existing `bl8000-vendor-4.19-corrected` project for the
referenced address and adjacent pointer bytes; no Image import or reanalysis
was requested. Exports:
`mt-get-irq-target-data-xref-ghidra-export-20261215.txt` and
`mt-get-irq-target-data-window-ghidra-export-20261215.txt`.

At `0xffffff80092c8ed8`, Ghidra reports an 8-byte pointer datum and the
little-endian bytes `48 6e be 08 80 ff ff ff`, which decode to
`0xffffff8008be6e48`. A 96-byte window beginning at `0xffffff80092c8e78`
and a second beginning at `0xffffff80092c8ed8` show a consecutive run of
pointer-sized entries targeting the factory GIC helper bodies from
`0xffffff8008be65d4` through `0xffffff8008be773c`. Ghidra's saved analysis
reports no direct xref to the data cell itself. The sequence therefore
confirms a stored function-pointer value, but its owner, lookup/use mechanism
and runtime invocation remain unresolved.

Rechecked active `mt_get_irq_gic_targets()` at
`sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/ext_gic/mtk-gic-v3-extend.c:83–132` against the retained function export. It is already present in the active reconstruction; the earlier checklist wording saying there was no active definition is superseded. The bounded Image/source behavior agrees: INTIDs below 32 select the current CPU; SPIs read GICD_IROUTER, derive all-CPU or Aff1*4+Aff0 target bits, clear the output mask, and set only bits in `cpu_possible_mask`. No source patch was needed. Current extension source SHA-256 is
`5d59fc50ceba6f2785bc096d3ed72271c8a361b1447a9bd373a43746f235f55b`.

This closes the pointer bytes and active function body only. It does not
identify a consuming source object/callsite, prove that the function is called,
or establish runtime IRQ affinity. The exact factory Image SHA-256 remains
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
The address index now records these data/xref exports under the same
Image-hash/address key; it contains 548 functions and 1,781 unique artifacts.
Independent file-path, byte-size and SHA-256 validation found zero errors.

## Active GIC extension Kconfig/Kbuild closure (2026-12-15)

The exact embedded Image config (`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`)
sets `CONFIG_MTK_GIC_EXT=y`, `CONFIG_MTK_GIC_V3_EXT=y`,
`CONFIG_MACH_MT6877=y`, and `CONFIG_MTK_PLATFORM="mt6853"`. The active
`bl8000_initramfs_defconfig` had the latter two values but omitted both GIC
extension selectors, which would leave the reconstructed Image's GIC extension
out of the declared candidate config. Added both exact factory settings. The
defconfig SHA-256 is now
`134518be71c442e5ba577ca105755676b9e754e3eee9107d0c80b72e0f2e9e0c`.

Static source wiring is present and forms the expected path: the Mediatek
Kconfig sources `ext_gic/Kconfig`; `MTK_GIC_V3_EXT` selects `MTK_GIC_EXT`;
the Mediatek Makefile descends into `ext_gic/` for the base symbol; its
Makefile selects `mtk-gic-v3-extend.o` for V3 and the platform directory named
by `CONFIG_MTK_PLATFORM`; that selects `mt6853/plat_sw_mode.o`. The GICv3
initializer calls `mt_gic_ext_init()` under `CONFIG_MTK_GIC_V3_EXT`, after
PPI population and optional KVM setup, matching the retained Image call
ordering. This establishes source-level selection/wiring, not a resolved
candidate `.config`, link order or compiled-object result.

The imported `MTK_GIC_EXT` entry retains `depends on !MTK_GIC`, but no
`config MTK_GIC` definition was found in the active tree and the embedded
factory config has no `CONFIG_MTK_GIC` assignment. The active 4.19 Kconfig
implementation resolves an absent name to `S_UNKNOWN` in `sym_lookup()`
(`scripts/kconfig/symbol.c:837`); `sym_calc_value()` sets unknown symbols'
tristate value to `no` (`symbol.c:356`), and `expr_calc_value()` returns that
value for a symbol reference (`scripts/kconfig/expr.c:1040`). Therefore
`!MTK_GIC` evaluates true in this tree; this dependency does not block the
factory-enabled extension. This closes the selector-gating question from
source semantics, without claiming whether the parser emits a non-fatal
diagnostic or what a generated candidate `.config` contains. No config was
generated.

## `mt_irq_set_pending()` virq wrapper comparison (2026-12-15)

Compared factory `mt_irq_set_pending()` at `0xffffff8008be751c` with active
`drivers/misc/mediatek/ext_gic/mtk-gic-v3-extend.c:382–405`. The Image resolves
the descriptor through `irq_to_desc`, reaches `brk #0x800` if it is NULL,
extracts hwirq, reports/returns when `hwirq > num_gic_irqs`, then chooses the
per-CPU redistributor for IDs below 32 or the distributor otherwise and sets
the ISPENDR bit. Active source expresses the same control-flow and
register-address calculation; its `writel()` uses the same arm64 `dsb st`
barrier path described above. No patch was needed for this wrapper.

The saved incoming ReferenceManager item at `0xffffff80092c8f10` is a DATA
table reference, not a callsite. Thus the function body is source-reconstructed
at bounded scope, but no runtime caller or IRQ state is inferred. Image hash
is `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.

## Factory KALLSYMS census and unsupported header prototype (2026-12-15)

Decoded the factory Image's complete 168,096-entry KALLSYMS name/address
tables with `analysis/scripts/extract_bl8000_kallsyms.py`. The extractor
validated the observed symbol count and recomputed marker offsets before
writing `gic-extension-factory-kallsyms-census-20261215.txt`. Image
SHA-256 is `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`;
census SHA-256 is
`ab6dde3c49d09bf03ffc10f0f5f77cf6e88c75afe7a10e0e212ac32d4218df9a`.

The census lists the factory GIC helper entries already reviewed in this
report, including both pending reads/writes, sleep mask helpers, mask
save/restore and status dumps. It has no `mt_irq_set_pending_for_sleep`
symbol. A source-tree search finds that name only as a declaration at
`include/linux/irqchip/mtk-gic-extend.h:57`, with no implementation or
caller. Removed that unsupported declaration; updated header SHA-256 is
`1cdb701b3cea38b1f2fc9b3f160e8c1120ca112fc3185f8265aaa8ceb02e098b`. This
removes an unreferenced interface unsupported by the factory symbol inventory
and does not change compiled code because there was no definition or use.

The census also contains no `mt_irq_get_pol*` symbols; their current source
is guarded by `CONFIG_MTK_SYSIRQ`, which is not set by the embedded factory
config, so those bodies are outside this factory-enabled build scope. This is
not a blanket claim that every absent header prototype should be removed;
only the specific unreferenced `mt_irq_set_pending_for_sleep` declaration
was corrected here.

## Remaining public GIC-header declaration census (2026-12-15)

Used the full-table extractor again for the remaining GIC-header external
names. `gic-extension-header-kallsyms-lookup-20261215.txt` is tied to the
same factory Image hash and confirms Image symbols for `mt_gic_ext_init`,
`irq_sw_mode_init`, and `mt_get_irq_gic_targets`, while finding no factory
symbols for `get_hardware_irq`, `mt_gic_set_priority`, `mt_set_irq_priority`,
`mt_get_irq_priority`, `request_fiq`, `irq_raise_softirq`, `gic_set_primask`,
or `gic_clear_primask`. Whole-tree search showed the latter names only in the
GIC extension header, without implementation or active caller. Removed those
unsupported unreferenced declarations and the now-unused local FIQ callback
typedef. The FIQ prototypes were also under `CONFIG_FIQ_GLUE`, which the
embedded factory config does not select. `mt_irq_get_pol*` remain implemented
only under `CONFIG_MTK_SYSIRQ`; their header declarations are now guarded by
the same option, absent in the factory config. Current header SHA-256 is
`6b9a517b79a130b90a03a8614d8face6ba41024c5a0e1fddbcdf7acddcda31cf`.

These header edits remove only unreferenced declarations or align declaration
visibility with the existing implementation guard. They do not reconstruct
or alter a factory runtime function body. Other generic constants and
conditionally compiled helpers were left for separate review.

## Sleep-manager IRQ enable/disable helpers (2026-12-15)

Compared factory `mt_irq_unmask_for_sleep()` at `0xffffff8008be7664` and
`mt_irq_mask_for_sleep()` at `0xffffff8008be76c0` against active
`drivers/misc/mediatek/ext_gic/mtk-gic-v3-extend.c:434–476`. The direct-hwirq
enable helper rejects IDs below 16, writes the corresponding GICD_ISENABLER
word at `+0x100`, and completes with a full-system barrier. The virq disable
helper resolves `irq_to_desc`, traps on a missing descriptor, extracts hwirq,
uses the same `<16` rejection, writes GICD_ICENABLER at `+0x180`, then applies
the full-system barrier. Active source has these same branches and offsets.
Its `writel()` supplies `dsb st`, followed by explicit `mb()` → `dsb sy`,
matching Image barrier order. No source patch was needed in this pass.

Image references for both entries are DATA references from the nearby API
table; they do not prove invocation. This comparison reconstructs the helper
bodies only and establishes no sleep transition, interrupt enable state, or
runtime use.

## GIC status-dump helper and wrapper comparison (2026-12-15)

Rechecked factory `mt_irq_dump_status_buf()` at `0xffffff8008be773c` and
`mt_irq_dump_status()` at `0xffffff8008be7938` against active
`mtk-gic-v3-extend.c:478–570` and the embedded factory config. The saved
Image pseudocode/raw export and active source agree on descriptor lookup
before the NULL-buffer return; GICD_IIDR product-ID check; SMC function ID
`0xc2000201` and IRQ argument; negative-SMC-status diagnostic; and decoding
of enable, group, priority, sensitivity, pending, active and target-mask
fields. The Image chooses target bits 14 or 15 based on product ID 2; active
header constants encode shift 24 and product ID `0x2`, and source uses the
same target selection. `CONFIG_MTK_SYSIRQ` is not set by the embedded config,
so the optional polarity output is outside the factory-enabled branch.

The wrapper's Image control flow allocates an 0x800-byte temporary buffer,
calls the formatter, logs only a non-NULL returned pointer, then frees the
buffer; active source has the corresponding `kmalloc(2048, GFP_ATOMIC)`,
conditional `pr_notice`, and `kfree`. This is branch/semantic correspondence,
not exact format-string byte parity or evidence the diagnostic ran. No source
patch was needed. Xrefs from the saved exports are direct-reference records;
they do not exhaust computed callers. Factory Image SHA-256 remains
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.

## Active `mt_irq_mask_all()` / restore body closure (2026-12-15)

Compared the retained Image raw ranges at `0xffffff8008be6fe8` and
`0xffffff8008be7204` with active `mtk-gic-v3-extend.c:178–259` and
`include/linux/irqchip/mtk-gic-extend.h:33–52`. Both Image entries lack Ghidra
Function objects, so this is a raw-instruction-to-source comparison. The
active code saves exactly 12 distributor enable words at `+0x104..+0x130`
into struct offsets `+8..+0x34`, leaving the `mask0` slot at `+4` untouched;
it clears the matching 12 words at `+0x184..+0x1b0`. It stores header/footer
sentinels at offsets 0 / `+0x38`. Restore rejects NULL or either bad sentinel,
then writes those same 12 saved words to the enable-set bank. The 12-word
count and skipped `mask0` agree with the exact Image range; previous report
text that counted 13 words is superseded. Active `readl`/`writel` and final
`mb()` barrier path align with the observed load/store barrier sequence at
bounded source-semantic scope. No source patch was needed.

The saved Image entry references are DATA-table references, not callsites.
Active SPM sources call the APIs, but these active source callsites do not
prove equivalent factory runtime invocation or arguments. No actual IRQ mask
state or suspend path is inferred.

## `mt_irq_set_pending_hw()` Image/source comparison (2026-12-15)

Compared factory `mt_irq_set_pending_hw()` at `0xffffff8008be7484` with active
`drivers/misc/mediatek/ext_gic/mtk-gic-v3-extend.c:362–380`. The function has
saved pseudocode, raw instructions and direct-reference records. The Image
checks `hwirq > num_gic_irqs`, reports and returns on that branch, otherwise
selects redistributor for IDs below 32 or distributor for the rest, computes
the ISPENDR word/bit and writes at `+0x200`. Active source has the same bound
condition, split, and store. The Image's `dsb st` before the write is
represented by active `writel()` through arm64 `__iowmb()` → `wmb()` →
`dsb(st)` (`arch/arm64/include/asm/io.h:126,157`;
`arch/arm64/include/asm/barrier.h:37–39`). No source patch was needed.

The saved incoming ReferenceManager entry is a DATA reference from
`0xffffff80092c8f08`; it does not identify a callsite. This comparison
therefore closes the function-body branch at source-semantic scope, not
runtime use or pending-state change. Image SHA-256 remains
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.

## Factory CPU-PM/PSCI selectors in active defconfig (2026-12-15)

Cross-checking the enabled notifier path against the active defconfig found
that the embedded factory config has `CONFIG_CPU_PM=y` and
`CONFIG_ARM_PSCI_FW=y`, while the active defconfig did not spell either out.
The active arm64 Kconfig selects `ARM_PSCI_FW` unconditionally and selects
`CPU_PM` when `SUSPEND` or `CPU_IDLE` is enabled; this defconfig already has
`SUSPEND=y`. Added the two exact factory settings adjacent to the GIC EXT
selectors so the declared defconfig states the Image-enabled callback path
explicitly. Current defconfig SHA-256:
`1a70392ba0208cb5350bb96156f74724f942dce9b9484fb854f5fd2231cf3ff2`.
No config was generated, so this is a source defconfig correction, not a
resolved `.config` or build result.

## Full `irq_sw_mode_init()` initialization branch comparison

Compared the retained exact-Image Ghidra raw listing and pseudocode for
`irq_sw_mode_init()` at `0xffffff8008be7acc` with the active
`drivers/misc/mediatek/ext_gic/mtk-gic-v3-extend.c:685–710`. Factory Image
SHA-256 is
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; raw /
pseudocode export SHA-256 is
`aa82d8989cf9a3ab6eafcb414f04e28a535cff57ba8ad8767c9c9118b5fd7111`.

The checked branches agree:

1. The function calls `irq_sw_mode_support()` and returns after the unsupported
   diagnostic unless the result is exactly 1. Factory config/Kbuild select
   the MT6853 platform object, whose strong override returns 1; the same
   extension source also defines a weak zero-return fallback. Normal
   strong-over-weak ELF resolution is expected, but no linked candidate was
   produced to verify the final binding.
2. It looks up `mediatek,mcucfg`. If found, it calls `of_iomap(node, 0)` and
   stores the returned pointer in `MCUSYS_BASE_SWMODE`; if absent, it logs and
   continues with the zero-initialized global. The authenticated merged FDT
   (`factory-stock-merged-fdt-dtc-20261213.dts`, SHA-256
   `46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858`)
   contains this compatible at `mcucfg@0c530000`, with resource 0
   `<0 0x0c530000 0 0x10000>`. The function itself does not test the mapping
   result; the registered callbacks separately skip the MMIO operation when
   the stored pointer is zero.
3. It initializes the shared lock, registers the CPU-PM notifier, and ignores
   that registration call's return, matching the active wrapper call and
   factory order. The factory embedded config enables `CPU_PM`, `SMP`, and
   `HOTPLUG_CPU`; with `DEBUG_PREEMPT` disabled, the active arm64
   `smp_processor_id()` macro reads the same per-CPU `cpu_number` used by the
   Image notifier at `0xffffff8009d3b028`.
4. It registers CPU-hotplug state `0xae` with label `irq_sw_mode:online`,
   `add_cpu_to_prefer_schedule_domain` and
   `remove_cpu_from_prefer_schedule_domain`, using the no-callbacks API shape.
   A negative return prints the warning separator then reaches Image BRK
   `0xffffff8008be7b88`; the exact `__bug_table` entry has warning flag
   `0x0901`, so arm64 resumes after the BRK. Active source uses
   `WARN_ON(ret < 0)`, matching this recoverable warning branch. Callback
   bodies and MCUCFG bit operation are separately reviewed above.

The only caller xref is the `mt_gic_ext_init()` call at
`0xffffff8009c76f58`; the other recorded incoming reference is a function
pointer/data-table reference. This comparison closes the function's static
branch/order mapping, not successful runtime MMIO mapping, notifier
registration, hotplug registration, callback execution, or final LK FDT
selection. CPU-hotplug helper internals were subsequently exported and
compared in `cpuhp-registration-return-image-source-review-20261215.md`.
No build, test, config generation, or device action was performed.
