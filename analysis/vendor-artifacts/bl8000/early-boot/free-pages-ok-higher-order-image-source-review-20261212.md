# Factory higher-order page-free path — `__free_pages_ok()` review — 2026-12-12

## Binary and retained evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `__free_pages_ok()` to
`0xffffff80083966a0` (Image-relative `0x003166a0`); the saved function body
is `0xffffff80083966a0..0xffffff8008396b6b` inclusive (307 instructions).
The saved Ghidra export in `init-on-free-page-path-stock-export-20261212.txt`
already contains raw instructions and pseudocode for this function. Its nine
incoming references are retained in `free-pages-ok-stock-xrefs-20261212.tsv`.
No additional Ghidra export was needed. No function-specific data table is
referenced by this body. Exact helper names and addresses are recorded in
`free-pages-ok-kallsyms-lookup-20261212.txt`.

Factory config capture:
`diagnostics/android-stock-boot-20261130/kernel-config.txt`, SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
Relevant captured options include `MEMCG=y`, `MEMCG_KMEM=y`,
`TRACEPOINTS=y`, `DEBUG_VM=n`, `PAGE_OWNER=n`, `PAGE_POISONING=n`,
`DEBUG_PAGEALLOC=n`, `KASAN=n`, `INIT_ON_FREE_DEFAULT_ON=n`, and
`INIT_ON_ALLOC_DEFAULT_ON=n`. The runtime init-on-free key can still select
the compiled clearing path; the config alone does not establish its runtime
value.

Active source hashes at review:

- `mm/page_alloc.c`: `e3a3ded1194df628380408709771276855b15f1937ef8ae05b402dc373a5d0e3`
- `include/trace/events/kmem.h`: `13829b0d4fb7d39c40052cd9dec889ea76a3aea1e970cda126266f30c9e64001`
- `include/linux/memcontrol.h`: `2a484e53b97b15819d0b2db74ed0dbf9b838e6311017225b1880a8f60577e8ad`

## Checked order-sensitive path

The allocator charge-failure edge in factory `__alloc_pages_nodemask()`
(`0xffffff80083990a8`, xref into the helper) reaches the order-sensitive page
release path. For nonzero order, active `__free_pages()` dispatches to
`__free_pages_ok(page, order)` at `mm/page_alloc.c:4530–4538`; this review
checks the callee body at `mm/page_alloc.c:1332–1344` and its preparation
helper at `:1054–1119`.

| Factory Image behavior | Active source correspondence | Finding |
|---|---|---|
| The body dispatches the `mm_page_free(page, order)` tracepoint when its trace state is enabled. | `trace_mm_page_free(page, order)` in `free_pages_prepare()`; event arguments at `include/trace/events/kmem.h:151–171`. | Argument order and trace-state gate correspond. Registered callback execution is runtime-dependent. |
| For nonzero order, iterates constituent tail pages, checks compound/tail metadata as selected, and validates each page. The head page is also validated. A failed validation exits without returning the block to the allocator. | `free_pages_prepare()` order loop, `free_tail_pages_check()`, `free_pages_check()`, and `bad_page()` at `mm/page_alloc.c:1008–1052,1070–1101`; `__free_pages_ok()` returns when preparation fails. | Loop extent, validation-failure exit and success/failure separation match at bounded control-flow scope for the captured `DEBUG_VM=n` branch. |
| Clears page mapping/preparation state, conditionally uncharges a memcg-kmem page, resets the cpupid/page-owner preparation state, and follows the selected initialization/debug hooks. | `free_pages_prepare()` at `mm/page_alloc.c:1085–1119`; memcg gate/API in `include/linux/memcontrol.h` and `mm/memcontrol.c`. | Compiled branch structure matches. Debug/poison/KASAN features disabled by captured config do not justify importing their runtime effects. `init_on_free` remains a runtime-key-dependent branch. |
| On successful preparation, reads pageblock migratetype, saves local IRQ state, accounts `1 << order` pages to `PGFREE`, calls `free_one_page(zone, page, pfn, order, migratetype)`, then restores IRQ state. | `__free_pages_ok()` at `mm/page_alloc.c:1332–1344`; `free_one_page()` at `:1250–1263`; `__count_vm_events()` and `PGFREE` definitions in the allocator/vmstat headers. | Order, PFN/page arguments, migratetype and IRQ-bracketed accounting/free call match. Factory call target `0xffffff800839c3d4` is KALLSYMS-confirmed as `free_one_page()`. |

The order-zero route remains `free_unref_page_prepare()` →
`free_unref_page_commit()` → PCP handling; its bounded review is in
`free-unref-page-order0-image-source-review-20261212.md`. This report closes
the corresponding higher-order helper choice and body for the allocator's
failed-memcg-charge cleanup, not all allocator allocation/free behavior.

## Result and limits

No confirmed Image/source discrepancy was found; no source patch was made.
This is static comparison of the saved factory Image body against the active
4.19.191 reconstruction sources under the captured config branches. It does
not establish compiled-object parity, runtime tracepoint registration, the
runtime init-on-free key, runtime page/cgroup state, or every caller's runtime
inputs. `free_one_page()`'s higher-order buddy/coalescing behavior is reviewed
separately in `free-one-page-image-source-review-20261212.md`; its accounting
helper is reviewed in `mod-zone-page-state-image-source-review-20261212.md`.
The allocator and boot-critical source audit remain open. No build, test,
generated config, device operation, boot or flash was performed; attempt #103
runtime details are not a closure criterion.
