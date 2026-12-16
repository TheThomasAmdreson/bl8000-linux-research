# MTK IOMMU main ISR audit — initial control-flow pass (2026-12-03)

## Identity, ABI and pointers

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Exact Image symbol: `mtk_iommu_isr`, entry
  `0xffffff800873aae0` (file offset `0x006baae0`)
- CFI callback thunk: `0xffffff800926eee0`
- Function boundary from adjacent KALLSYMS symbol:
  `0xffffff800873aae0..0xffffff800873b90c`
- ABI: `w0 = irq`, `x1 = dev_id`; return is `irqreturn_t`
- Candidate source:
  `drivers/iommu/mtk_iommu_v2.c::mtk_iommu_isr()` (starts near line 1272)
- Exact Image listing:
  `mtk-iommu-isr-stock-disassembly-20261203.s`, SHA-256
  `3d9ca8beccdc617e555ca08549cb4126baa46c81fe1e709bc23579da97f18493`
- Symbol/global navigation index:
  `mtk-iommu-stock-symbol-index-20261203.txt`

## Image-observed entry and dispatch

The entry saves `irq` and `dev_id`, logs the interrupt number, then compares
`irq` against the six integer slots of the 2-controller × 3-bank IRQ matrix
at `0xffffff800a186268` (controller stride `0x0c`, bank stride `4`). A match
selects the controller and bank, then resolves the controller object through
the provider list. If no bank IRQ matches, the Image treats `dev_id` as the
normal controller object and uses its main MMIO base. Missing object or
invalid base returns `IRQ_NONE`/zero after the corresponding diagnostic.

On the power-managed path, the handler takes `data->reg_lock`, returns early
if `data->poweron` is false, otherwise increments `data->isr_ref` at `+0x88`
and releases the lock. It enables secure-debug routing, reads L2 fault status
from base `+0x130` and main status from base `+0x134`, and exits through the
common cleanup if both are zero. With no status bits, the cleanup decrements
`isr_ref`, disables secure-debug routing, and returns zero. The later
translation-fault and status-bit handling continues in the same Image body.

These bounded entry facts agree with the active candidate's bank IRQ search,
normal-IRQ `dev_id` path, base validation, `poweron` gate and ISR reference
accounting. This was the initial control-flow comparison; later sections
close translation-fault decode/report arguments, all ordinary status bits,
interrupt clear ordering, common cleanup, and the restart callback. Remaining
special error paths and helper/provider closure are listed in the current
residual section below.

## Translation-fault port decoder called from the ISR

The fault branch calls exact Image symbol `mtk_iommu_get_larb_port` at
`0xffffff800873d6a4` from the ISR at `0xffffff800873b33c`. The call ABI is
`(tf_id, m4uid, &fault_larb, &fault_port)` in `x0..x3`; the caller derives
`tf_id` from interrupt-ID bits `[11:2]`, passes the controller ID, and
supplies two stack output slots. The selected platform header defines
`F_MMU_INT_TF_VAL(regval)` as bits `[11:2]`; the Image caller masks the
interrupt ID with `0x0ffc`, consistent with that definition.

Saved listing: `mtk-iommu-get-larb-port-stock-disassembly-20261203.s`, SHA-256
`a139054b57545e06ed6a53270ac58ec4b9c09d8d77c86e83d68c664f03b89be9`.
The Image's `m4uid != 0` fast path writes larb `21`, port `1`, and returns
`0x2a1`; the source's APU path reaches this through
`APU_IOMMU_INDEX=1` and `M4U_PORT_APU`. For controller 0, the body walks
`0xc2` records at VA `0xffffff8009e1bf98` with `0x20` stride, checks the
packed fault ID and special CCU ranges, then extracts larb and port fields
and returns `(larb << 5) | port`. Missing entries return `-1`. The controller
ID is already known to be 0 on this table path. Subsequent record-by-record
table comparison and helper review below close the selected-header contents,
CCU predicates and output semantics against `mtk_iommu_ext.c`. This remains
static evidence; it does not prove runtime fault reachability.

## Fault register, domain, and report path

The translation-fault branch reads the interrupt ID from
`base + 0x150 + 4*slave_id`, decodes tf_id from bits `[11:2]`, and calls the
port decoder above. A negative port result goes through the warning path and
common cleanup with return 0. Otherwise it reads fault status from
`base + 0x13c + 8*slave_id`. For the selected 34-bit IOVA profile the Image
forms `fault_iova` from status bits `[31:12]` plus status bits `[11:9]` moved
to IOVA bits `[34:32]`; status bit 0 is the layer and bit 1 is write/read.
The invalid PA comes from `base + 0x140 + 8*slave_id`, with status bits
`[8:6]` shifted to physical bits `[34:32]`. The selected MT6853 platform
header defines matching register offsets and masks.

The Image then calls `__mtk_iommu_get_domain_id` at
`0xffffff8008739bb4` with `(fault_larb, fault_port)` and treats return 10 as
the no-domain sentinel. It walks the pgtable domain list using the controller
field `data + 0x70`, list head `pgtable + 0x60`, domain `id` at the list node
minus `0x90`, and the embedded `iommu_domain` at node minus `0x88`. On a
match it reaches the pgtable `io_pgtable_ops` pointer at `pgtable + 0x58`,
takes the pgtable lock, and invokes the `iova_to_phys` op at ops slot `+0x10`
with the page-aligned fault IOVA. The op call has a CFI-target check. This
matches the active layouts and the source's
`__mtk_iommu_get_domain()` / `mtk_iommu_iova_to_phys()` shape; the local
wrapper is inlined into the ISR body.

After unlocking, the Image computes IOVA-to-PA diagnostic values and calls
the custom fault reporter at `0xffffff800873da1c` with controller, MMIO base,
IOVA, PA, tf_id, `m4uid != 0` (the APU/VPU flag), and `false`. It separately
calls generic `report_iommu_fault` at `0xffffff800872c4f4` with domain, device,
IOVA, and `IOMMU_FAULT_WRITE` (2) or `IOMMU_FAULT_READ` (1) from status bit 1.
If generic reporting returns nonzero, the ratelimited diagnostic prints
fault type, IOVA/PA, larb/port, APU flag, layer, and access direction. For a
bank IRQ it then issues the bank-dump ATF call and invokes the page-table
dump. These call arguments and branch order agree with the active candidate
at the bounded spans. The custom reporter is audited in a later section;
the lower-level `mmu_aee_print` formatter/reporting implementation and actual
runtime side effects remain outside this caller-level review.

## Source-chain caveat discovered during this pass

The in-order-write predicate discussed in the adjacent provider review is not
a discrepancy: `mtk_iommu_v2.c` includes `mach/mt_iommu.h`, which reaches
`mt6877-larb-port.h` and defines `APU_IOMMU_INDEX=1`. Do not diagnose a macro as
absent without following this complete include chain. The correction record
is `mtk-iommu-inorder-write-predicate-review-20261203.md`.

No build, test, boot, or flash was performed.

## L2 fault-status branch review (2026-12-03)

The retained Image listing confirms both status reads before the empty-status
branch: `base+0x130` (L2) into `w24` and `base+0x134` (main) into `w23` at
`0xffffff800873adbc..0xffffff800873adcc`. If either is nonzero, it logs both
values, then tests all nine L2 bits independently in ascending order: bit 0
multi-hit; bit 1 table-walk; bits 2/3 PFH and MISS DMA FIFO overflow; bit 4
invalid-done; bits 5/6 PFH out/in FIFO; bits 7/8 MISS out/in FIFO. This matches
the active selected MT6853 header masks and `MMU_INT_REPORT` calls in
`mtk_iommu_v2.c`.

For bit 1 the Image reads `base+0x138`. At `0xffffff800873b1e0..b1f8`, it
forms the diagnostic IOVA as `(regval & 0xfffff000) | (((regval >> 9) & 7)
<< 32)` and takes layer from bit 0. This is three high bits `[11:9]`, matching
the candidate expression using `F_MMU_FAULT_VA_BIT32` and the active Image,
even though the nearby selected platform header also declares a narrower
`F_MMU_TBWALK_FAULT_BIT32` mask `[10:9]`. The binary settles the behavior:
do not “correct” the candidate to the narrower alias. Record the alias/source
provenance for later cleanup; it does not change this ISR reconstruction.

At the first ISR pass, remaining work included all main-status bits and helper
paths. Later sections below close the MAU/config helper, status masks, normal
cleanup and the custom reporter. Remaining ISR work is limited to residual
error/diagnostic paths, timer callback and broader provider/call-graph parity;
the overall boot audit is still open.

## Main-status control-flow pass (2026-12-03, partial)

The Image at `0xffffff800873ae90..0xffffff800873aed0` fans out on each of the
nine L2 bits independently, then partitions main-status validity by slave:
`0x407f` is standard IRQ bits 0..6 plus MAU bit 14 (slave 0), and `0xbf80` is
standard IRQ bits 7..13 plus MAU bit 15 (slave 1). Together they cover the
two-slave main-status layout. If neither group is present, it emits the
“m4u interrupt error” path, sets the interrupt-clear bit in `base+0x120`, and
takes common cleanup. Otherwise it derives `slave_id` by scanning the
per-slave masks; the selected source loop uses `F_INT_MMU_MAIN_MSK(i) |
F_INT_MAIN_MAU_INT_EN(i)`. The source masks agree with MT6853 header
definitions: translation fault at `0+7*i`, multi-hit at `1+7*i`, invalid PA at
`2+7*i`, entry replacement at `3+7*i`, TLB miss at `4+7*i`, miss FIFO at
`5+7*i`, PFH FIFO at `6+7*i`, plus MAU at `14+i`.

After the translation-fault handler returns normally, the source independently
checks multi-hit, invalid-PA (suppressed if translation fault was also set),
entry-replacement, TLB-miss, MISS FIFO, PFH FIFO, then MAU; MAU calls
`__mau_dump_status(m4uid, slave_id, 0)`. It then reads/modifies/writes
`base+0x120` with bit 12 set, flushes all TLBs under the data lock, records the
ISR, sets `IRQ_HANDLED`, decrements `isr_ref` under `reg_lock`, disables secure
debug, and returns. The source therefore has early `goto out` exits for invalid
port/domain that skip this normal interrupt-clear/TLB-flush/record sequence,
but still decrement the ref and attempt secure-debug disable. Exact Image
branch-to-helper parity and all special error paths are not yet closed; these
are source-level checkpoints to verify against the remaining disassembly,
not final function equivalence claims.

## Image confirmation of invalidate, ISR-rate pause and common cleanup

The normal tail is now traced in the retained listing. After the per-slave
reports, the Image sets bit 12 in the active MMU control register at
`base+0x120` (`0xffffff800873afc8..afd4`). It then walks the shared IOMMU
list and, for each valid powered controller, writes `3` to `base+0x2c`
(`REG_INVLID_SEL`: L1|L2) and `2` to `base+0x20`
(`REG_MMU_INVLDT`: invalidate all), followed by `dsb st`
(`0xffffff800873b020..b064`). This matches the selected
`MTK_IOMMU_PAGE_TABLE_SHARE=1` helper shape and the active register header.
The list traversal is bounded by `total_iommu_cnt`.

The inlined ISR-rate recorder uses static counter/time state. It resets to one
when empty or after its interval; otherwise increments, and at five interrupts
it pauses IOMMU interrupts: iterates powered valid controllers under each
`reg_lock`, writes zero to main interrupt registers `base+0x120` and
`base+0x124`, schedules the pause timer for `jiffies + 2500` ticks (the
observed `10*HZ`, `HZ=250` build), resets the counter, and returns handled.
The Image's common `out` path at `0xffffff800873add8..adf4` takes/releases
`reg_lock`, decrements `isr_ref` at data `+0x88`, calls secure-debug disable,
and reaches the stack-canary epilogue. The power-off early branch unlocks and
returns before refcount/debug routing, consistent with source control flow.

These spans close the ordinary cleanup and the normal shared-TLB-flush path
against source. The list edge conditions are detailed in the follow-up below.
Remaining closure is limited here to other diagnostics/special error branches;
the MAU branch/config helper and restart callback are subsequently closed
below. This is not yet a whole-ISR or boot-audit completion claim.

## Shared-IOMMU invalidation loop edge conditions (2026-12-03)

The post-ISR TLB invalidate loop at `0xffffff800873afd8..0xffffff800873b068`
starts at the global `m4ulist` head (`0xffffff8009e1bc08`) and stops either
when it reaches the head again or after `total_iommu_cnt` entries (global
`0xffffff800a186254`), whichever comes first. For each embedded list node,
the Image recovers its owning `mtk_iommu_data` by subtracting `0x308`, loads
`data->base`, and skips the entry if the base is NULL or `IS_ERR`; it also
skips when the byte at `data+0x84` (`poweron`) is zero. A valid powered entry
gets `3` written to `base+0x2c` (L1|L2 invalidate selection), then `2` to
`base+0x20` (invalidate all), followed by `dsb st`. The loop does not take
each controller's `reg_lock` in this ISR path.

This matches the selected shared-page-table source helper
`mtk_iommu_tlb_flush_all_lock(cookie=data, lock=false)` and its
`list_for_each_entry_safe` traversal, count guard, `__mtk_iommu_tlb_flush_all`
NULL/`IS_ERR` and power-on checks, and register ordering. The selected arm64
`barrier.h` defines `wmb()` as `dsb(st)`, exactly matching
the Image's `dsb st` barrier at this call path (source macro correspondence;
no compiler run was used). Thus
the previously open invalidation-list edge cases are statically closed for
this branch; concurrent list mutation/hardware effects and #103 execution
remain runtime questions.

## Translation-fault exit and reporting outcomes (2026-12-03)

The fault port helper result is tested as a signed value at
`0xffffff800873b364..0xffffff800873b380`. A negative `port_id` takes the
Image WARN path, sets the ISR return value to 0, and branches directly to the
shared `out` cleanup. It therefore skips INT_CLR, shared TLB invalidate, and
ISR rate recording. The active source does the same `WARN_ON(1); ret = 0;
goto out` at the negative-port check.

After a valid port, the Image resolves a domain ID through
`__mtk_iommu_get_domain_id` (`0xffffff8008739bb4`). Sentinel 10, a null
pgtable pointer at `data+0x70`, an empty domain list, or exhausting that list
without a matching domain all converge on the no-domain WARN path at
`0xffffff800873b5a4..0xffffff800873b5b4`; it sets return 0 and goes to the
same cleanup without acknowledging/clearing the interrupt or flushing TLBs.
The selected source's `__mtk_iommu_get_domain()` null check has the same
`WARN_ON`, zero return and `goto out` outcome.

For a resolved domain, the Image runs custom fault reporting when its global
enable predicate succeeds, then calls generic `report_iommu_fault`. A
nonzero generic return triggers `dev_err_ratelimited`, but does not abort:
banked IRQs still call the ATF bank dump, the page-table dump runs, and
control falls through to the ordinary per-slave diagnostics, interrupt
clear, shared TLB invalidate and `IRQ_HANDLED` return. This matches the
source's return-value check and fall-through. These disassembly spans close
the previously open invalid-port/domain early-exit distinction; they do not
prove which case occurred at runtime.

## Port-name helpers and platform-header selector check (2026-12-03)

The contiguous Image listing `mtk-iommu-port-name-stock-disassembly-20261203.s`
contains `mtk_iommu_get_larb_port` at `0xffffff800873d6a4`,
`mtk_iommu_get_mm_port_name` at `0xffffff800873d78c`,
`mtk_iommu_get_vpu_port_name` at `0xffffff800873d850`,
`mtk_iommu_get_port_name` at `0xffffff800873d878`, and
`iommu_get_port_name` at `0xffffff800873d95c`. The VPU helper extracts
`tf_id[10:7]`, accepts indices 0..5, and otherwise returns `APU_UNKNOWN`.
The six Image strings are `TF_MDLA_AXI0`, `TF_MDLA_AXI1`, `APU_VP6_0`,
`APU_VP6_1`, `TF_EDMA0`, and `TF_APB2AXI`; the MM path uses the packed
port table at `0xffffff8009e1bf98`, with 194 records of 0x20 bytes.

At first glance those six names and 194-row bound appear inconsistent with
the MT6853 header's 4-name/181-port fallback definitions. This is a false
positive for the active reconstruction: `drivers/iommu/Makefile:3` selects
the MT6853 include root via `MTK_PLATFORM="mt6853"`, while the included
`mt6853/include/mach/mt_iommu_port.h:6-7` explicitly redirects to the MT6877
header when `CONFIG_MACH_MT6877=y`. That selected MT6877 header supplies six
VPU names and `M4U_PORT_NR=193`; the Image's 194 scan slots are consistent
with the 193 IDs plus the terminal/sentinel slot. The captured config pair
therefore explains this IOMMU table/name evidence without changing either
selector. The table's name and packed-field comparisons are now completed
below; the enable/callback fields are additionally checked there.

`mtk_iommu_get_port_name(m4u_id, tf_id)` routes nonzero controller IDs to the
VPU helper and zero to the MM lookup. The VPU strings and selector resolution
are Image/header-confirmed. The MM table content is compared below; error
branches are reviewed in the reporter section. This resolves the preliminary selector
mismatch hypothesis, not the rest of the IOMMU or boot audit.

### Exact MM table comparison

The Image table base used by the decoder is the first packed word at
`0xffffff8009e1bf98`; each 0x20-byte record begins eight bytes earlier with
the name pointer. The record layout inferred from Image loads is: name
pointer at `+0`, packed `m4u_id/slave/larb/port/tf_id` word at `+8`,
`enable_tf` byte at `+12`, and callback/data pointers at `+16/+24`. A bounded
comparison against the selected MT6877 `iommu_port[]` initializer parsed 194
`MTK_IOMMU_PORT_INIT` rows. All 194 Image name strings match in order,
including terminal `UNKNOWN`; all 194 packed words match the initializer
arguments and `TF_LARB_*` macros; all 194 `enable_tf` bytes are 1, and both
callback/data pointer slots are zero in every record. This closes the exact
static table-content parity for this array. The comparison is reproducible
from Image file offset `0x1d9bf90` (base minus eight), 0x20 stride, and the
MT6877 header initializer/macro definitions. It does not prove fault events
exercise every entry at runtime.

### Custom translation-fault reporter

The Image reporter body at `0xffffff800873da1c` has ABI
`(m4uid, base, fault_iova, fault_pa, fault_id, is_vpu, is_sec)` and is the
active source `report_custom_iommu_fault()` in `mtk_iommu_ext.c:192`. For a
non-VPU report it resolves the MM row by exact TF ID/controller (including
the CCU fallback above); a miss logs and returns false. For a VPU report it
uses APU port `0x2a1` to find the callback/table record and gets the display
name from the six-entry VPU name table; an invalid APU table index logs and
returns the C boolean value of source `return -1` (true), matching Image's
`w0=1` return. The Image then clears global `iommu_globals.enable`, and if
the selected row has `enable_tf` and a callback pointer, validates the CFI
target before calling it with `(port_id, fault_iova, fault_data)`.

The reporter selects secure/nonsecure AEE format using `is_sec`; the normal
format receives port name, IOVA and PA, while the secure format receives the
name and IOVA. Both successful paths return true. The Image lookup bounds,
table offsets, optional callback arguments, global disable, format selection,
and return values match the active source. This closes the custom reporter
body's static source comparison; the runtime callback registrations and AEE
side effects during a boot remain unverified.

### Port-name lookup helper semantics

Image `mtk_iommu_get_tf_larb_port_idx` is the inlined table search in the
`mtk_iommu_get_mm_port_name`/`mtk_iommu_get_port_name` cluster. It scans
0xc2 records, first accepts exact `tf_id` plus `m4u_id`, then applies the
special CCU record fallback for matching controller ID. The Image combines
the two source CCU group checks into the packed-word mask expression
`((word & 0x3e000000) | 0x08000000) == 0x38000000`, covering either CCU TF
group. On miss it returns the table-count sentinel (193); the MM name helper
turns that into `m4u_port_unknown`. On hit it returns the record name pointer.
The candidate's two `TF_CCU_DISP`/`TF_CCU_MDP` checks use group IDs 0x1c/0x18,
which are the two groups admitted by the Image combined predicate.

`mtk_iommu_get_vpu_port_name` uses `tf_id[10:7]` as a six-entry index, with
`APU_UNKNOWN` for indices above 5; this is equivalent to the selected MT6877
header's six equal `[10:7]` masks and IDs 0..5. `mtk_iommu_get_port_name`
branches on controller zero versus nonzero, matching the source's
`m4u_id >= APU_IOMMU_INDEX` with `APU_IOMMU_INDEX=1` for the valid IDs 0/1.
The separate Image `iommu_get_port_name` helper decodes packed port ID
`larb=(id>>5)&31`, `port=id&31`, uses the 24-element larb-distance table at
`0xffffff8009e1bf30`, validates the candidate record's larb/port fields, and
rejects index >=193. This agrees with the selected MT6877 source table/index
arrays and bounds. These helper paths are now statically source-matched;
runtime error-path exercise is not claimed.

## MAU diagnostic branch and configuration helper (2026-12-03)

The Image's MAU branch calls the `__mau_dump_status` logic inlined in
`mtk_iommu_isr` for `(m4u_id, slave_id, 0)`. The bounded slice at
`0xffffff800873b438..0xffffff800873b7bc` finds the controller in the shared
`m4ulist`, locks its register lock, checks power-on, then tests assertion
status at `base + 0x934 + 0x100*slave` for the selected MAU bit. On assertion
it reads ID/address/address-high from `+0x918/+0x91c/+0x920`, resolves the
port name through `mtk_iommu_get_port_name(m4u_id, (assert_id & 0x3ff)<<2)`,
logs, acknowledges by writing 1 then 0 to `+0x924` with `dsb st`, calls
`mau_get_config_info`, logs the resulting config and unlocks. The source
counterpart is `drivers/iommu/mtk_iommu_v2.c::__mau_dump_status()` around line
3491; exact pointer/call arguments and source control flow have been reviewed.

The standalone Image helper `mau_get_config_info` is bounded at
`0xffffff800873932c..0xffffff80087394d0`, ABI `struct mau_config_info *cfg`.
It reads `m4u_id/slave/mau` from input offsets 0/4/8, looks up the shared
controller list using `total_iommu_cnt`, checks power-on, then copies MAU
registers at `base + 0x900/0x908/0x904/0x90c/0x914/0x910` to output offsets
`+0x0c/+0x10/+0x28/+0x2c/+0x14/+0x18`. It samples IO/write/virtual enable
bits from `+0x928/+0x92c/+0x930` into output `+0x24/+0x1c/+0x20`. The
selected Image call uses MAU index 0. Candidate source is at line 3439 and
the struct is in `mtk_iommu_ext.h:174`; the bounded field/register mapping
matches. This closes the prior open item for the MAU body/config helper, but
not the full ISR diagnostic branches or complete IOMMU provider parity.

## ISR pause-timer restart callback (2026-12-03)

The KALLSYMS callback `mtk_iommu_isr_restart` starts at
`0xffffff800873c7d4` and ends at `0xffffff800873c8dc`. Its exact listing is
`mtk-iommu-isr-restart-stock-disassembly-20261203.s` (SHA-256
`d31a886d922430273602fd2a97ed11998b7c854723dd7bf07836f5c5a1408ff7`). The
body traverses the shared IOMMU list, rejects invalid base pointers, locks
each controller's `reg_lock`, skips power-off controllers, writes `0x6f` to
`base+0x120` and `0xffffffff` to `base+0x124`, unlocks, and bounds iteration
by `total_iommu_cnt`. At the end it stores 1 to global `iommu_globals.enable`
at `0xffffff800a1862a0`.

This is the Image expansion of source `mtk_iommu_intr_modify_all(1)` followed
by `mtk_iommu_debug_reset()` in `mtk_iommu_isr_restart()` (`mtk_iommu_v2.c`
around line 1226). The valid-base test, power gate, lock/write/unlock order,
loop bound, and debug-enable global all match. The previously open timer
callback body is closed statically; scheduling/restart timing at runtime is
not established.

## Bank-dispatch compile-time count restoration (2026-12-03)

The active reconstructed `mtk_iommu_v2.c` references
`MTK_IOMMU_BANK_NODE_COUNT` in its IRQ matrix, ISR bank search/sentinel and
probe IRQ loop, but a repository-wide search found no definition in the
active tree. The selected MT6877 platform header declares three bank
compatible entries per controller; the factory Image IRQ matrix at
`0xffffff800a186268` is 2×3 with 0x0c controller stride and 4-byte IRQ stride,
and the Image-derived `mtk_iommu_data` layout already reserves three
`base_bank` pointers beginning at `+0x18`. The BL8000 comparison header also
has the same count, but is not treated as provenance.

Restored `#define MTK_IOMMU_BANK_NODE_COUNT (3)` in the active v2 provider
header before `struct mtk_iommu_data`, so it is visible to the subsequently
included platform compatibility arrays and provider source. This fixes a
statically confirmed undefined compile-time identifier using independent
Image layout/count evidence. No build/preprocessor run was performed because
the user's gate keeps build/boot/flash until the loading audit is complete.

The same count review exposed a related selector omission: MT6877's
`MTK_IOMMU_M4U_COUNT` is 1 unless `CONFIG_MTK_APUSYS_SUPPORT=y`, and becomes
2 with that selector (the target does not set `CONFIG_FPGA_EARLY_PORTING`).
The factory Image has two bank IRQ rows and its port-name/ISR logic accepts
controller IDs 0 and 1. The phone's captured `running-kernel.config` has
`CONFIG_MTK_APUSYS_SUPPORT=y` and `CONFIG_FPGA_EARLY_PORTING` unset;
`vendor-kernel-manifest.sha256` ties that config to the same saved factory
Image SHA recorded above. The active defconfig
previously omitted the selector, and the active Kconfig did not declare it.
Restored the boolean selector in `drivers/misc/mediatek/Kconfig` and enabled
it in `bl8000_initramfs_defconfig`, so the MT6877 binding will expose the
Image-consistent two-controller shape when Kconfig is next resolved. This
does not restore the APUSYS implementation subtree or prove its code parity;
that remains a separate source-closure gap. No Kconfig resolution/build was
run in this step.

The manifest-paired `reference/vendor-live.dtb` decompilation independently
shows `iommu0`/`iommu1` with `cell-index` 0/1, each followed by bank1/2/3 and
secure nodes. Their DT interrupt cells are: controller 0 main `0x13c`, banks
`0x13d..0x13f`, secure `0x140`; controller 1 main `0x1e1`, banks
`0x1e2..0x1e4`, secure `0x1e5`. These compatibles exactly match the selected
two-row MT6877 `iommu_bank_compatible` and `iommu_secure_compatible` arrays
when APUSYS support is enabled. This strengthens the selector/IRQ matrix
reconstruction for the saved live vendor DT; it is not proof that this exact
final FDT was passed to attempt #103.

## ISR entry dispatch and early returns (2026-12-03)

The selected MT6877 platform header sets both `MTK_IOMMU_BANK_IRQ_SUPPORT`
and `IOMMU_POWER_CLK_SUPPORT` (through the active MT6853→MT6877 redirect with
`MACH_MT6877=y`), matching the compiled Image paths. The ISR entry's IRQ
matrix is at `0xffffff800a186268`: two controller rows, three bank IRQs per
row, controller stride `0x0c`, bank stride 4. The handler scans all six
entries, then either resolves the controller object for a bank IRQ or uses
`dev_id` for a normal IRQ; normal mode uses sentinel `bankid=3` and
`data->base`, bank mode uses `data->base_bank[bankid]`.

The Image confirms the source early exits: absent bank controller data logs
“Invalid bank node” and returns 0; null normal `dev_id` logs “Invalid normal
irq” and returns 0; a null/error base logs the invalid-base diagnostic and
returns 0; and a powered-off controller unlocks `reg_lock` and returns 0
before incrementing `isr_ref` or enabling secure debug. Once power-on passes,
`isr_ref` is incremented under the lock, the secure-debug enable is attempted,
and a failure only logs—the handler continues to read status registers.
These are distinct from the post-entry `out` path, which decrements
`isr_ref` and disables secure debug. The Image branches and active source
ordering match at the reviewed span. The bank-count source omission found
during this pass was restored in `mtk_iommu.h` as described above; this fix
has not yet been preprocessed or built.
