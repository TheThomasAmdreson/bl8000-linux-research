# Factory memcg list-uncharge wrapper — Image/source review

## Binary and saved evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Ghidra auto-named body `FUN_ffffff80083fa8ac`, range
  `0xffffff80083fa8ac..0xffffff80083fa947`, mapped by list argument and branch
  behavior to active `mem_cgroup_uncharge_list()`; exact factory KALLSYMS name
  is not retained in the consulted symbol exports.
- Read-only Ghidra export:
  `mem-cgroup-uncharge-list-ghidra-evidence-20261213.json`, SHA-256
  `117d1ae0ea3bdea22169762c7f4f69a8fd767438bfada8b35a2f0635bf0fcb37`.
  It contains 39 instructions and five incoming references; computed or
  unrecorded refs are not excluded.
- Active `mm/memcontrol.c` SHA-256:
  `8ee0adc2424901316c7d351559ed5c4504033bab721b89f2405244e889b104e5`.
  Captured config SHA-256:
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`;
  `CONFIG_MEMCG=y`.

## Checked branch

`release_pages()` passes its staged page list to this body at
`0xffffff80083a6a24`. The factory wrapper:

1. Skips work when the global memcg-disabled state is set, and returns for an
   empty list.
2. Initializes the stack `uncharge_gather` to zero, walks the page list, and
   calls the page-uncharge target at `0xffffff80083fa900` for each entry.
3. Flushes the accumulated batch through target `0xffffff80083fa91c` only when
   the gather's memcg field is non-null.

This matches active `mem_cgroup_uncharge_list()` and its inlined
`uncharge_list()` setup at `mm/memcontrol.c:6242–6263`: `mem_cgroup_disabled()`
gate, empty-list return, `uncharge_gather_clear()`, safe list iteration with
`uncharge_page()`, and conditional `uncharge_batch()`. The two callees are
callsite-mapped to these source helpers; their bodies are not claimed as
reviewed here. `CONFIG_MEMCG=y` does not prove memcg is enabled at runtime. No
source discrepancy or patch was found.

## Limits

This closes the list wrapper and its iteration/flush predicates only. The
`uncharge_page()` and `uncharge_batch()` bodies, their accounting and RCU
details, trace/runtime state, and wider allocator/reclaim chain remain open.
No runtime memcg state or free outcome is inferred. No build, test, config
generation, device action, boot, or flash was performed.
