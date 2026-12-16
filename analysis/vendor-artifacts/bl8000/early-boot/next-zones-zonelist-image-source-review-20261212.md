# Factory `__next_zones_zonelist()` Image/source review — 2026-12-12

## Identity and evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `__next_zones_zonelist()` to VA
`0xffffff80083b7bf8` (Image offset `0x337bf8`). The saved Ghidra 12.2 project
was queried with `-readOnly -noanalysis`; no Image import or project analysis
was run. The bounded export contains pseudocode and all 12 instructions in
`next-zones-zonelist-stock-export-20261212.txt` (SHA-256
`a7b7e65d93db130aa1dab0997c30ecf7a34a61b12df9c6db4d5d964246461b05`). The
incoming-reference export is
`next-zones-zonelist-stock-xrefs-20261212.tsv` (SHA-256
`c695f9e54e715b48397e080071fea2ce258c382146d96a7a88ce8274ffda5b85`), with
30 references: 29 direct call references from `__alloc_pages_nodemask`,
`get_page_from_freelist`, direct compaction, reclaim and compaction helpers,
plus one data reference with no containing function in this export.

## Checked branch and active-source correspondence

The function receives the zoneref cursor, highest allowed zone index, and
optional nodemask. The Image advances by one 16-byte zoneref while the
`zone_idx` at cursor offset `+8` exceeds `highest_zoneidx`, then returns the
first cursor that passes the test. Its `nodes == NULL` and `nodes != NULL`
branches have the same generated loop in this Image.

The factory config has `# CONFIG_NUMA is not set`. In active
`mm/mmzone.c:47–52`, `zref_in_nodemask()` therefore compiles to constant true.
Consequently active `mm/mmzone.c:64–70` reduces for either nodemask branch to
the same zone-index scan seen in the Image; the nodemask filtering predicate
is correctly absent from this non-NUMA build. The active helper returns the
cursor without advancing past the accepted entry, matching the Image's final
`ret`. The inline caller gate in `include/linux/mmzone.h:986–993` separately
returns the current cursor immediately when the nodemask is NULL and its
zone index is already in range.

This closes the shared zonelist cursor helper at bounded source-semantic
scope for the provenance-backed non-NUMA config. It covers the Image call
edges used by allocator/reclaim walks; it does not prove which zoneref, zone
index, or node was selected at runtime.

## Limits

No source patch was needed. This review does not close the allocator slowpath,
all reclaim helpers, page/vmstat trace callback registration, compiler-object
parity, or runtime allocation outcome/virq. No build, test, generated config,
device operation, boot, or flash was performed.
