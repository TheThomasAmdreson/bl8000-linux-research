# Factory `kmem_cache_alloc_trace()` → SLUB source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory symbol: `kmem_cache_alloc_trace`, VA `0xffffff80083ecddc` (KALLSYMS).  
Active source: `sources/linux-4.19.191-stock-reconstruction/mm/slub.c`.

## Evidence and checked branch

The saved Ghidra export is `kmem-cache-alloc-trace-ghidra-export-20261213.txt` (SHA-256 `2245e12151a9c1358aad2cf74d6b3047fd29dfa4f4c40cae02ad91356c54e390`); incoming references are in `kmem-cache-alloc-trace-xrefs-20261213.txt` (SHA-256 `c0b33bf9d071e0a5e804f8b53034d055d93b4819df09ebc41d9190fdb9df0d48`). The Image hash and KALLSYMS mapping are independently recorded in `radix-slab-allocator-kallsyms-20261212.txt`. Ghidra project `vendor-4.19.Image` was already analyzed; this was a read-only/no-analysis export.

At entry, the caller return address and requested size are preserved, and the cache pointer/flags feed the inline SLUB allocation body. The checked ordinary allocation flow reads per-CPU freelist/page state, retries on the transaction-id compare/exchange race, and branches to `___slab_alloc` at `0xffffff80083ee160` if no object/page is available. The direct slowpath call is at `0xffffff80083ed0a8`; the caller saves/restores DAIF around it. The fast path removes the current freelist object. Both flow to the common initialization/post-allocation and return tail. This corresponds to active `slub.c:2665–2758` (`slab_alloc_node()` / `slab_alloc()`) and `slub.c:2772–2778` (`kmem_cache_alloc_trace()`). The inner slowpath is separately reviewed in `radix-slab-allocator-image-source-review-20261212.md`.

The late callback-dispatch path preserves the tracepoint argument tuple: caller address, returned object, requested byte size, cache allocation size (`s->size`, loaded from the cache), and GFP flags. Its indirect callback loop is consistent with `trace_kmalloc(_RET_IP_, ret, size, s->size, gfpflags)` and `include/trace/events/kmem.h:12–48`. The branch is guarded by Image state and callback availability; this does not prove a trace callback was active at runtime. The retained config archive has `CONFIG_TRACING=y` and `CONFIG_KASAN=n`, which makes the trace-enabled wrapper and absence of a KASAN allocation callback plausible, but that config archive is not cryptographically bound to this Image.

## Result and limits

The checked fast/slow allocation branch and tracepoint argument order agree with the active reconstruction at bounded semantic scope. No confirmed source discrepancy or patch was found. The factory body is an inlined/optimized expansion, so Ghidra's inferred prototype is not treated as authoritative; KALLSYMS establishes the symbol identity. Runtime freelist state, actual allocation outcome, and whether the tracepoint callback list was enabled remain unknown. This closes only the wrapper-to-SLUB consumer sub-edge; checklist row 845 remains Partial for remaining allocator slowpath/reclaim/accounting branches and effective boot-time cache order. Static only; no build, test, config generation, device action, boot or flash.
