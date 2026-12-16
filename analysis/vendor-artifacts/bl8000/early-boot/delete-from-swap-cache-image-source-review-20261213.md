# Factory `delete_from_swap_cache()` Image/source review — 2026-12-13

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact factory KALLSYMS: `delete_from_swap_cache` at
  `0xffffff80083e5e5c`, called by `try_to_free_swap()` at
  `0xffffff80083e8444` in the checked swap-map reclaim path.
- Read-only Ghidra export:
  `delete-from-swap-cache-ghidra-evidence-20261213.json`; 61 instructions,
  pseudocode and eight incoming references (seven calls and one data ref).
  Only the selected `try_to_free_swap()` caller is checked here. Call target
  identities are in `delete-from-swap-cache-call-target-kallsyms-20261213.txt`.
- Active source: `mm/swap_state.c:177–198,265–280`, SHA-256
  `82d6a89f1888eb4763d16d9c30bc22127df44643f8c3b84297ccd7193a33d1d3`.
  Supporting swap release is delegated to exact factory `put_swap_page()` at
  `0xffffff80083e7878`; its internals are not included here.

## Checked branch

The factory body matches `delete_from_swap_cache()` and its inlined
`__delete_from_swap_cache()` body at bounded scope:

1. Read the swap entry from `page->private`, resolve the corresponding
   `address_space` through the `swapper_spaces` table, and take
   `i_pages`' IRQ-safe lock via exact `_raw_spin_lock_irq()`.
2. Remove the entry from the radix tree with exact
   `radix_tree_delete_item()` at `0xffffff8009230ce4`, clear the page's private
   swap entry, then clear the swap-cache flag with
   `__ll_sc_atomic64_andnot()` at `0xffffff800864e794` on the compound head.
3. Decrement `address_space->nrpages`, call exact `__mod_node_page_state()` at
   `0xffffff80083b81ec` for the file-page counter, and update the delete cache
   event. Release the mapping lock via exact `_raw_spin_unlock_irq()`.
4. Call exact `put_swap_page(page, entry)` and subtract the page reference
   through `__ll_sc_atomic_sub()`. This matches the active wrapper's order:
   `__delete_from_swap_cache()`, unlock, `put_swap_page()`, then
   `page_ref_sub()`.

No radix-tree contents or runtime `swapper_spaces` mapping are inferred; the
factory data reference identifies the table, whose runtime population is
outside this branch comparison.

## Disposition and limits

No confirmed Image/source discrepancy was found; no source patch is justified.
The mapping lock, tree deletion, page flag/counter/event updates, unlock and
delegated swap-slot release/reference drop match. `put_swap_page()` internals,
mapping lookup, radix-tree lower-level effects and other callers remain open.
Static audit only; no config generation, build, test, device operation, boot
or flash.
