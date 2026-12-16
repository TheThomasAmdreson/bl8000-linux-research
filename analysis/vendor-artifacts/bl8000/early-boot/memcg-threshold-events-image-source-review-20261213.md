# Factory memcg threshold-array event processing — Image/source review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Ghidra auto-named body `FUN_ffffff80083ff468`, range
  `0xffffff80083ff468..0xffffff80083ff5eb` (97 instructions), called from the
  event-check body with `(memcg, swap-selector)`.
- Saved-program Ghidra 12.2 export used `-readOnly -noanalysis`; no Image
  re-import or project mutation. Evidence:
  `memcg-threshold-events-ghidra-evidence-20261213.json`, indexed with hash
  and xrefs.
- Active `mm/memcontrol.c` SHA-256:
  `8ee0adc2424901316c7d351559ed5c4504033bab721b89f2405244e889b104e5`.

## Checked branch

The caller supplies `swap=0` for the memory threshold array and `swap=1` for
the memsw array. The factory body takes the RCU read lock, selects the
corresponding primary threshold-array pointer, and unlocks/returns if the
array is null. For ordinary memcgs, it reads memory or memsw usage. For the
root memcg, it walks the memcg tree and sums cache and RSS, adding swap state
for the memsw selector. This matches `__mem_cgroup_threshold()` calling
`mem_cgroup_usage()` at `mm/memcontrol.c:3565–3580` and
`3052–3071`.

It loads `current_threshold`, walks backward signaling entries whose
threshold exceeds current usage, then walks forward signaling entries at or
below usage, and stores the resulting current index. This matches the two
crossing loops and index update at `mm/memcontrol.c:3582–3611`. Eventfd
signaling occurs only on those static crossing branches; no runtime threshold
state or signal is inferred.

## Disposition and limits

No discrepancy or source patch was found for this threshold-array function at
bounded scope. The body maps by its selector, threshold-array operations and
caller role; exact factory KALLSYMS identity is not asserted. RCU primitives,
eventfd internals and root-iteration helper implementation are not separately
closed here. Ghidra records four incoming calls and one data reference;
computed or unrecorded references are not excluded. Static only; no config
generation, build, test, device operation, boot or flash was performed.
