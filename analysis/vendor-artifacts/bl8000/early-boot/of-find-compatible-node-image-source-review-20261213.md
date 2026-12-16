# Factory `of_find_compatible_node()` — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Exact factory KALLSYMS symbol: `of_find_compatible_node`, VA
`0xffffff8008e70524`, Image offset `0xdf0524`.  
Active source: `drivers/of/base.c:1010–1025`, SHA-256
`714fcb01b76383c5a157f7973372367abbd28f0cee06fc34cec3c80a5ec50440`.

## Evidence

Reused the retained raw MTU3 callsites and Ghidra 12.2 project. The saved
read-only/no-analysis export
`of-find-compatible-node-ghidra-readonly-export-20261213.txt` has SHA-256
`01a0ffdaf3e95bbc4831892cc91aedef9005a2a5a0b3959d8f11e3dcf5bacc06` and
contains raw instructions, decompiler output, and 169 recorded incoming
references. These are database references; computed/unrecorded references are
not excluded. The callsite report
`mtu3-of-compatible-lookup-symbol-image-source-review-20261213.md` records
the two MTU3 calls and exact arguments. No new caller or matcher export was
needed.

## Checked function and source correspondence

The function enters with `(from, type, compatible)`. It acquires
`devtree_lock` through `_raw_spin_lock_irqsave` at
`0xffffff8009242ba8`, passing the global at `0xffffff800a864340`, then releases
it through `_raw_spin_unlock_irqrestore` at `0xffffff8009242cec` on its common
return path.

For `from == NULL`, the Image loads the root pointer from
`0xffffff800a864338`, matching `__of_find_all_nodes(NULL) -> of_root`. For a
non-null cursor it skips that cursor: first choose its child; otherwise walk
parents while no sibling exists, then continue at the sibling. The in-function
child/parent/sibling accesses are respectively `+0x70/+0x68/+0x78`, matching
active `__of_find_all_nodes()` at `drivers/of/base.c:285–300` and the corrected
factory-backed `device_node` layout.

Each node is passed to the Image helper at `0xffffff8008e6fae4` with arguments
`(node, compatible, type, NULL)`, matching
`__of_device_is_compatible(np, compatible, type, NULL)`. A zero result advances
to the next node; a nonzero result stops and returns that node. Active source
defines zero as no match and a positive score as match (`base.c:500–535`), so
the branch polarity agrees with `base.c:1016–1023`. The retained caller passes
`from=NULL`, `type=NULL`, and first `"mediatek,MT6893"`; it tries
`"mediatek,MT6853"` only if the first lookup returns NULL.

The saved factory configuration has `CONFIG_OF_DYNAMIC` unset. Under that
configuration, active `of_node_get/put` are inline pointer/no-op helpers; the
Image body has no separate node-reference calls. The config provenance limit
still applies: it is not cryptographically bound to this Image. No runtime
claim depends on node-refcount state in this report.

This function and report are recorded in `image-export-index.json` under key
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35:0xffffff8008e70524`.
The index's factory Image hash matches the binary above. Raw instructions,
pseudocode, and the 169 database references are present in the single retained
export; the index labels the reference facet partial because computed/
unrecorded refs are outside its coverage claim.

## Result and limits

The checked traversal, lock scope, compatible-match polarity, and return path
match active source at this function scope. No additional source edit was
indicated. This closes the callee-body comparison left open by the earlier
symbol-resolution report, not the broader MTU3 register setup or device-tree
population path. The identity and meaning of the three custom MTU3 MAC
registers and actual provider/probe outcomes remain open. No build, test,
configuration generation, device action, boot, or flash was performed.
