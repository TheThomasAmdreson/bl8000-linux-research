# Factory LRU-size accounting helper — Image/source review (2026-12-13)

## Binary and retained evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Ghidra 12.2 read-only/no-analysis export identifies the function as
`FUN_ffffff80083f5cfc`, VA `0xffffff80083f5cfc` (Image offset `0x375cfc`),
body `0xffffff80083f5cfc..0xffffff80083f5dcb`: 51 instructions and 24
recorded references to entry. The Image does not have a KALLSYMS name
confirmed for this address in the retained lookup. Attribution to source
`mem_cgroup_update_lru_size()` is supported by the function's embedded
format/source-name strings, call arguments, and matching body; it remains a
behavior/source mapping, not a KALLSYMS identity claim. No function-specific
data table is required. JSON SHA-256: `8221f419dab195db4b36ae2c5478da978629a1fabc7c55d9fd68481f45767a4f`.
Raw listing, pseudocode and direct xrefs are adjacent as `.s`, `.c`, and
`-xrefs.tsv`.

## Checked branch and caller

At `0xffffff80083a7258`, factory `FUN_ffffff80083a70e8`
(`__page_cache_release()` behavior-mapped) calls this helper with the selected
lruvec, computed LRU index, zone index from the page's node/zone encoding, and
`-1` for one removed page. This follows list removal under the zone LRU lock.
The helper first checks the memcg-disabled state; when enabled, it addresses
the per-node LRU counter using the equivalent layout expression
`lruvec + zone*0x28 + lru*8 + 0x198`. For negative deltas it subtracts before
checking the resulting signed count. If the count is negative and the one-time
warning has not fired, it sets the guard, formats the
`mem_cgroup_update_lru_size` warning, and executes the warning BRK site. It
then clamps a still-negative counter to zero. Positive deltas are added after
the check. This is static function behavior; it does not establish that any
runtime page took the negative-count warning branch.

## Active-source comparison and limits

Active `mm/memcontrol.c` SHA-256: `8ee0adc2424901316c7d351559ed5c4504033bab721b89f2405244e889b104e5`.
The function body matches active `mem_cgroup_update_lru_size()` at
`mm/memcontrol.c:1170–1193`: `mem_cgroup_disabled()` gate,
`container_of(lruvec, struct mem_cgroup_per_node, lruvec)`, indexed
`lru_zone_size[zid][lru]`, subtract-before-check for negative deltas,
`WARN_ONCE(size < 0, ...)`, reset to zero after warning, and add positive
deltas last. The field declaration is active
`include/linux/memcontrol.h:132`. `CONFIG_DEBUG_VM` is unset in the captured
factory config (`diagnostics/android-stock-boot-20261130/kernel-config.txt`,
SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`);
therefore source `VM_BUG_ON(1)` compiles away, while the `WARN_ONCE` BRK/log
sequence remains. This explains the warning breakpoint without treating it
as a fatal `BUG()` path. The exact runtime counter value is unknown.

No confirmed source discrepancy or patch. Static only; no build, test, config
generation, device access, boot or flash.
