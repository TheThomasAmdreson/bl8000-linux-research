# Factory workingset shadow encoding and refault restoration — Image/source review

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Evidence and identities

The saved Ghidra 12.2 project
`analysis/vendor-artifacts/bl8000/ghidra-project/bl8000-vendor-4.19-corrected`
was queried read-only with `-readOnly -noanalysis`; the Image was not
re-imported or reanalyzed and the project was not written.

| Factory function | Exact KALLSYMS identity and VA | Saved evidence |
|---|---|---|
| Eviction encoder | `workingset_eviction`, `0xffffff80083ca2e4` | `workingset-eviction-ghidra-export-20261213.txt` (raw/pseudocode, SHA-256 `b0f936ec24cbb867621a17b4a6f02769f78847b0d724e392dfcd3ef6bd365c2e`); `workingset-eviction-ghidra-xrefs-20261213.tsv` (2 refs, SHA-256 `58d87271b38c2cd3b6418ccff58ace32e474a028cbadc9121d9bc07aa2a58a3c`) |
| Refault decoder | `workingset_refault`, `0xffffff80083ca3ac` | `workingset-refault-ghidra-export-20261213.txt` (raw/pseudocode, SHA-256 `c2dcd14f54b6d41defe3f3b195699abc4a4658b8575cb2fde9942b41be19cb00`); `workingset-refault-ghidra-xrefs-20261213.tsv` (2 refs, SHA-256 `7e6d8a42a333f0d5ca1c34a748331278710cad76f6cf805e3fd895ad7eb91cb1`) |
| Page-cache caller | `add_to_page_cache_lru`, `0xffffff800838ea5c` | `workingset-refault-caller-ghidra-export-20261213.txt` (raw/pseudocode, SHA-256 `b0264efbdcc1c122f97f099326d147b7c8a4b8e7705f28d03003cc7f374ef810`) |
| VM-stat name table | `vmstat_text`, `0xffffff8009a1a208` | `workingset-vmstat-text-table-image-data-20261213.txt` (decoded entries plus the four raw pointers, SHA-256 `9ab6292b240bda4f55582e0ea6ed4a043c8b29a1fe3796e143bf0e192d3af608`) |

KALLSYMS identity/range lookup is retained in
`workingset-kallsyms-lookup-20261213.txt` (SHA-256
`81df94a5180db02c4d49333141165fe2f250d6c62f83a517c646956585d81436`).

Factory `workingset_eviction()` calls exact KALLSYMS target
`__ll_sc_atomic64_add_return` at `0xffffff800864e4c0` for `lruvec->inactive_age`.
The helper and global `bucket_order` at `0xffffff8009d73910` are resolved in
`workingset-kallsyms-lookup-20261213.txt`. Ghidra records the selected
`workingset_eviction()` caller in `__remove_mapping()` at
`0xffffff80083aaa8c`. The `workingset_refault()` caller is
`add_to_page_cache_lru()` at `0xffffff800838eadc`.

## Factory behavior verified

`workingset_eviction()` encodes the shadow entry as follows:

| Bits | Image behavior |
|---|---|
| 0–1 | Exceptional-entry marker `2` |
| 2 | Copies the evicted page's bit 6 into the shadow tag (`2` versus `6`) |
| 3–18 | `memcgid`; the factory refault decoder extracts 16 bits starting at bit 3 |
| 19 and above | `inactive_age >> bucket_order` |

The raw listing at `0xffffff80083ca370..0xffffff80083ca398` tests page bit 6,
selects tag value 2 or 6, shifts the timestamp into bit 19+, and ORs the
memcg/node field at bit 3. The captured stock config has `CONFIG_MEMCG=y` and
`CONFIG_NUMA` unset, matching this single-node field layout. The config has
captured provenance but is not cryptographically bound to this Image.

`workingset_refault()` decodes memcg ID from `(shadow >> 3) & 0xffff` and the
timestamp from `shadow >> 19`, restores the bucket granularity, then compares
the wrapped distance against the active-file LRU size. On an eligible refault
it sets page bit 5, advances `inactive_age`, and increments lruvec counters
9 and 10. When shadow bit 2 is set, it also sets page bit 6 and increments
counter 11. The exact KALLSYMS `add_to_page_cache_lru()` caller passes the page
and shadow to this void refault helper and then queues the page in the pagevec;
it does not perform those activation/restoration operations itself. The
factory `vmstat_text` pointer table independently places
`workingset_refault`, `workingset_activate`, `workingset_restore`, and
`workingset_nodereclaim` at consecutive entries 22–25. The node-stat region
starts at entry 13 for this config, so `workingset_restore` is node-stat index
11, matching the Image increment argument at `0xffffff80083ca608`.

The factory bytes prove that page bit 6 is copied and restored. Calling that
bit `PG_workingset` follows the BL8000 migration/page-flags reconstruction in
`factory-pageflags-migration-image-source-review-20261213.md`; its semantic
label is corroborated by the adjacent 4.19 source, not by a bit-name string in
the Image.

## Active-source comparison and correction

Before this review, active `mm/workingset.c` packed only exceptional marker,
node ID and memcg ID: the timestamp began at bit 18 for the captured
single-node/MEMCG config. It neither stored nor restored the page bit-6 tag,
and the active caller passed only the shadow pointer and performed activation
outside the helper. Those choices do not match the factory format or call
contract.

Restored the factory path under
`CONFIG_MACH_MT6877 && CONFIG_MEMCG && !CONFIG_NUMA`:

* `mm/workingset.c` adds one shadow tag bit, shifting the timestamp to bit 19;
  it packs/unpacks the mapped `PageWorkingset` state and gives the target
  helper the page argument. The factory path sets `PageActive`, advances the
  same lruvec age, and restores bit 6 plus `WORKINGSET_RESTORE` on eligible
  refaults.
* `mm/filemap.c` now calls the page-and-shadow, void-return factory variant;
  its non-factory branch retains the previous boolean helper/caller behavior.
* `include/linux/mmzone.h` and `mm/vmstat.c` add the factory's restore counter
  at the matching position for MT6877.
* `include/linux/swap.h` declares the configuration-specific call contract.

Current source SHA-256 values:

| File | SHA-256 |
|---|---|
| `mm/workingset.c` | `aa72b0590ddd82461b73f68579458503e77c3670cadd4e38e1711c46a7da18a1` |
| `mm/filemap.c` | `6ac8855e4f2a69a249c7faefb58d4736b224df0baa694a630944755aa116974e` |
| `include/linux/swap.h` | `4e836cf92691f683fdc60f6196cd04833eb66e04c26b152d34417acc9c32cc26` |
| `include/linux/mmzone.h` | `c163949562161345056cae63509fe8677eb95c4ad16ef5de3588fb6b5f0de940` |
| `mm/vmstat.c` | `fe6ec1c3259a9d0068fbf6a3b1d6c36a650841da8b7738a351ba8e54d21e196c` |

## Limits and disposition

This is a bounded static correction for the factory configuration, not a
claim about runtime page flags, cgroup lifetime, refault frequency, or the
first-boot path. The captured config/Image binding remains a provenance caveat;
the guard intentionally limits the reconstructed shadow layout to the
MT6877+MEMCG+non-NUMA target. No build, test, generated config, device action,
boot, or flash was performed. `git diff --check` reported no whitespace
errors. Allocator/IRQ checklist row 845 remains Partial for its other
slowpath, migration, reclaim and accounting branches.
