# Factory `shrink_slab()` / `do_shrink_slab()` reclaim path

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory symbols: `shrink_slab` at VA `0xffffff80083aa640`, Image offset
`0x32a640`; `do_shrink_slab` at VA `0xffffff80083af1ac`, Image offset
`0x32f1ac`.  
Active source at review time: `mm/vmscan.c`, SHA-256
`8941df3077aed8ecefd43fc4ccbab29d7a1aa30fa1f3a24f0bea9f51ef51d3c2`.

## Evidence and call chain

The saved Ghidra 12.2 project was opened read-only with analysis disabled. The
retained function exports contain pseudocode and raw instructions:
`shrink-slab-ghidra-export-20261212.txt` and
`do-shrink-slab-ghidra-export-20261212.txt`. Exact-address incoming references
are retained in `shrink-slab-ghidra-xrefs-20261212.txt` and
`do-shrink-slab-ghidra-xrefs-20261212.txt`. Factory KALLSYMS decoded from the
same Image resolves both names exactly; decoded table integrity checks pass
in `shrink-slab-stock-kallsyms-targets-20261212.txt`.

Factory `shrink_node()` calls `shrink_slab()` at `0xffffff80083af830`.
Other direct callers are `drop_slab()` at `0xffffff80083aa93c` and
`drop_slab_node()` at `0xffffff80083aa608`. The selected allocator route is
`__alloc_pages_nodemask()` → direct reclaim → `try_to_free_pages()` →
`shrink_node()` → `shrink_slab()` → `do_shrink_slab()`.
`do_shrink_slab()` has three callsites in `shrink_slab()` at
`0xffffff80083aa754`, `0xffffff80083aa790`, and `0xffffff80083aa878`.
These are static call edges; they do not prove any shrinker ran or reclaimed
objects at runtime.

The authenticated factory config is
`diagnostics/android-stock-boot-20261130/kernel-config.txt`, SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
It enables `CONFIG_MEMCG`, `CONFIG_MEMCG_SWAP`, and `CONFIG_MEMCG_KMEM`.
`stock-config-exact-autoconf-20261205.h` is a derived preprocessor view of that
captured config, SHA-256
`905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb`.

## Bounded source comparison

| Factory Image path | Active source correspondence | Result |
|---|---|---|
| `shrink_slab`, `0x32a640..0x32a903`: chooses per-memcg shrinking for a non-root active memcg; the factory body walks the node's shrinker bitmap, resolves IDs, clears stale/empty bits, retries after the clear, and restores the bit if objects reappear. | `shrink_slab()` / `shrink_slab_memcg()`, `mm/vmscan.c:572–647`, plus the wrapper at `:669–715`. | Branches and retry/order behavior correspond at bounded control-flow scope. The node-indexed map and callback results are runtime-dependent. |
| Same function: for the global shrinker list, try-read-locks `shrinker_rwsem`, calls `do_shrink_slab`, normalizes `SHRINK_EMPTY`, accumulates results, breaks on lock contention while forcing a nonzero progress indication, unlocks and reschedules. | `shrink_slab()`, `mm/vmscan.c:669–715`. | Matches at bounded source-semantic scope. |
| `do_shrink_slab`, `0x32f1ac..0x32f633`: invokes `count_objects`; returns immediately for zero/`SHRINK_EMPTY`; uses node 0 when the shrinker is not NUMA-aware; atomically takes and clears deferred scan count; when `seeks != 0`, computes the priority-scaled delta `(freeable >> priority) * 4 / seeks`; when `seeks == 0`, computes `freeable >> 1`; applies negative-count recovery and upper/lower scan bounds. The zero-seeks branch is raw-instruction-confirmed at `0x32f27c..0x32f2a0` and `0x32f4f4..0x32f504`. | `do_shrink_slab()`, `mm/vmscan.c:447–513`. | The Image's explicit zero-seeks fallback was missing from active source and has been restored below. Whether a runtime shrinker has `seeks == 0` is unknown. |
| Same body: emits start trace; scans in `batch` (default 128) chunks while the target is at least a batch or covers the remaining freeable set; initializes both scan-control counters; stops on `SHRINK_STOP`; accounts actual `nr_scanned`, yields, and retains/subtracts deferred work atomically. | `do_shrink_slab()`, `mm/vmscan.c:515–567`. | Matches at bounded source-semantic scope, including the use of actual callback-updated scan count for residual work. |

The helper's KALLSYMS identity is exact. Ghidra pseudocode contains compiler
and CFI instrumentation; it is not treated as source text. The comparison is
of branch order, data flow and callback arguments against the active Linux
4.19 source. The factory `shrink_slab_memcg` is inlined into the factory
`shrink_slab` body, so no separate entry was inferred from the absence of a
standalone symbol.

## Confirmed active-config discrepancy and correction

At audit time the active
`arch/arm64/configs/bl8000_initramfs_defconfig` had `CONFIG_CGROUPS=y` but did
not request `CONFIG_MEMCG` or `CONFIG_MEMCG_SWAP`. The exact factory config
enables both; active `init/Kconfig` declares `MEMCG_KMEM` as default `y` when
`MEMCG && !SLOB`. Its slab allocator choice defaults to SLUB, and the factory
config confirms `CONFIG_SLUB=y`. The active defconfig has not been resolved
after this edit, so the exact generated candidate values are not claimed.
Without `MEMCG`, the candidate would omit the factory memcg slab-reclaim path.

Restored `CONFIG_MEMCG=y` and `CONFIG_MEMCG_SWAP=y` in the active BL8000
defconfig. `CONFIG_MEMCG_KMEM` is Kconfig-derived and was not forced manually.
This edit is based on the factory-provenance config, not the Xiaomi tree or
attempt #103. No Kconfig generation or build was run, so resolution of the
edited defconfig is deliberately unverified.

## Result and limits

The confirmed zero-seeks branch mismatch was corrected in active
`mm/vmscan.c` (post-edit SHA-256
`44fee78764888c59beabf4d5d371b89249c1858870b297debb4f81ed5fc00eec`) by
using `freeable >> 1` when `shrinker->seeks` is zero. The factory config
omission was corrected in the active defconfig (post-edit SHA-256
`4a6496dacd6582a9ba054873e2afaf59225e389ba295315619a436546627e519`). After these
edits, both factory bodies match active `mm/vmscan.c` at bounded static
control-flow/semantic scope. Post-edit `mm/vmscan.c` SHA-256 is recorded in
the continuation checkpoint; its pre-edit hash is listed above. No claim is
made about shrinker registration order, specific cache contents, runtime
locking, callback returns, reclaimed object count, compiler layout or
object-byte parity. Other allocator slowpath, reclaim, accounting and trace
paths remain open. No build, test, generated config, device operation, boot
or flash was performed.
