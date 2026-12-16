# Factory reverse-map walk with a target VMA — 2026-12-12

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory config capture SHA-256:
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
The saved Ghidra 12.2 project was used read-only with analysis disabled.

## Factory evidence

| Factory function / branch | Evidence | Recovered behavior |
|---|---|---|
| `try_to_unmap` at `0xffffff80083dd244` | `try-to-unmap-ghidra-export-20261212.txt`, exact incoming references in `try-to-unmap-ghidra-xrefs-20261212.txt` | Constructs the reverse-map control object with the `flags` argument, a third incoming value at control offset `+8`, callback pointers beginning at `+16`, and dispatches to anon/file walkers. The two code callers are `shrink_page_list()` and `migrate_pages()`. |
| `rmap_walk_anon` at `0xffffff80083dd9cc` | `rmap-walk-anon-file-ghidra-export-20261212.txt`, exact refs in `rmap-walk-anon-ghidra-xrefs-20261212.txt` | When control offset `+8` is non-NULL, computes `vma_address(page, target)` from VMA start/file offset and calls `rmap_one(page, target, address, arg)` once, then returns. The normal anon-vma lock and interval-tree walk run only when the target slot is NULL. |
| `rmap_walk_file` at `0xffffff80083ddc60` | `rmap-walk-anon-file-ghidra-export-20261212.txt`, exact refs in `rmap-walk-file-ghidra-xrefs-20261212.txt` | After mapping lookup and the ordinary read-lock path, a non-NULL control offset `+8` produces one `vma_address()`/`rmap_one()` call and jumps to lock cleanup; otherwise it iterates the mapping's VMA interval tree. |
| `shrink_page_list()` callsite | `shrink-page-list-ghidra-export-20261212.txt`, call at `0xffffff80083ab218` | Loads the third `try_to_unmap()` argument from `scan_control + 0x30`. |
| `migrate_pages()` callsite | `try-to-unmap-migrate-callsite-ghidra-export-20261212.txt`, call at `0xffffff80083f3d68` | Explicitly zeros `x2` immediately before calling `try_to_unmap()`, so this caller selects the ordinary all-VMA walk. |
| `reclaim_pages_from_list()` at `0xffffff80083abc98` | `reclaim-pages-from-list-ghidra-export-20261212.txt`; callers at `reclaim_pte_range()` VAs `0xffffff800849ce78` and `0xffffff800849cf6c` | Its local `scan_control` is initialized from the function's VMA argument and passed to `shrink_page_list()`. Captured config enables `CONFIG_PROCESS_RECLAIM=y`; the active tree does not yet contain that optional `/proc` feature's Kconfig/caller implementation. |

KALLSYMS exact names for the two reverse-map walkers and their interval-tree,
mapping and lock helpers are recorded in
`rmap-walk-anon-file-kallsyms-targets-20261212.txt`. The saved pseudocode uses
generic field names; the raw conditional branches and the caller's `x2` value
are the evidence for the slot and behavior. The adjacent Xiaomi tree calls
this optional slot `target_vma` and has the same overall branch shape; that is
corroboration only. The Image and its factory callsites independently establish
the behavior for BL8000.

## Active-source restoration

The reconstruction lacked the third argument, the control-object slot, and
both single-VMA branches. Restored them in `include/linux/rmap.h`, `mm/rmap.c`
and `mm/vmscan.c`; `shrink_page_list()` now forwards `sc->target_vma`, matching
the factory `scan_control + 0x30` load. Existing non-target callers pass NULL,
matching the factory `migrate_pages()` callsite and the all-VMA behavior. No
generated config or build was run. The separate `CONFIG_PROCESS_RECLAIM` /
`reclaim_pte_range()` source gap remains open and is not claimed complete.

## Limits

This verifies the optional-target slot and direct anon/file callback branches,
plus their direct-reclaim call argument. It does not close the missing
process-reclaim Kconfig/procfs caller, every reverse-map caller, full reclaim
accounting or TLB-flush execution, runtime VMA/page state, or compiler/object
parity. Factory config disables KSM, so this review does not generalize the
target-VMA path to KSM pages. Static only; no build, test, config generation,
device operation, boot or flash.
