# Factory `warn_alloc()` final diagnostic path

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS symbol: `warn_alloc`, VA `0xffffff8008397fd0`, Image offset
`0x317fd0`; body `0xffffff8008397fd0..0xffffff800839810f`.  
Active source: `mm/page_alloc.c:3468–3524`, SHA-256
`e3a3ded1194df628380408709771276855b15f1937ef8ae05b402dc373a5d0e3`.

## Evidence

There was no retained function body export for this address, so it was queried
once from the saved Ghidra 12.2 project with `-readOnly -noanalysis`; the Image
was not re-imported or re-analyzed. Pseudocode and raw instructions are in
`warn-alloc-ghidra-export-20261212.txt`; exact-address incoming references are
in `warn-alloc-ghidra-xrefs-20261212.txt`; helper names are in
`warn-alloc-helper-targets-stock-20261212.txt`.

The saved xrefs include the allocator failure call at
`0xffffff800839911c` in `__alloc_pages_nodemask()` plus three other direct
code references and one data reference. Relevant helper targets resolve as:
`0xffffff80092315ac` → `___ratelimit`, `0xffffff80082a7870` → `printk`,
`0xffffff8008309650` → `cpuset_print_current_mems_allowed`,
`0xffffff8009225f30` → `dump_stack`, and `0xffffff8009234250` → `show_mem`.

## Branch comparison

| Factory Image offsets | Verified behavior | Active source correspondence |
|---|---|---|
| `0x317fd0..0x318028` | If `__GFP_NOWARN` (`0x200`) is set, return. Otherwise call the shared rate limiter with the static `nopage_rs`; return when rate-limited. | `warn_alloc()`, `mm/page_alloc.c:3502–3510`. Factory `___ratelimit` target is KALLSYMS-confirmed. |
| `0x318050..0x3180a0` | Build and emit the warning with current task name, formatted caller message, GFP mask and nodemask; then print cpuset memory allowance and the stack. | `:3512–3522`. Factory target calls resolve to `printk`, `cpuset_print_current_mems_allowed`, and `dump_stack`. |
| `0x3180a4..0x3180bc` | Enter inlined `warn_alloc_show_mem()` and apply its separate `show_mem_rs` rate limit before diagnostics. No large-node interrupt-suppression branch appears; with factory `CONFIG_NUMA` disabled, `NODES_SHIFT` defaults to 0 and `NODES_SHIFT > 8` is compile-time false. | `:3479–3485`; `include/linux/numa.h:6–9`; captured stock config has `# CONFIG_NUMA is not set`. The `show_mem_rs` call uses the same KALLSYMS `___ratelimit` target. |
| `0x3180c0..0x318108` | Retain node filtering only when not in interrupt context, reclaim is allowed, and either the task is not an OOM victim/PF_MEMALLOC/PF_EXITING or `__GFP_NOMEMALLOC` permits it; then call `show_mem(filter, nodemask)`. | `warn_alloc_show_mem()`, `:3487–3500`. The Image checks `signal->oom_mm`, task flags mask `0x804` (`PF_MEMALLOC|PF_EXITING`), interrupt-state mask, and `__GFP_DIRECT_RECLAIM`, then calls the KALLSYMS-confirmed `show_mem`. |

## Result and limits

The warning throttle, `__GFP_NOWARN` gate, formatted warning arguments,
cpuset/stack diagnostics, and filtered `show_mem()` call match the active
source at bounded semantic scope. No source discrepancy or patch was found.
Internal `___ratelimit()`, cpuset printing, stack dump, and `show_mem()` bodies
were not re-audited here. This does not prove that the branch ran or that
memory was exhausted in any boot. No build, test, generated config, device
operation, boot, or flash was done.
