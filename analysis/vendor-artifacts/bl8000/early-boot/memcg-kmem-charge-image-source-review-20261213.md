# Factory `memcg_kmem_charge()` allocation-return edge — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS symbol: `memcg_kmem_charge`, VA `0xffffff80083f7edc`.  
Active source: reconstructed `mm/memcontrol.c`, `include/linux/memcontrol.h`, and `include/linux/page-flags.h`.

## Evidence and checked branches

A read-only/no-analysis pass on the existing Ghidra project `vendor-4.19.Image` exported the 204-instruction function body, pseudocode and entry xrefs to `memcg-kmem-charge-ghidra-evidence-20261213.json`; grep-friendly views are the adjacent `.s`, `.c`, and `-xrefs.tsv` files. The body spans `0xffffff80083f7edc–0xffffff80083f820b`. SHA-256 values: JSON `d5ea5d58b5fbc54b47dea79996efb47e6d57814ba9b26007e564f1360f86e76d`, raw listing `6ff8f3395156f4a10b6e3932db8e3366aa99c882444eda2b5a730d33305ab8c4`, pseudocode `a218a870dd418ab02183fd2a6050fee3b549eb2e628504c69655c1bd2cd1e2de`, and call/data-target KALLSYMS lookup `98b7eeefd5870567e7c38b3771d26e1764010206ef9b6f7aad196be049f9fdc5`. Ghidra records two entry references: the selected allocator call at `0xffffff8008398298` and one data reference at `0xffffff8009296ce0`.

The factory body matches the active `memcg_kmem_charge()` flow at `mm/memcontrol.c:2678–2693`: the `memory_cgrp_subsys_enabled_key` gate and the interrupt / missing-`mm` / task-state bypass return zero, consistent with active `memcg_kmem_bypass()`'s `PF_KTHREAD` gate; the exact task-flag field offset is not reconstructed in this review; otherwise it obtains the current task's memory cgroup, compares it with factory `root_mem_cgroup`, skips charging for root, and releases the acquired CSS reference before returning. Factory KALLSYMS identifies the global key at `0xffffff8009dc7870`, `memory_cgrp_subsys_on_dfl_key` at `0xffffff8009dc7874`, and `root_mem_cgroup` at `0xffffff8009d73ba8`.

For a non-root cgroup, the Image computes `nr_pages = 1 << order` and calls `try_charge(memcg, gfp, nr_pages)` at `0xffffff80083f7fac`. On success, the inlined `memcg_kmem_charge_memcg()` body follows the active helper at `mm/memcontrol.c:2638–2667`: if the memory controller is not on the default hierarchy, it charges `memcg->kmem`; a failed charge with `__GFP_NOFAIL` is accounted anyway, while other failures call `cancel_charge()` and return `-ENOMEM`. Successful accounting stores `page->mem_cgroup`; the outer path sets `PageKmemcg` and then drops the CSS reference. The Image tests GFP bit `0xb`; active `include/linux/gfp.h` defines `___GFP_NOFAIL=0x800`. Image clears page-type bit `0x200`, matching `PG_kmemcg=0x00000200` and `__SetPageKmemcg()` in active `include/linux/page-flags.h:710,726–748`.

Factory KALLSYMS resolves the helper targets as `get_mem_cgroup_from_mm` (`0xffffff80083f58f0`), `try_charge` (`0xffffff80083f738c`), `cancel_charge` (`0xffffff80083f7d74`), `page_counter_try_charge` (`0xffffff80083f4a6c`), `page_counter_charge` (`0xffffff80083f4990`), and RCU lock/unlock (`0xffffff80082c0a54` / `0xffffff80082c0a68`). The complete target map is retained in `memcg-kmem-charge-kallsyms-targets-20261213.txt`; named key/root globals are in `memcg-kmem-charge-kallsyms-data-20261213.txt`.

The captured config artifact `stock-config-exact-autoconf-20261205.h` (SHA-256 `905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb`) has `CONFIG_CGROUPS`, `CONFIG_MEMCG`, `CONFIG_MEMCG_SWAP`, and `CONFIG_MEMCG_KMEM` enabled. This archive is consistent with the compiled paths but is not cryptographically bound to this Image. Runtime static-key values, default-hierarchy state, current task/cgroup, charge success, and page/order are not inferred.

## Result and limits

The allocator's conditional memory-cgroup charge and return/cleanup path agrees with the active reconstruction at bounded source-semantic scope; no confirmed mismatch or source patch was found. The factory has inlined the body of `memcg_kmem_charge_memcg()` into this exported function, so the separately retained standalone symbol is not expected at this call site. This review does not close `try_charge()` internals, all memcg/accounting callers, allocator slowpath as a whole, effective boot-time SLUB order, or compiled-object/layout parity. Row 845 remains Partial. Static only; no build, test, config generation, device action, boot or flash.
