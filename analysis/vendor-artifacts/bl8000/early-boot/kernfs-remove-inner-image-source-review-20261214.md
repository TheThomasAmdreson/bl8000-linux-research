# Factory kernfs subtree-removal body — Image/source review

## Binary and evidence

Factory Image `analysis/vendor-artifacts/bl8000/vendor-4.19.Image` SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved Ghidra 12.2 DEV project was queried read-only with analysis disabled.
One address was exported because the call from the reviewed
`sysfs_remove_group()` wrapper was present but its body facets were missing.
Evidence `kernfs-remove-inner-image-evidence-20261214.json`, SHA-256
`2790915d97f44e8aa5575d3aa9d8928afbea9e419da4927e1c82352edbfe4317`, records
the function at `0xffffff80084af70c`: 182 raw instructions, pseudocode, and 11
references to the entry. Ghidra names the body `FUN_ffffff80084af70c`; its
identity as the implementation corresponding to active static
`__kernfs_remove()` is based on the direct call/lock context and full body
comparison, not a separately resolved KALLSYMS name.

Active files compared:

- `fs/kernfs/dir.c`, SHA-256
  `eb3ae871f12d548528ce735d9a16a24c553f9f928bf281a198aa5f51e12b7549`;
- `fs/kernfs/kernfs-internal.h`, SHA-256
  `e16bc8dd54e0d884daeb30a745ae94229f1939a85609762e3227be2b432e63e6`.

## Factory control flow compared with source

The Image's entry gate returns for a NULL node or a non-root node already
removed from its sibling RB tree. The optional debug gate follows. This matches
`__kernfs_remove()`'s `!kn || (kn->parent && RB_EMPTY_NODE(&kn->rb))` early
return and debug message (`dir.c:1275–1291`).

The first tree walk is post-order. Image calls the RB-tree first/next helpers,
walks from the leftmost descendant toward parents/siblings, and adds
`KN_DEACTIVATED_BIAS` to active nodes. The constants and flag checks match
`kernfs_next_descendant_post()` and the deactivation pass
(`dir.c:1210–1270,1292–1297`; `KN_DEACTIVATED_BIAS` is `INT_MIN + 1` in
`kernfs-internal.h:30`).

The removal loop then reacquires the leftmost descendant, takes a temporary
reference, and branches on the root's activated flag. In the activated branch,
the Image releases `kernfs_mutex`, waits until the active count reaches the
deactivated bias, drains open files, and reacquires the mutex. In the inactive
branch, it checks the expected inactive count and reaches the warning/trap path
if the invariant is violated. This matches `kernfs_get()`, `kernfs_drain()`'s
unlock/wait/drain/relock order, and the inactive `WARN_ON_ONCE`
(`dir.c:457–488,1300–1321`).

After the drain, Image unlinks the sibling, updates the parent ctime/mtime when
parent iattrs exist, drops the base reference only when this walk wins the
unlink, then drops the temporary reference. It repeats until the removed node
itself is processed. This matches `kernfs_unlink_sibling()`, timestamp update,
conditional base `kernfs_put()`, unconditional traversal-reference put, and
post-order loop in `dir.c:1323–1341`. The caller-side lock/unlock around this
body is present in `sysfs_remove_group()` at `0xffffff80084b38a4` and matches
the active `kernfs_remove()` wrapper at `dir.c:1348–1353`.

No source discrepancy was found in the compared control flow, so no patch was
made. Together with `sysfs-remove-group-image-source-review-20261214.md`, this
closes the named-group removal/drain branch down to the kernfs subtree-removal
body at bounded static scope.

## Limits

The 11 Ghidra references are static reference-manager edges, not runtime
reachability. This review does not prove which callers execute, the runtime
tree/refcount/active state, all internals of each RB-tree, locking, waitqueue,
or reference helper, or compiled-object parity. It does not close other
registration unwind edges or the broader row 65 device-add/source closure.
No build, test, config generation, device action, boot, or flash was performed.
