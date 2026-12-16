# Factory `free_buffer_head()` — Image/source review (2026-12-13)

## Identity and evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Exact factory KALLSYMS identity: `free_buffer_head` at
`0xffffff8008453440`. The selected caller is the detached-buffer loop in the
factory `drop_buffers` behavior-mapped helper at `0xffffff80084575b4`.
`kmem_cache_free` is identified at `0xffffff80083ed114` by retained KALLSYMS
target lookups.

One Ghidra 12.2 read-only/no-analysis address export is retained:

* `free-buffer-head-ghidra-evidence-20261213.json`, SHA-256
  `4dd066f8cbca2bcea80a0be5b0800feaae9a1efa9a59a7502a261a92d9d19afd`.
* `free-buffer-head-ghidra-disassembly-20261213.s` — 77 instructions.
* `free-buffer-head-ghidra-pseudocode-20261213.c`.
* `free-buffer-head-ghidra-xrefs-20261213.tsv` — six incoming references
  recorded by the Ghidra ReferenceManager.

All three sidecars and this report are address-indexed. The xref count is the
project's recorded reference set, not a proof against computed/unrecorded
references.

## Checked factory behavior

The function checks that `bh->b_assoc_buffers` is empty. A nonempty node takes
the breakpoint path at `0xffffff8008453574`, matching `BUG_ON(!list_empty(...))`.
It then calls `kmem_cache_free(bh_cachep, bh)`, disables preemption, decrements
the current CPU's buffer-head live count, and increments that CPU's rate-limit
counter. When the prior rate-limit value exceeds `0xfff`, the function resets
it, sums live counts over the online CPU mask, and stores whether the total is
greater than `max_buffer_heads` in `buffer_heads_over_limit`. It restores the
preemption state before returning.

## Active-source comparison and limits

Active `fs/buffer.c` SHA-256:
`54dac9e182b3ecf87941b1bb4d81750a8ef8bbf8797202ecb401b4a22d6773fd`.
The checked sequence matches `free_buffer_head()` and `recalc_bh_state()` at
`fs/buffer.c:3351–3397`: association-list assertion, cache free, preemption
guard around per-CPU decrement, per-CPU rate limiting, online-CPU sum and
threshold flag update. No source discrepancy or patch was found.

This verifies the static helper body and the selected detached-buffer caller
edge only. It does not establish runtime CPU counts, threshold crossings,
online-CPU mask contents, or the final global flag value. No build, test,
config generation, device access, boot or flash was performed.
