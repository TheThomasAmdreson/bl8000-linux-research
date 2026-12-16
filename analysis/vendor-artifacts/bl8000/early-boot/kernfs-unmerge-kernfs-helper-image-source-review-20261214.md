# Factory kernfs helpers called by `sysfs_unmerge_group()` — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
The three exact KALLSYMS targets are exported together from the saved
`vendor-4.19.Image` project in
`kernfs-unmerge-kernfs-helper-image-evidence-20261214.json`:

| Factory symbol | VA | Ghidra body end | Instructions | Incoming refs |
| --- | --- | --- | ---: | ---: |
| `kernfs_find_ns` | `0xffffff80084aec60` | `0xffffff80084aeda3` | 80 | 6 |
| `kernfs_remove_by_name_ns` | `0xffffff80084afc08` | `0xffffff80084afc97` | 35 | 29 |
| `kernfs_put` | `0xffffff80084ae2ac` | `0xffffff80084ae46b` | 111 | 47 |

The exact identities are from the same-build Image KALLSYMS lookup in
`kernfs-unmerge-call-targets-kallsyms-lookup-20261214.txt`. The Ghidra export is
read-only/no-analysis; incoming references are static xrefs, not runtime proof.
Active source `fs/kernfs/dir.c` SHA-256:
`eb3ae871f12d548528ce735d9a16a24c553f9f928bf281a198aa5f51e12b7549`.

## Checked branches

- `kernfs_find_ns()` (`dir.c:828–859`) compares namespace-enabled state with
  whether `ns` is non-NULL, warns and returns NULL on mismatch, computes the
  name hash, searches the parent red-black child tree by hash/namespace/name,
  and returns the matching node or NULL. The factory body has the same guard,
  tree traversal and outcomes. The deeper `kernfs_name_hash()` and
  `kernfs_name_compare()` implementations are not part of this comparison.
- `kernfs_remove_by_name_ns()` (`dir.c:1495–1518`) warns/returns `-ENOENT` for
  a NULL parent; otherwise it locks `kernfs_mutex`, performs `kernfs_find_ns`,
  conditionally calls `__kernfs_remove`, unlocks, then returns zero or
  `-ENOENT`. The Image has matching branches and errno (`-2` for not found).
  `__kernfs_remove()` has its own existing body/source report at
  `kernfs-remove-inner-image-source-review-20261214.md`.
- `kernfs_put()` (`dir.c:506–556`) matches the Image's NULL/refcount exit,
  root selection, active-reference warning, recursive link-target put,
  name/iattr/security/xattrs release, IDR removal under its spinlock, node-cache
  free, parent-count recursive loop, and root IDR/root free path.

These bodies complete the immediate call chain reached when
`sysfs_unmerge_group()` removes each ordinary group attribute and releases its
parent-node reference. The active source and factory branches align; no
source correction is supported. This does not claim that a particular
attribute existed or was removed at runtime, nor does it fully re-audit the
internal allocators, refcount/atomic primitives, security/xattr helpers,
`kernfs_name_hash/compare`, or warning handlers. It does not change the overall
status of checklist row 65, which remains Partial for broader device/PM sysfs
registration and rollback coverage. No #103 runtime evidence was used. No
build, test, config generation, device access, boot, or flash was performed.
