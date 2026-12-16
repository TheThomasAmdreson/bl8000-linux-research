# Factory `__alloc_pages_nodemask()` successful-return tail

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory config capture SHA-256: `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
Derived exact `autoconf.h` SHA-256: `905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb`.
Factory function: `__alloc_pages_nodemask`, VA `0xffffff800839815c`, Image
offset `0x31715c`; retained full export has 1,021 instructions and 99 entry
references. No new Ghidra export was needed: the existing raw listing and
pseudocode contain this tail. Factory target `memcg_kmem_charge` at
`0xffffff80083f7edc` was resolved directly from Image KALLSYMS; lookup is in
`page-alloc-final-memcg-charge-kallsyms-lookup-20261212.txt`.

## Factory tail observed

At the shared return path (`0xffffff8008398274`), Image checks the
`memcg_kmem_enabled` static key, original GFP `__GFP_ACCOUNT` bit (`0x100000`),
and non-NULL page before calling `memcg_kmem_charge(page, gfp_mask, order)` at
`0xffffff8008398298`.
If charging fails, it releases the page and sets the return pointer to NULL.
The order-zero release resolves through `free_unref_page_prepare()` and
`free_unref_page_commit()` (`0xffffff800839753c` / `0xffffff800839775c`);
higher orders use `__free_pages_ok()` (`0xffffff80083966a0`). The cleanup
then joins the common return tail.

After cleanup, Image checks the `mm_page_alloc` tracepoint state and, when
enabled, walks its registered callback list. The callback receives the page
(possibly NULL after failed memcg charge), requested order, the current
allocation GFP mask and migratetype. The outer tracepoint recursion guard is
incremented/decremented around callback dispatch; the final callback may call
`preempt_schedule_notrace()` when the pending reschedule condition is met.
The error path invokes `warn_alloc()` and also rejoins the trace/return tail.

The instruction and pseudocode data is retained in
`page-alloc-nodemask-stock-disassembly-20261212.s` and
`page-alloc-nodemask-stock-pseudocode-20261212.c`; exact function xrefs are in
`page-alloc-nodemask-stock-xrefs-20261212.tsv`. Target names used above come
from the factory KALLSYMS decoding of the same hashed Image.

## Active-source comparison

| Factory Image branch | Active source | Result |
|---|---|---|
| On a successful page, conditionally invoke `memcg_kmem_charge()` only when the static key and `__GFP_ACCOUNT` are set; on nonzero return call `__free_pages()` and clear the page result. | `mm/page_alloc.c:4492–4497`; charge implementation `mm/memcontrol.c:2678–2693`; `memcg_kmem_enabled()` in `include/linux/memcontrol.h:1293–1296`. | Condition, argument order, error interpretation and failed-charge cleanup match at bounded control/data-flow scope. Factory `CONFIG_MEMCG`, `CONFIG_MEMCG_KMEM`, and `CONFIG_TRACEPOINTS` are enabled. |
| Free a failed-charge page through the order-sensitive page-release API. | `mm/page_alloc.c:4530–4538`, with order-zero PCP and higher-order free handling. | Factory helper targets and order split correspond to the source API. No allocator free internals are newly claimed here. |
| Dispatch `mm_page_alloc(page, order, gfp_flags, migratetype)` after charge cleanup. | `mm/page_alloc.c:4499`; event prototype/arguments/record fields in `include/trace/events/kmem.h:192–220`. | Image argument roles and callback-gated tracepoint dispatch correspond to the active event call and definition. Callback registration/runtime enable state is not inferred. |

## Conclusion and limits

The successful-return tail's memcg charge, release-on-charge-failure, trace
event arguments and return value match the active source at bounded scope. No
source change is indicated. This does not close the 1,021-instruction
allocator function, all `get_page_from_freelist()`/reclaim alternatives, trace
callback internals, runtime page/cgroup state, or compiled-object parity.
The order-zero charge-failure cleanup's PCP prepare/enqueue path is
subsequently checked in `free-unref-page-order0-image-source-review-20261212.md`;
its bulk PCP drain is checked in
`free-pcppages-bulk-image-source-review-20261212.md`. The higher-order release
helper is checked in
`free-pages-ok-higher-order-image-source-review-20261212.md`. These checks do
not close other allocator slowpath branches or the buddy/coalescing helper's
complete behavior. The free-page counter branch and its ZSMALLOC/ZRAM
defconfig correction are documented in
`mod-zone-page-state-image-source-review-20261212.md`. Static only; no build,
test, config generation, device operation, boot or flash. Attempt #103 runtime
details are not used as an audit criterion.
