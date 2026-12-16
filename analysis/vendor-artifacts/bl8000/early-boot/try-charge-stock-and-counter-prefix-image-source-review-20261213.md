# Factory `try_charge()` stock and counter prefix — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS: `try_charge`, VA `0xffffff80083f738c`.  
Active source: reconstructed `mm/memcontrol.c`.

## Evidence and checked prefix

A focused read-only/no-analysis Ghidra export from the saved `vendor-4.19.Image` project contains the entire factory function (634 instructions, VA range `0xffffff80083f738c–0xffffff80083f7d73`), pseudocode and 10 incoming entry references. Files: `try-charge-ghidra-evidence-20261213.json`, adjacent `.s`, `.c`, and `-xrefs.tsv`; factory global/helper identities are in `try-charge-kallsyms-targets-20261213.txt`. Image SHA-256 above is independently verified by the export index.

This review compares only the charge-stock and first-counter prefix, not the full 634-instruction body. After the root-cgroup fast return, factory code sets `batch=max(nr_pages,0x20)` and initializes the retry budget to 5. For `nr_pages<=32`, it saves IRQ state, reads the per-CPU `memcg_stock` entry (`cached` memcg pointer and page count), consumes the count when both identity and capacity match, restores IRQ state, and returns success. The Image identifies `memcg_stock` at `0xffffff8009d46770`. Active `consume_stock()` at `mm/memcontrol.c:1989–2009` and `MEMCG_CHARGE_BATCH=32` at `include/linux/memcontrol.h:322` match this bounded branch.

On stock miss, the factory checks `memory_cgrp_subsys_on_dfl_key` (`0xffffff8009dc7874`) together with `do_swap_account` (`0xffffff8009d73bb0`) to select whether legacy memory+swap accounting applies, matching active `do_memsw_account()` at `mm/memcontrol.c:98–101`. When enabled, it attempts the memsw counter at factory memcg offset `+0x1e8`; then it attempts the memory counter at `+0x118`. If memory charging fails after memsw succeeded, it uncharges memsw. A failed memsw charge selects that counter as `mem_over_limit` and disables swap reclaim; memory failure selects the memory counter. If the batch charge fails and `batch>nr_pages`, the factory reduces batch to `nr_pages` and retries. This corresponds to active `try_charge()` at `mm/memcontrol.c:2193–2227`.

## Result and limits

The prefix's stock consume, legacy memsw/memory counter ordering, rollback, over-limit selection, may-swap state, and batch-size retry agree with active source at bounded scope. No discrepancy or source patch was found. The remaining factory `try_charge()` branches—atomic/PF_MEMALLOC forcing, memcg reclaim, task-move wait, retry exhaustion, memcg OOM, force-charge and restocking/high-event tail—are **not** closed by this report. Nor does it prove that the selected GIC `kmalloc-512` request enters `memcg_kmem_charge`; its factory GFP/cache-accounting inputs do not establish that branch. Runtime counters/stock/default-hierarchy state are unknown. Static only; no build, test, config generation, device action, boot or flash.
