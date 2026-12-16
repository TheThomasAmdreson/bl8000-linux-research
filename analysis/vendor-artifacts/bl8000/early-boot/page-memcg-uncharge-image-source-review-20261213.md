# Factory per-page memcg uncharge wrapper — Image/source review (2026-12-13)

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The helper is Ghidra auto-named `FUN_ffffff80083fa368` at
`0xffffff80083fa368`; exact local KALLSYMS identity is not established.
`__page_cache_release()` calls it at `0xffffff80083a7280`.

One Ghidra 12.2 read-only/no-analysis export recorded 29 instructions and four
incoming references. JSON SHA-256:
`21b1140a4e6f42c74b9bb0b85399192e6e990293bf32c6a95b87b5086afb3828`.
Adjacent `.s`, `.c`, and `.tsv` sidecars retain raw, pseudocode and direct
xrefs. The incoming-reference set is limited to Ghidra's ReferenceManager.

## Checked branch

Factory wrapper checks the global memcg-disabled state and returns if it is
disabled. It then returns when `page->mem_cgroup` is null. Otherwise it
zero-initializes the stack `uncharge_gather`, calls the per-page gather helper
at `0xffffff80083fa3dc`, then flushes it through the batch helper at
`0xffffff80083fa4f0`. The two callees have separate factory/source reviews;
this report does not re-audit their internals.

## Active-source comparison and limits

Active `mm/memcontrol.c` SHA-256:
`8ee0adc2424901316c7d351559ed5c4504033bab721b89f2405244e889b104e5`.
The checked branches and call order match `mem_cgroup_uncharge()` at
`mm/memcontrol.c:6225–6241`: `mem_cgroup_disabled()` gate, no-memcg early
return, `uncharge_gather_clear()`, `uncharge_page()` and `uncharge_batch()`.
The global's runtime value and selected page's memcg attachment are unknown;
the captured `CONFIG_MEMCG=y` only establishes that this code is compiled in
that config artifact, whose identity with the loaded factory kernel is not
cryptographically established. No source discrepancy or patch was found.
No build, test, config generation, device access, boot or flash was performed.
