# Factory allocator task GFP context: NOIO, NOFS and NOCMA

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory function: `__alloc_pages_nodemask`, VA `0xffffff800839815c`; selected
inlined task-context branch at `0xffffff80083983d4..0xffffff8008399160`.  
Saved raw listing SHA-256:
`f2e14a75835be8b0e763b57f7c31975dbc84ebd2cd738211b3ce7c425f1af70b`.  
Active source after correction: `include/linux/sched.h` SHA-256
`5207e4ee7a9a01b638856ca275df254da1a50cf0973bc48ca21aeb4e13e5827a`;
`include/linux/sched/mm.h` SHA-256
`f2def09112c764b77380b15509d1e7dd0821be2ef11833680cbd04ac2d9c6ed0`.

## Factory branch and source mapping

The checked path is reached after the first `get_page_from_freelist()` returns
NULL, before the inlined slowpath prepares reclaim/compaction policy. At
`0xffffff80083983d8`, the Image reads `current->flags` at task offset `+0x34`
and tests mask `0x100c0000`, which includes `PF_MEMALLOC_NOIO` (`0x00080000`),
`PF_MEMALLOC_NOFS` (`0x00040000`), and a third flag at `0x10000000`.

- If NOIO (`flags` bit 19) is set, the branch clears GFP bits `0xc0`,
  `__GFP_IO | __GFP_FS`.
- Otherwise, if NOFS (bit 18) is set, it clears GFP bit `0x80`, `__GFP_FS`.
- Independently, if bit 28 (`0x10000000`) is set, it clears GFP bit `0x08`,
  `__GFP_MOVABLE`.

The bit meanings follow directly from the factory mask and modified GFP bits;
`CONFIG_CMA=y` is present in the captured stock config
`diagnostics/android-stock-boot-20261130/kernel-config.txt` (SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`). The
nearby BL8000 reference tree independently names bit 28
`PF_MEMALLOC_NOCMA` and has the same `current_gfp_context()` operation, but
the Image branch is the authority for this finding.

The active tree previously handled only NOIO/NOFS. It had no NOCMA task flag
and did not clear `__GFP_MOVABLE` for this task context. This was a confirmed
source mismatch. The minimal correction adds `PF_MEMALLOC_NOCMA=0x10000000`
to `include/linux/sched.h` and the `CONFIG_CMA`-guarded movable-mask clearing
to `current_gfp_context()` in `include/linux/sched/mm.h`; existing NOIO-over-
NOFS precedence is retained. The corrected logic maps to active
`include/linux/sched/mm.h:178–201`.

## Limits

This compares only the inlined task-context flag branch in the factory
allocator. It does not show that NOCMA was set on any particular allocation,
that the first freelist attempt failed at runtime, or that a CMA page would
otherwise have been returned. It does not close the enclosing slowpath's
remaining retry/trace/accounting helpers or establish object parity. The
captured config is a stock-kernel config capture; it is not independently
cryptographically bound to this Image, although the Image itself contains the
compiled NOCMA branch. No build, test, generated config, device action, boot
or flash was run.
