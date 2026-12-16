# Factory `try_charge()` memcg-OOM, force-charge and restock — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory symbol: `try_charge`, VA `0xffffff80083f738c`, range
`0xffffff80083f738c–0xffffff80083f7d73`.  
Active source: reconstructed `mm/memcontrol.c` and existing OOM source.

## Evidence and branches checked

This comparison uses the retained full read-only Ghidra export
`try-charge-ghidra-evidence-20261213.s`, `.c`, `.json`, and
`try-charge-ghidra-evidence-20261213-xrefs.tsv`, plus existing factory
KALLSYMS/call-target reports. The Image hash was independently verified; no
new export was needed.

The saved `try_charge()` pseudocode at `0xffffff80083f7758–0xffffff80083f7a30`
shows the inlined memcg OOM sequence. The factory checks the costly-order
boundary, the memcg `oom_kill_disable` state and the current task's
`in_user_fault` state. When OOM killing is disabled, non-fault callers go to the
skipped/no-memory result; fault callers retain the memcg, GFP mask and order in
the task's memcg-OOM context and return through the asynchronous/no-memory
case. This matches active `mem_cgroup_oom()` at `mm/memcontrol.c:1699–1736` and
the default outcome handling at `2315–2326`. Exact task/memcg field offsets are
not asserted from this review.

For the normal OOM-kill path, the Image marks the memcg subtree under OOM,
calls factory `mem_cgroup_oom_trylock()` at `0xffffff80083f6928`, conditionally
notifies when the lock was acquired, unmarks the subtree, invokes the
memcg-specific OOM selection, and unlocks when required. Repeated factory
`mem_cgroup_iter()` calls at `0xffffff80083f50ac` match the subtree traversals;
KALLSYMS target mapping for `mem_cgroup_oom_trylock()` and `mem_cgroup_iter()`
is retained in `out-of-memory-kill-targets-stock-20261212.txt` and
`shrink-node-chain-kallsyms-lookup-20261212.txt`. The selected underlying
`out_of_memory()` call is at `0xffffff80083f7968` to factory symbol
`out_of_memory()` at `0xffffff8008393f68`; its body and active-source mapping
were reviewed separately in `page-alloc-out-of-memory-selection-image-source-review-20261212.md`.
The inlined `mem_cgroup_out_of_memory()` stages and result mapping agree with
active `mm/memcontrol.c:1400–1420,1738–1753`: lock interruption or a selected
victim/force condition yields the success/retry outcome; no victim yields
failure/force; skipped and async outcomes go to `nomem`. OOM success restores
the retry budget to 5 and marks the attempt as OOM-progressed before retrying.

Factory `nomem` returns `-ENOMEM` unless `__GFP_NOFAIL` is present, in which
case it joins the force-charge path. At `0xffffff80083f7a30` onward, force
charges `nr_pages` to memory and, when legacy memsw accounting is selected, to
memsw, then takes the matching CSS references and returns success. This agrees
with active `mm/memcontrol.c:2323–2338`.

The ordinary successful counter path reaches the factory stock/high-limit
tail at `0xffffff80083f7b14–0xffffff80083f7d70`. It retains the CSS reference
for `batch`, refills the per-CPU memcg stock with `batch - nr_pages` when
positive, drains the stock when its count exceeds 32, then walks the memcg
parents checking memory usage against `memory.high`. Above high, the interrupt
branch schedules the high-work item; otherwise it adds the batch to the task's
over-high counter and sets notify-resume state. This matches active
`done_restock` / `refill_stock()` at `mm/memcontrol.c:2330–2379` at bounded
control-flow scope. Runtime task context, counter values, and asynchronous
work execution are not claimed.

## Result and limits

The factory OOM outcomes, no-memory/force-charge split, forced counter charge,
CSS reference amount, stock refill/drain threshold and memory-high notification
tail match active source at bounded semantic scope. No confirmed source
discrepancy was found; no source patch was made. This closes the compared
`try_charge()` control-flow branches, but not every lower helper implementation,
the memcg hierarchy's runtime state, allocator object/layout parity, or whether
the selected GIC allocation takes this charge path. The larger allocator/GIC
checklist row remains Partial. Static only; no build, test, config generation,
device operation, boot, or flash.
