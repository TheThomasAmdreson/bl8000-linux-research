# Factory memcg per-page and batch uncharge — Image/source review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory bodies are Ghidra auto-named `FUN_ffffff80083fa3dc`
  (`0xffffff80083fa3dc..0xffffff80083fa4ef`, 69 instructions) and
  `FUN_ffffff80083fa4f0` (`0xffffff80083fa4f0..0xffffff80083fa8ab`, 239
  instructions). Exact local KALLSYMS names are not established by the
  retained exports.
- Both functions were exported together from saved program
  `vendor-4.19.Image` in one Ghidra 12.2 `analyzeHeadless -readOnly
  -noanalysis` pass. The project was not re-imported, analyzed or changed.
- Evidence JSON:
  `uncharge-page-ghidra-evidence-20261213.json`, SHA-256
  `e9553394441b62ff670e46562a676da624379b55e83b5170d0e28ed0b6729901`;
  `uncharge-batch-ghidra-evidence-20261213.json`, SHA-256
  `1f806e64ff6ab869f83b75bb5b0a97b90112f6ef153cdac5414874e1de74fa01`.
- Factory configuration SHA-256:
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`
  (`CONFIG_MEMCG=y`, `CONFIG_MEMCG_SWAP=y`, `CONFIG_MEMCG_KMEM=y`,
  `CONFIG_DEBUG_VM` unset). Active `mm/memcontrol.c` SHA-256:
  `8ee0adc2424901316c7d351559ed5c4504033bab721b89f2405244e889b104e5`.

## `uncharge_page()` comparison

The caller at `0xffffff80083fa900` passes `(page, gather)`. Factory body
returns when `page->mem_cgroup` at page offset `+0x38` is null. When the
gather's memcg pointer differs, it flushes a nonempty prior gather through
`0xffffff80083fa4f0`, clears the eight 64-bit gather slots, and adopts the
page's memcg. This matches `uncharge_page()` at `mm/memcontrol.c:6161–6167`.

The gather slot use matches the source struct order: memcg at `+0x00`,
PGPGOUT at `+0x08`, anon/file/kmem/huge/shmem counts at `+0x10..+0x30`, and
dummy page at `+0x38`.

- Kmem pages add `1 << compound_order(page)` to `nr_kmem`, clear the Kmemcg
  page flag, and skip ordinary RSS/cache and PGPGOUT accounting, matching
  lines 6169–6187.
- Other pages use the compound head for THP/order and anon/swap-backed tests;
  they add the order-sized count to huge and anon or file, add swap-backed
  file pages to shmem, and increment PGPGOUT, matching lines 6170–6183.
- Both successful paths retain the page as `dummy_page` and clear
  `page->mem_cgroup`, matching lines 6189–6190.

The source `VM_BUG_ON_PAGE` checks at lines 6148–6150 do not appear in the
factory body; with `CONFIG_DEBUG_VM` unset, the active `mmdebug.h` macros
reduce these checks to compile-time expression validation. This is consistent
with the captured configuration, not a missing runtime branch.

## `uncharge_batch()` comparison

Factory caller edges include the memcg-change flush at
`0xffffff80083fa40c` and final list flush at `0xffffff80083fa91c`. The body
computes `nr_pages = nr_anon + nr_file + nr_kmem` (excluding huge and shmem
subtotals), then follows the source order at `mm/memcontrol.c:6120–6143`:

1. For a non-root memcg, uncharge memory by `nr_pages`; conditionally uncharge
   memsw when the corresponding runtime gate is enabled; conditionally uncharge
   kmem only when the non-default hierarchy gate is selected and `nr_kmem` is
   nonzero; then run the OOM recovery path.
2. Save local IRQ state; subtract anon, file/cache, huge RSS and shmem state;
   add PGPGOUT and per-CPU page-event totals; call the memcg event check with
   the gather's dummy page; restore the prior IRQ state.
3. For non-root memcg only, release the CSS references by `nr_pages`.

The instruction stream's per-CPU offsets and signs correspond to those source
counters; the call to `0xffffff80083fa01c` occurs before IRQ restore, matching
the event-check position. Inlined per-CPU and CSS reference operations make
the decompiler pseudocode noisy; the raw instruction export is retained as the
primary evidence for their order and branch gates.

After restoring DAIF, the factory body skips CSS release for the root memcg or
when the CSS `CSS_NO_REF` bit is set. Otherwise it enters the `percpu_ref`
release path. The low mode bits select the per-CPU decrement path; atomic mode
uses subtract-and-test and invokes the stored release callback only on the
zero transition. This matches `css_put_many()` and
`percpu_ref_put_many()` in `include/linux/cgroup.h:411–421` and
`include/linux/percpu-refcount.h:275–287`; it also confirms the source's
placement of `css_put_many()` after local IRQ restoration. The callback body
and runtime ref mode/zero transition remain unverified.

## Disposition and limits

No confirmed Image/source discrepancy or required source edit was found for
these two bodies at bounded semantic scope. This closes the two callees of the
previously reviewed list-uncharge wrapper, but not every nested helper body,
all memcg accounting callbacks, reclaim/allocator paths, or runtime memcg state.
Ghidra ReferenceManager records three incoming references for the page helper
and four for the batch helper; computed or unrecorded references are not
excluded. Function names remain behavior mappings, not asserted KALLSYMS
identities. Static audit only; no config generation, build, test, device
operation, boot or flash was performed.
