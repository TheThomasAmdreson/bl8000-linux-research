# Factory page-counter cancel and protected-usage propagation — Image/source review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Ghidra auto-named body `FUN_ffffff80083f48c4`, range
  `0xffffff80083f48c4..0xffffff80083f4987` (49 instructions), behavior-mapped
  to `page_counter_cancel()` with its inlined
  `propagate_protected_usage()` logic. Exact KALLSYMS identity is not asserted.
- Saved-program Ghidra 12.2 export used `-readOnly -noanalysis`; no Image
  re-import or project mutation. Evidence:
  `page-counter-cancel-ghidra-evidence-20261213.json`; its hash and artifact
  state are recorded in `image-export-index.json`.
- Active `mm/page_counter.c` SHA-256:
  `f247f14149092899b06ed6ea69a222e02cc5ea879cc1b1585bad6bf744a31395`.

## Checked branch

`page_counter_uncharge()` at `0xffffff80083f4c50` calls this target with
`(counter, nr_pages)` at `0xffffff80083f4c70`. The body first performs the
atomic subtract-return from `counter->usage`; its returned usage is then used
for protected-usage propagation. If the counter has a parent, it independently
checks the min and low settings/state, clamps each protected usage to the new
usage when the latter is below the threshold (otherwise zero), atomically
replaces the corresponding local `min_usage`/`low_usage`, and propagates the
delta to the parent's `children_min_usage`/`children_low_usage`. The final
negative-result branch reaches the warning path. This matches active
`page_counter_cancel()` and inlined `propagate_protected_usage()` at
`mm/page_counter.c:16–47,55–63`.

The body contains no ancestor loop; this matches the source helper's one-parent
propagation. Hierarchical traversal is in the caller `page_counter_uncharge()`
at `0xffffff80083f4c50`, which iterates `parent` at `+0x20` and calls this
function once per level. Thus the checked uncharge chain covers both the local
usage decrement and each level's min/low accounting transition.

## Disposition and limits

No Image/source discrepancy or source patch was found at bounded scope. Atomic
primitive and warning implementation internals are not expanded in this
report; they are recognized by operation, data flow and source call ordering.
Ghidra records two incoming code references and one data reference; computed
or unrecorded references are not excluded. Runtime counter values are unknown.
Static only; no config generation, build, test, device operation, boot or flash
was performed.
