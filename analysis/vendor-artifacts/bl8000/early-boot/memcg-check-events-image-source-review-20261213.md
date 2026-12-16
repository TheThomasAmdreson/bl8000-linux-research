# Factory memcg event check from uncharge batch — Image/source review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Ghidra auto-named body `FUN_ffffff80083fa01c`, range
  `0xffffff80083fa01c..0xffffff80083fa23b` (136 instructions); mapped by
  argument and body behavior to `memcg_check_events()`.
- Exported from saved `vendor-4.19.Image` program using Ghidra 12.2
  `-readOnly -noanalysis`; no Image import, reanalysis or project mutation.
  Evidence: `memcg-check-events-ghidra-evidence-20261213.json`; indexed with
  hash and xrefs.
- Captured config SHA-256:
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`
  (`CONFIG_NUMA` unset, single-node `MAX_NUMNODES` path).
- Active `mm/memcontrol.c` SHA-256 remains
  `8ee0adc2424901316c7d351559ed5c4504033bab721b89f2405244e889b104e5`.

## Checked branch

Factory `uncharge_batch()` calls the body at `0xffffff80083fa71c` with the
gather's memcg in `x0` while local interrupts are masked; the caller restores
the prior DAIF state after return. The active C source also passes
`ug->dummy_page`, but the captured single-node specialization eliminates page
to node selection, so the factory call site has no meaningful second argument.
The body implements the
`memcg_check_events()` gate at active `mm/memcontrol.c:789–810`:

1. Compare per-CPU page-event count with the threshold event target; when due,
   advance that target by `0x80` and continue. If not due, return without
   threshold or soft-limit processing.
2. Check the soft-limit target and, when due, advance it by `0x400`.
3. Walk the memcg hierarchy for threshold crossing checks. When the soft-limit
   gate is due and a page is supplied, update the soft-limit tree using that
   page. With the captured single-node config, the optional NUMA-info event
   gate/update in the source is compiled out, matching the Image branch.

The same retained body includes the soft-limit tree update branch. It walks
the memcg ancestors, computes positive excess as memory usage minus soft limit
(clamped to zero), and enters the tree update when excess is nonzero or the
per-node record is already on the tree. Under the tree lock it removes an
existing record, updates its excess, inserts a nonzero record by excess order,
and unlocks. With the captured single-node build, page-to-node selection
reduces to the single node record, matching `mem_cgroup_page_nodeinfo()` and
`soft_limit_tree_from_page()` at `mm/memcontrol.c:507–527` and the update and
insert/remove helpers at `529–638`. The listing shows lock/unlock calls at
`0xffffff80083fa1b4`/`0xffffff80083fa178`, `rb_prev()` at
`0xffffff80083fa1d8`, `rb_insert_color()` at `0xffffff80083fa164`, and the
tree erase call at `0xffffff80083fa1e8`; the latter's exact KALLSYMS identity
is not asserted here.

These are static gate and ordering observations. They do not establish that a
threshold was due, any eventfd was signaled, or a soft-limit tree changed at
runtime.

## Disposition and limits

No source discrepancy or patch was found at the checked event-gate and
soft-limit update scope.
Ghidra records six incoming calls and one data reference; computed or
unrecorded references are not excluded. Exact factory KALLSYMS identity is not
asserted. RCU, eventfd, root-iteration and individual RB primitive
implementations are not closed by this report. Static only; no config
generation, build, test, device operation, boot or flash was performed.
