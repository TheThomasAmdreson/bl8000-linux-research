# ARM64 `__ioremap_caller()` and page-table mapping Image/source review

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Evidence identity

Exact factory KALLSYMS decoded from the Image places:

- `__ioremap_caller.llvm.1624206153670972775` at `0xffffff8008222b78`
  (Image offset `0x1a2b78`);
- `pfn_valid` at `0xffffff800822283c`;
- `__get_vm_area_node.llvm.4483895237188384775` at
  `0xffffff80083df688`;
- `ioremap_page_range` at `0xffffff800922b4dc`;
- `vunmap` at `0xffffff80083dfc34`.

The named-function locations were confirmed against the decoded 168,096-entry
KALLSYMS table, whose marker offsets recompute successfully. Exact pseudocode
and instruction exports were taken from the saved Ghidra 12.2 project in
read-only/noanalysis mode and are retained beside this report:

- `ioremap-caller-image-export-20261211.txt`, SHA-256
  `f0c73c42e4d75bfdacd5e389c4aeb9352da2bc3af25d46eebecaa56c06560339`;
- `pfn-valid-ioremap-image-export-20261211.txt`, SHA-256
  `f84b92365602a4db9805b733b87928e2e0635bb15a8efa56d6fbd0a1c66e7790`;
- `vm-area-node-ioremap-image-export-20261211.txt`, SHA-256
  `8c91ddb6e1795241e62c6c2f5c74ff7798fd50d0a472043b643fcf855c6c88`;
- `ioremap-page-range-image-export-20261211.txt`, SHA-256
  `c50c701c0d607a1e79c1f1f75d96a6137125331921d7928ae340404f4d879533`;
- `vunmap-ioremap-image-export-20261211.txt`, SHA-256
  `03b0a27b3c2d86c1c1328b2095d91059caa98a5f413df0b9e45a2cf553a11613`.
- Supporting direct-callee exports: `alloc-vmap-area-image-export-20261211.txt`
  (`46a08e5e825f54830c263eacf5a296271354570e62d4808730a0f2d0507262e1`),
  `pmd-alloc-image-export-20261211.txt`
  (`42edaf816dc1662d79ef6c8c0b1fafba8f84318c7e5688f4209bb4baf3474592`),
  `pte-alloc-kernel-image-export-20261211.txt`
  (`835679e4668bccd7456ab09f5cf979f7ffa8b51280b835e500e4a1c89cea5212`),
  `pmd-set-huge-image-export-20261211.txt`
  (`19a5faa47e7c7c46b3ed510f4864951367ee5923b23a3ab945dabb13a10e5f3f`),
  `pud-set-huge-image-export-20261211.txt`
  (`399990154cb68074352de0111bfa9e8911e1c6f8d87688acba6bd63588aae822`),
  `pmd-free-pte-page-image-export-20261211.txt`
  (`229af5a9b8ed7cea6ab9c0599d2085a4151a9dac9a7d9e0ef35bb4995f5b66e2`),
  `pud-free-pmd-page-image-export-20261211.txt`
  (`dd520bfc04f713996e82f1f07030c725b1a72643fb0d466af9672534689bc20e`), and
  `vunmap-inner-image-export-20261211.txt`
  (`618b57d366428dcb06de65d1f75c66702fec49b32fa359c689bdc51c33914b3d`).
- Vmalloc lookup/unmap exports: `find-vm-area-image-export-20261211.txt`
  (`f79d9bb280a45afc77cfe2afb5be1a45c40cfd73fcd8b021b1d4f68007260d56`),
  `remove-vm-area-image-export-20261211.txt`
  (`96a1be41267bf897fd1d50c6c2d07e5e3d677f69199a3418fa4ed19c1232b20c`),
  and `unmap-kernel-range-noflush-image-export-20261211.txt`
  (`35900840442ddd24cead17a6988fbf883fa5f1029046620dd4324d0d8b7b1211`).
- Teardown/purge exports: `vunmap-page-range-image-export-20261211.txt`
  (`0e4ae32723c9296eb4679e799845694084adbead12b80cc1f954eced3d550746`),
  `free-vmap-area-noflush-image-export-20261211.txt`
  (`2d19087d6a1465680da9b94a3b04cad4006f9f7ca86c5162d8f652f7c2a73f49`), and
  `purge-vmap-area-lazy-image-export-20261211.txt`
  (`2c60b64386c1eff23d330552cc77c26478ceb722be97d970019b6c12541f566d`).
- RB/lazy-list exports: `free-vmap-area-image-export-20261211.txt`
  (`5dd926e5e4b7dc6b08faa06fd19aeb354fcb11b71d279b02da73a4a1f25dbabf`),
  `insert-vmap-area-image-export-20261211.txt`
  (`967aafc00849d976f3845d7ce6a7c4b18224baa8a836d408bf4b3f4b3bc914f3`),
  `llist-add-batch-image-export-20261211.txt`
  (`be1d0848ce6d8159aa6147717adc9b2f77fdf0d1c7e09cc174efccc8d4777350`), and
  `atomic-add-return-image-export-20261211.txt`
  (`96b1ab9c22868e72376e92e6aad76f66730223a6e1419bac6049d93b3512b792`).

Active reconstruction sources compared: `arch/arm64/mm/ioremap.c`,
`arch/arm64/mm/init.c`, `arch/arm64/mm/mmu.c`, `arch/arm64/include/asm/memory.h`,
`arch/arm64/include/asm/tlbflush.h`, `include/linux/vmalloc.h`, `mm/vmalloc.c`,
and `lib/ioremap.c`. Captured config evidence:
`early-boot/stock-config-olddefconfig-20261205.config`.

## `__ioremap_caller()` contract and bounded match

Observed ABI is `(phys_addr, size, pgprot, caller)`, returning an I/O virtual
address or NULL. The Image aligns the physical base down to 4 KiB, folds the
original low-page offset into a 4-KiB-aligned map length, and rejects zero,
wraparound, or an end address outside the 48-bit physical mask. This matches
`arch/arm64/mm/ioremap.c::__ioremap_caller()` with the captured
`CONFIG_ARM64_4K_PAGES=y` and `CONFIG_ARM64_PA_BITS=48`.

It rejects a RAM start PFN when `pfn_valid()` returns true, obtains a
`VM_IOREMAP` area in `[0xffffff8008000000, 0xffffffbebfff0000)` while passing
the original caller, writes the physical base into `vm_struct.phys_addr` at
`+0x30`, and calls `ioremap_page_range(area->addr, area->addr + aligned_size,
aligned_phys, prot)`. Failure releases the area with `vunmap()` and returns
NULL; success returns `area->addr + original_offset`. This agrees with the
active ARM64 source sequence, including rollback and preservation of the
byte-offset within the first mapped page.

## Supporting structure/helper comparisons

`pfn_valid()` rejects PFNs whose left shift by the 4-KiB page size would
overflow, then calls `memblock_is_map_memory(pfn << PAGE_SHIFT)`. The Image
implements the same check as `pfn >> 52 == 0` followed by the same memblock
predicate; this is equivalent for the captured 4-KiB/48-bit configuration,
and the caller has already checked the physical address against `PHYS_MASK`.
The exact `memblock_is_map_memory()` Image body at `0xffffff80083e4828`
binary-searches the sorted `memblock.memory` region array, checks the
half-open `[base, base + size)` interval, and returns false when that region
has `MEMBLOCK_NOMAP` (`flags & 4`). This matches `mm/memblock.c`'s
`memblock_search()` followed by `!memblock_is_nomap()` semantics. Its exact
export is `memblock-is-map-memory-ioremap-image-export-20261211.txt`,
SHA-256 `9bbd5804d76fe87a8aef0a44efdfe7c17d706d958dfacd22846d15100ae76da0`.

The Image's `__get_vm_area_node` body checks interrupt context, page-aligns the
size, chooses IOREMAP alignment as `1 << clamp(get_count_order_long(size),
PAGE_SHIFT, IOREMAP_MAX_ORDER)`, allocates/initializes the `vm_struct`, adds a
guard page unless `VM_NO_GUARD` is set, allocates a `vmap_area`, and links the
two records under `vmap_area_lock`. The Image field writes (`addr +0x8`,
`size +0x10`, `flags +0x18`, `phys_addr +0x30`, `caller +0x38`) agree with
`include/linux/vmalloc.h::struct vm_struct`. With `CONFIG_NUMA=n`, the node
argument is compiled out. The observed `__ioremap_caller()` request passes
`VM_IOREMAP`, `GFP_KERNEL` (`0x6000c0`) and the caller, so it receives the
guard-page path.

The exact `alloc_vmap_area()` body checks nonzero/page-aligned size and
power-of-two alignment, allocates a `vmap_area`, searches the cached hole and
RB tree for a fitting aligned interval, updates the hole/alignment cache,
inserts the area, and on a miss purges lazy-freed areas before retrying. It
returns `ERR_PTR(-ENOMEM)` if descriptor allocation fails and
`ERR_PTR(-EBUSY)` if the address-space search still has no fitting interval
after purge/notifier retries. This distinction matches
`mm/vmalloc.c::alloc_vmap_area()`; tree rotation and some locking callees
were not all separately compared.

The `ioremap_page_range()` Image body checks `addr < end`, walks the kernel
page-table hierarchy, uses 1-GiB PUD and 2-MiB PMD block mappings when
alignment, span, and capability predicates permit, and otherwise descends to
4-KiB PTEs. It returns `-ENOMEM` when an intermediate table cannot be
allocated, traps if a target PTE is unexpectedly occupied, writes the
physical-page/protection entry, performs the conditional instruction-cache
synchronization visible in the Image, and flushes the mapped virtual range's
cache before returning. This bounded walk and error behavior match
`lib/ioremap.c::ioremap_page_range()` and its P4D/PUD/PMD/PTE helpers. Exact
Image `__pmd_alloc()` and `__pte_alloc_kernel()` allocate/zero missing tables,
publish them under the corresponding page-table lock with the source barrier,
and free a racing unused table; allocation failure returns `-ENOMEM`. The
ARM64 `pmd_set_huge()` / `pud_set_huge()` paths check safe permission changes
and required alignment before installing a block entry. `pmd_free_pte_page()`
and `pud_free_pmd_page()` clear old table descriptors, invalidate kernel TLB
entries and release subordinate tables, matching the ARM64 helpers' bounded
semantics.

The captured config enables `CONFIG_HAVE_ARCH_HUGE_VMAP`, 4-KiB pages, and
disables `CONFIG_ARM64_PTDUMP_DEBUGFS`. The source's `ioremap_huge_init()` is
called from `mm_init()` after `vmalloc_init()`; ARM64 support predicates then
enable PUD/PMD huge-map attempts. A `nohugeiomap` boot argument can suppress
them; exact #103 bootargs are not established here. Ordinary small device
resource mappings fall through to PTE mapping regardless.

Image `vunmap()` rejects interrupt context, accepts NULL as a no-op, and
delegates to `__vunmap(addr, 0)`. The exact `__vunmap()` body finds the
containing area, removes the virtual mapping, optionally frees owned pages
only when `deallocate_pages` is true, and releases the area descriptor; the
false case used by `vunmap()` does not free backing pages. This matches the
active wrapper/core source at bounded scope. Internal `find_vm_area()`,
`remove_vm_area()` and `unmap_kernel_range_noflush()` are now also compared.
`find_vm_area()` walks the `vmap_area_root` RB tree via embedded `rb_node`
links at `vmap_area +0x18`, checks `[va_start, va_end)`, and returns `va->vm`
only when `VM_VM_AREA` is set. `remove_vm_area()` performs the same lookup,
clears the vm pointer/VM_VM_AREA flag, marks VM_LAZY_FREE, unmaps the page
range and releases the vmap-area node through the lazy-free path. This agrees
with `mm/vmalloc.c`; `unmap_kernel_range_noflush()` forwards `[addr, addr+size)`
to the inlined `vunmap_page_range()` traversal.

That exact page-range walker follows the folded ARM64 PGD/PUD/PMD/PTE levels,
clears huge entries or descends into child tables, clears PTEs with the
architecture's atomic accessor, and releases emptied PTE/PMD tables through
the previously reviewed helpers. `free_vmap_area_noflush()` queues the area
on the lazy-purge list and counts its pages; `__purge_vmap_area_lazy()` takes
the queued list, widens the flush interval to cover its ranges, performs a
range TLB invalidation for spans through 4 MiB and a full inner-shareable EL1
TLB invalidation for larger spans, then removes areas from the tree/list and
subtracts the lazy-page count. This matches `mm/vmalloc.c` and ARM64's
`MAX_TLB_RANGE = 1024 * PAGE_SIZE` implementation of
`flush_tlb_kernel_range()`. Exact Image `__insert_vmap_area()` searches by
nonoverlapping intervals, links/balances the RB node, and inserts the list
node in address order; `__free_vmap_area()` erases the RB node, unlinks the
RCU list node, updates the free-area cache and defers the descriptor free
through `kfree_rcu()`. These match corresponding `mm/vmalloc.c` bodies at
bounded scope. Image `llist_add_batch()` stores old head in `new_last->next`
and retries cmpxchg until installing `new_first`, returning whether the list
was empty; `free_vmap_area_noflush()` uses it after atomic page accounting,
matching `lib/llist.c` and the source wrapper. RB balancing/RCU/list and
cmpxchg primitives remain generic lower-level dependencies.

## ARM64 huge-page teardown and instruction-cache helper closure

The saved Ghidra database has these bodies as `FUN_<address>` despite the exact
KALLSYMS names. The names below are therefore attached from the Image's
validated KALLSYMS table, not from analyst renaming in the database. The
read-only exports are retained next to this report:

- `__sync_icache_dcache`, `0xffffff8008222a70`, args `(pteval)`;
  `sync-icache-dcache-image-export-20261211.txt`, SHA-256
  `e54ec6a6b2cfdf3205fbbfc096be892da3e7b3bad9fda68d790ffe036c485510`.
- `pud_clear_huge`, `0xffffff8008223bdc`, arg `(pudp)`;
  export SHA-256 `d05e79faf3a43c986c34e210517bc9c63654bef433c5e8566e74dcfecbbdd587`.
- `pmd_clear_huge`, `0xffffff8008223c08`, arg `(pmdp)`;
  export SHA-256 `96e6973e071453097c7970ea418ead642e21b9fbd47f0907a476815e8b01754a`.
- `pmd_free_pte_page`, `0xffffff8008223c34`, args `(pmdp, addr)`;
  export SHA-256 `229af5a9b8ed7cea6ab9c0599d2085a4151a9dac9a7d9e0ef35bb4995f5b66e2`.
- `pud_free_pmd_page`, `0xffffff8008223cb8`, args `(pudp, addr)`;
  export SHA-256 `dd520bfc04f713996e82f1f07030c725b1a72643fb0d466af9672534689bc20e`.

Compared with `arch/arm64/mm/mmu.c`, both huge-clear helpers read the entry,
accept only a block/section descriptor, clear it, execute the store barrier
and ISB, and report success; otherwise they return false. `pmd_free_pte_page`
checks a present table descriptor, computes the PTE-table virtual address from
the descriptor and target `addr`, clears the PMD, performs the kernel
intermediate-table TLBI sequence (`VAAE1IS` for `addr >> PAGE_SHIFT`, with the
required barriers), then calls `free_pages(table, 0)`. `pud_free_pmd_page`
walks the 512 2-MiB PMD slots in its 1-GiB PUD range, frees populated child
PTE tables through the preceding helper, clears the PUD, invalidates the
intermediate-table translation, and frees the PMD table. The loop bound,
2-MiB stride, entry predicates, address reconstruction and lower free calls
match the active ARM64 source. These direct bodies are now source-closed;
remaining inline ARM64 TLBI barriers/alternatives and the generic allocator
implementation are lower-level dependencies, not unexplained teardown logic.

The `__sync_icache_dcache()` body accepts a PTE, derives its `struct page`,
atomically test-sets `PG_dcache_clean` (`PG_arch_1`, bit 11 / mask `0x800`),
and only on the first transition calls `sync_icache_aliases(page_address(page),
PAGE_SIZE << compound_order(page))`. The exact atomic callee is
`__ll_sc_atomic64_fetch_or` at `0xffffff800864e858`; `sync_icache_aliases()` is
at `0xffffff8008222964`. Its Image branches between `__flush_icache_range()`
for non-aliasing I-cache and the aliasing path's whole-I-cache maintenance,
including the compiled CPU-capability checks. This matches the bounded logic
in `arch/arm64/mm/flush.c`, `asm/cache.h`, and `asm/cacheflush.h`. The captured
ARM64 `flush_cache_vmap()` / `flush_cache_vunmap()` are empty inline helpers
(PIPT or VIPT non-aliasing D-cache); the mapping lifecycle therefore needs no
additional cache body at those call sites. The range/full TLB threshold in
`__purge_vmap_area_lazy()` is separately matched to
`flush_tlb_kernel_range()` and `MAX_TLB_RANGE = 1024 * PAGE_SIZE`.

## Closure limit

The `of_iomap()` → `__ioremap_caller()` wrapper handoff, ARM64 physical-range
validation, RAM exclusion, vm-area allocation contract/structure offsets,
page-table walk shape, allocation failure return, rollback, and returned
sub-page offset are source-closed at bounded static scope. The direct huge
table-clear/free and instruction-cache synchronization bodies are also now
compared to the exact ARM64 4.19.191 source. Remaining lower dependencies
include deeper per-CPU/buddy allocator internals, RCU callback execution/tree
internals, residual inline list details, plus any conditional ARM64 TLB/cache
alternative not
resolved by the captured config. Full MMIO closure still requires the
remaining vmalloc lock/notifier and page-table-walk callers to be checked as
needed by the active path.
Exact #103 FDT resource values, actual runtime map
success, and exact #103 bootargs remain unknown. No build, test, config
generation, phone operation, or flash occurred.

Latest continuation (2026-12-11): after the allocator/teardown pass, exported
the five ARM64 huge-clear/free and icache-sync bodies listed above from the
saved Ghidra project in read-only/noanalysis mode. Exact addresses were
recovered from validated Image KALLSYMS because Ghidra's database function
names are still `FUN_<address>`. Compared them with active ARM64 source;
direct helper semantics match. This closes the direct `pmd_free_pte_page()` /
`pud_free_pmd_page()` TLB invalidation and `__sync_icache_dcache()` path at
bounded scope. Continue from the remaining lower dependencies and then USB,
watchdog and final boot evidence. This does not close the overall audit.

Pause checkpoint (2026-12-11): the allocator/teardown review has now also
covered `__insert_vmap_area()`, `__free_vmap_area()`, `llist_add_batch()` and
the atomic lazy-page counter. Their raw Image exports and SHA-256 values are
listed above. Bounded comparison matches active 4.19.191 RB-tree/list insertion
and removal, RCU deferred free, lockless-list batch insertion, and atomic
counter semantics. The allocator failure distinction is recorded: descriptor
allocation fails with `-ENOMEM`; exhausted virtual-range search fails with
`-EBUSY`. Remaining work includes generic RB/RCU/list/cmpxchg lower primitives,
page-table TLB/cache helpers, USB supplier/MTU3, and LK watchdog/FDT/#103
attribution. This is a pause checkpoint, not audit completion. No build, test,
config generation, phone operation or flash occurred.

Latest lower-free follow-up (2026-12-11): exact Image `free_pages()` at
`0xffffff800839a404` takes `(addr, order)`, derives the `struct page`, and uses
`__ll_sc_atomic_sub_return()` at `0xffffff800864e0f0` on the page reference
count (`page +0x34`). A nonzero remaining count returns; zero dispatches order
0 to `free_unref_page()` and nonzero order to `__free_pages_ok()`, with the
order-0 per-CPU free path bracketed by local IRQ disable/restore. This matches
`mm/page_alloc.c::{free_pages,__free_pages,free_the_page}` / `put_page_testzero()`
semantics. Export `free-pages-page-table-image-export-20261211.txt`, SHA-256
`207a9f2f717ed0b844ba9404763c9eb466c2892ed09010570682cfc74f34bac2`. The
table-teardown caller passes order 0. Deeper per-CPU/buddy allocator internals
remain open if needed for boot-critical closure.

Order-0 release detail: exported Image `__ll_sc_atomic_sub_return()` at
`0xffffff800864e0f0`, `free_unref_page()` at `0xffffff80083974dc`,
`free_unref_page_prepare()` at `0xffffff800839753c`, and
`free_unref_page_commit()` at `0xffffff800839775c`. The atomic helper is an
LDXR/STLXR retry loop with release semantics and a final DMB ISH. `free_pages`
uses it on page refcount at `page +0x34`; only a zero result proceeds to
`free_unref_page()` for order 0. The order-0 path computes PFN, performs
`free_pages_prepare` work (including the enabled `mm_page_free` tracepoint and
page checks), records migration type, saves/disables/restores local IRQs
around the per-CPU page-list commit, and can bulk-return pages when PCP high
threshold is reached. This matches the bounded path in `mm/page_alloc.c`;
the exact Image callees resolve through KALLSYMS as `memcg_kmem_uncharge()`
(`0xffffff80083f820c`), `clear_page()` (`0xffffff800808b71c`),
`free_one_page()` (`0xffffff800839c3d4`), `free_pcppages_bulk()`
(`0xffffff800839c87c`), and `__list_add_valid()` (`0xffffff8008663b9c`). Captured
config enables `CONFIG_MEMCG`, `CONFIG_MEMCG_KMEM`, `CONFIG_TRACEPOINTS`,
`CONFIG_MIGRATION`, and `CONFIG_DEBUG_LIST`; it disables `CONFIG_DEBUG_VM`,
`CONFIG_KASAN`, `CONFIG_PAGE_OWNER`, and `CONFIG_PAGE_POISONING`. `init_on_free`
is a runtime global; this static review does not prove its #103 runtime value.
Deeper PCP/buddy callee details are not all closed here. The exact tracepoint global
`__tracepoint_mm_page_free` is at `0xffffff8009f5da18`; the exact `init_on_free`
runtime global is at `0xffffff800a1721e8`. Captured config enables
`CONFIG_MEMCG`, `CONFIG_TRACEPOINTS`, `CONFIG_MIGRATION`; it does not enable
`CONFIG_DEBUG_VM`, `CONFIG_KASAN`, or `CONFIG_PAGE_OWNER`. Export hashes are
listed in the preceding lower-free follow-up. This makes the caller-to-PCP
dispatch explicit while retaining the remaining configuration-sensitive
allocator internals as open.

Latest order-0 release follow-up (2026-12-11): exported the exact Image
`__ll_sc_atomic_sub_return()` at `0xffffff800864e0f0`, `free_unref_page()` at
`0xffffff80083974dc`, `free_unref_page_prepare()` at `0xffffff800839753c`, and
`free_unref_page_commit()` at `0xffffff800839775c`. The atomic helper is an
LDXR/STLXR retry loop with release semantics and a final DMB ISH, returning
the decremented value. `free_unref_page()` computes PFN, calls prepare, saves
and disables local IRQs, commits to the per-CPU page list (or fallback
allocator), then restores IRQ state. Prepare performs page checks, migration
type extraction/recording and config-gated page callbacks; commit increments
per-CPU nesting/accounting and links page into the PCP list or transfers it to
the buddy path when threshold conditions apply. This outer flow matches
`mm/page_alloc.c`; deeper prepare/commit callback and PCP/buddy detail remains
config-sensitive and is not claimed source-closed. Exports and SHA-256:
`atomic-sub-return-page-free-image-export-20261211.txt`
(`29d07827a69e800033466f0a2d9e1fb6b426920fbecf1f706079f4fef04874eb`),
`free-unref-page-image-export-20261211.txt`
(`da4a05f2e95d5a74e48dc2c513147cbe52221d48c17817d733a8e9aa13d47469`),
`free-unref-page-prepare-image-export-20261211.txt`
(`6625ccce3330c9d502513bdb762a280abc2ae4e26775182558c598e0bfe42224`),
and `free-unref-page-commit-image-export-20261211.txt`
(`010bff618ec4487f8c1f77b57d644708dc271ffa563e09f4900d6b515b630601`).

Latest vmap tree/RCU primitive follow-up (2026-12-11): exported the exact
Image callees `rb_insert_color()` (`0xffffff80092319cc`), `rb_erase()`
(`0xffffff8009231b04`), `kfree_call_rcu()` (`0xffffff80082beea0`), its
`__call_rcu()` core (`0xffffff80082bebd0`), and the arm64 64-bit cmpxchg used
by `llist_add_batch()` (`0xffffff800864eba8`). `rb_insert_color()` follows
Linux's red-parent/root-color and symmetric uncle/recolor/rotate cases;
`rb_erase()` replaces the removed node and runs the symmetric black-height
rebalancing cases. Both match `lib/rbtree.c`'s `__rb_insert()` /
`____rb_erase_color()` implementation. The vmap callsites pass the embedded
`vmap_area.rb_node` and exact RB root already documented above.

`kfree_call_rcu(head, func)` forwards to `__call_rcu(head, func,
rcu_state_p, -1, 1)`, matching `kernel/rcu/tree.c`. The Image core validates
alignment, writes `head->next = NULL` / callback pointer, disables local IRQs,
selects current CPU RCU data, queues the lazy callback, performs required RCU
core work and restores IRQ state. In this caller the callback is the free of
the removed vmap-area descriptor, so reclamation remains deferred past an RCU
grace period as the source requires. Exact inner RCU scheduling/tree behavior
is only bounded at the queue handoff; it is not expanded into a full RCU
implementation audit.

The cmpxchg body is an LDXR/STLXR retry that compares old head with expected,
conditionally publishes the new head, issues DMB ISH on success, and returns
the observed old value. This matches the architecture's atomic cmpxchg used by
the llist retry loop. `list_del_rcu()`/`rb_link_node()` are compiled inline at
the callers; their observed pointer stores are consistent with the kernel
macros. Export hashes: `rb-insert-color-vmap-image-export-20261211.txt`
(`2813b195546dad02006325dd5e8b75de3add434ae6441822de14e3a4d1551391`),
`rb-erase-vmap-image-export-20261211.txt`
(`00b4ae76bc235d22935a03dc5a7f4063c8da2b31bf31f9ba1b2fe10d1b0aae95`),
`kfree-call-rcu-vmap-image-export-20261211.txt`
(`b60e5907a8466bc859f93388aa58c1ef9fa04dfaed2ea8e0bc2bcad07935fdc4`),
`call-rcu-vmap-image-export-20261211.txt`
(`f9f2d0efe519dc1f5547ed452e52e3f7de2e52e7765e053d0982f0786e165fb3`), and
`atomic64-cmpxchg-vmap-image-export-20261211.txt`
(`b79b1a270d69c3747ceb354b6695cfebe65841570df7861246f53e97ea8c9056`).
This closes the RB balancing and direct RCU callback-queue wrapper/body used
by vmap teardown at bounded scope; full RCU callback execution and any
unresolved list primitive details remain outside this slice.
