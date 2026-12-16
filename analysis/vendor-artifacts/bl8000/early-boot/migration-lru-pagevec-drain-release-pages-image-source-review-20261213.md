# Factory migration LRU pagevec drain and release path — Image/source review

## Binary and saved evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Inlined caller/helper: Ghidra auto-named `FUN_ffffff80083a4fac`, body
  `0xffffff80083a4fac..0xffffff80083a5197`, already indexed. Its pagevec-full
  or compound-page branch invokes `_raw_spin_lock_irqsave` at
  `0xffffff8009242ba8`, `mem_cgroup_page_lruvec()` at
  `0xffffff80083f5cb0`, and CFI callback `__pagevec_lru_add_fn` at
  `0xffffff80083a6ae8`; then it unlocks with
  `_raw_spin_unlock_irqrestore` at `0xffffff8009242cec`.
- The following two-argument body at `0xffffff80083a66f0` is exported in
  `release-pages-ghidra-evidence-20261213.json`, SHA-256
  `a7d9134539d6d67e3c845e43324063eddbfb0daa8bef3eefe8acc58142e9132d`.
  Its body range is `0xffffff80083a66f0..0xffffff80083a6a67` (222
  instructions, pseudocode, 18 incoming references). Ghidra labels it
  `FUN_ffffff80083a66f0`; the retained factory KALLSYMS listings do not
  establish an exact name at this address. It is mapped to active
  `release_pages()` by its `(page array, count)` arguments and body operations,
  not by candidate `System.map`.
- Active `mm/swap.c` SHA-256:
  `b6e7ff46e91d8fcd553f22ad4ff95a5da0ab8d7ce8bac215993045312e5e2f85`.
  Active `include/linux/pagevec.h` SHA-256:
  `9962d9df5110e3c35ddd33a553a591c3122e16c7edd6c5ddd7d28906c71a3675`.
  Captured config SHA-256:
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`;
  `CONFIG_NUMA` and `CONFIG_DEBUG_VM` are unset.

## Checked caller drain branch

For the captured non-NUMA configuration, the pagevec's pages use the single
`pgdat`. The Image's inlined drain holds that node's IRQ-safe LRU lock while it
walks the queued pages, selects each page's lruvec, and calls the reviewed
`__pagevec_lru_add_fn` callback. It releases the lock before passing the
pagevec array and count to `FUN_ffffff80083a66f0`, then clears the pagevec
count and executes the per-CPU/preemption release tail. This matches the
active `pagevec_lru_move_fn()` / `__pagevec_lru_add()` composition in
`mm/swap.c:189–225,925–928` and `pagevec_reinit()` in
`include/linux/pagevec.h:59–61`. The lock/unlock targets are exact factory
KALLSYMS identities `_raw_spin_lock_irqsave` and
`_raw_spin_unlock_irqrestore`.

## Checked ordinary-page release behavior

The body at `0xffffff80083a66f0` iterates the supplied page pointers, drops
each reference atomically, and continues when a reference remains. For a
zero-ref ordinary page on LRU, it selects the owning lruvec under the node
lock, clears the LRU state, removes the page from the selected list, clears
active/waiter state, and stages the page on a local free list. It bounds
continuous lock holding with a 32-page batch, then unlocks, uncharges the
staged list and frees it through the page allocator. These operations match
active `release_pages()` at `mm/swap.c:718–791`; the captured
`CONFIG_NUMA=n` resolves all nodes to the single-node path. The source's
`CONFIG_DEBUG_VM` assertion is absent in the factory path. No discrepancy or
source patch was found.

## Limits

This closes the captured migration pagevec drain, its single-node lock scope,
pagevec reset, and the ordinary non-device page release/list-removal path at
bounded scope. It does not claim all `release_pages()` variants, device-page
handling, full compound-page destruction, lower memcg/list/free-page helper
bodies, tracepoint runtime, or complete allocator/reclaim closure. The
auto-named release body is behavior-mapped; exact factory KALLSYMS identity
remains unestablished. No runtime page/refcount or migration outcome is
inferred. No build, test, config generation, device action, boot, or flash was
performed.
