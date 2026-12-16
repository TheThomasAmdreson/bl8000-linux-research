# Factory `__radix_tree_insert()` / GIC reverse-map insertion review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Image symbol: `__radix_tree_insert`, VA `0xffffff800922fa50`, Image offset
`0x11afa50` (load base `0xffffff8008080000`). Ghidra's database name remains
`FUN_ffffff800922fa50`.  
The caller is the fresh GIC root-domain path in `__irq_domain_alloc_irqs()`:
VA `0xffffff80082b7314` (from retained export). It calls while holding
`domain->revmap_tree_mutex` and passes root `domain+0x80`, hwirq, order 0,
and the current `irq_data` pointer.  
Active source: `lib/radix-tree.c:961–1013`, plus inline
`include/linux/radix-tree.h:297–300`; source SHA-256
`59ff26dd544b3f59574178be724ee3ca8f92fe52e1d48bf0394765e181a9a30d`.

## Evidence gathered

The address index had no raw instructions, pseudocode, or entry xrefs for this
callee. Reused the retained Ghidra 12.2 project in read-only/no-analysis mode;
no Image re-import or full analysis was run. One-function export: 74
instructions in one range and 25 direct incoming references (24 calls, one
data reference). JSON SHA-256:
`af550487314869f16ee30f8ef331ff64f5dcac15adac4ee545098cc8be609700`.
JSON, listing, pseudocode and xrefs TSV are saved beside this report.

## Checked body

1. The caller's inlined `radix_tree_insert(root, hwirq, irq_data)` wrapper
   supplies `order=0`; this matches the inline wrapper's call to
   `__radix_tree_insert(root, index, 0, entry)`.
2. The Image checks the radix-tree entry encoding invariant before creation,
   then calls a separate helper at `0xffffff800922f640`. On its success path,
   it tests the returned slot. An occupied slot returns `-EEXIST`; an empty
   slot receives the item. These branches correspond to the
   `BUG_ON(radix_tree_is_internal_node(item))`, `__radix_tree_create()` error
   return and `insert_entries()` empty/occupied handling in active source.
3. If a node exists, Image increments its count and conditionally its
   exceptional-entry count. It then verifies the relevant tag bits are clear.
   With a direct root slot (no node), it verifies root tags are clear. These
   match `insert_entries()` and the post-insertion `BUG_ON(tag_get(...))` /
   `BUG_ON(root_tags_get(root))` checks.
4. The Image returns zero on successful insertion and the insertion error
   otherwise, matching `__radix_tree_insert()`.

For the selected MTU3 mapping, the caller's root-domain state has
`revmap_size == 0`, so hwirq 160 enters the radix-tree case. The surrounding
caller locks and unlocks `revmap_tree_mutex` around the call, matching
`irq_domain_set_mapping()` in `kernel/irq/irqdomain.c`.

## Limits

This closes `__radix_tree_insert()`'s bounded insertion/error/tag-check flow
against active source. The call at `0xffffff800922f640` is the separately
unreviewed `__radix_tree_create()` operation; node growth, allocation, and
ENOMEM behavior remain open. The static path does not prove that the
allocation/insertion succeeded at runtime or establish a Linux virq. No
source discrepancy or patch was found. No build, test, config generation,
device action, boot, or flash was performed.
