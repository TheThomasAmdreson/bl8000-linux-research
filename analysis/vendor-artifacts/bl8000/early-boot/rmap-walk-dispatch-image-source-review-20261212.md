# Factory `rmap_walk()` dispatch Image/source review — 2026-12-12

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `rmap_walk` to `0xffffff80083dca64`; its 16
instructions span `0xffffff80083dca64..0xffffff80083dcaa3`. One saved-project
Ghidra 12.2 read-only/no-analysis export produced:

- `rmap-walk-dispatch-ghidra-export-20261212.{json,s,c}`
- `rmap-walk-dispatch-ghidra-xrefs-20261212.tsv` (three direct calls and one
  data reference)

The two dispatch targets are factory `rmap_walk_file`
(`0xffffff80083ddc60`) and `rmap_walk_anon` (`0xffffff80083dd9cc`), already
covered with the target-VMA branches in
`rmap-walk-target-vma-image-source-review-20261212.md`. Active source
`mm/rmap.c` SHA-256 is
`f2c28d35b7b1ff48ff9e85a863f558e90521dbef7ff3c82def02445fcf98e993`;
`include/linux/page-flags.h` SHA-256 is
`47faf46ed24ee90765327f8f5612a5b4ad2cc1e539bc47ee3d1a32fb4f378485`.
The captured factory config has `CONFIG_KSM` unset.

## Checked branch

The Image's first test canonicalizes a compound-tail page when its tagged
head-page pointer is present. It then tests the page's anon mapping flag:
clear dispatches to `rmap_walk_file(page, rwc, false)`; set dispatches to
`rmap_walk_anon(page, rwc, false)`. This matches active
`mm/rmap.c:1916–1925`: `PageKsm` is compiled false for the captured
`CONFIG_KSM=n` config, after which `PageAnon` selects the anon path and the
fall-through selects file mapping. The Image passes the unlocked flag as
zero to both helpers, matching `rmap_walk()` source.

No confirmed discrepancy was found and no source patch was made.

## Limits and next edge

This closes only the unlocked `rmap_walk()` page-type dispatch. It does not
close all three callers, the helper bodies beyond their separately reviewed
anon/file target branches, KSM-enabled builds, or runtime page type/mapping
state. The separately exported `rmap_walk_locked()` dispatcher is now covered
by `rmap-walk-locked-image-source-review-20261212.md`. The allocator/reclaim
and overall boot audits remain open. No build, test, generated config, device
operation, boot or flash was performed.
