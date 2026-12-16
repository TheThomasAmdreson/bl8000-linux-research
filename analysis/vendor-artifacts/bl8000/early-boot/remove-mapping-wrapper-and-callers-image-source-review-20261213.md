# Factory `remove_mapping()` wrapper and caller branches — Image/source review

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Evidence and identities

The saved Ghidra 12.2 project was queried read-only with
`-readOnly -noanalysis`; no Image import/reanalysis or project write occurred.

| Factory function | Exact KALLSYMS identity and VA | Saved evidence |
|---|---|---|
| Wrapper | `remove_mapping`, `0xffffff80083aa970` (Image offset `0x32a970`) | `remove-mapping-wrapper-ghidra-export-20261213.txt` (raw/pseudocode, SHA-256 `a8838e682e0217b002b69f112847deb7de25332f66631fa963a8d4c8085a5147`); `remove-mapping-wrapper-ghidra-xrefs-20261213.tsv` (3 refs, SHA-256 `74153266c6ca36d94f960805fd52afb33e09f8bd2822965a031958c583f8c9c0`) |
| `invalidate_inode_page` caller | `invalidate_inode_page`, `0xffffff80083a76d8` | Included in batched `remove-mapping-wrapper-callers-ghidra-export-20261213.txt` |
| Pipe-buffer caller | `page_cache_pipe_buf_steal$02587435cc0f857b0aa4bbedb0f311ae`, `0xffffff800844a754` | Included in the same batched caller export |
| Callee | `__remove_mapping`, `0xffffff80083aa9a4` | `remove-mapping-ghidra-export-20261213.txt` and `remove-mapping-ghidra-xrefs-20261213.tsv` |

The caller export SHA-256 is
`d2cb08c8be0dafa13ec68d4af4829aa594809e89bf98db37a784b3a1bda043ed`.
Exact caller/callee addresses and the two caller callsites are in
`remove-mapping-secondary-caller-kallsyms-lookup-20261213.txt`, SHA-256
`fdaa964d226b833f5a0e28fa8791c462251d30c9b69d3cd334690d8a02ad5015`.

The factory wrapper body is `0xffffff80083aa970..0xffffff80083aa9a3`.
At `0xffffff80083aa97c` it sets `w2=0`, then calls `__remove_mapping()` at
`0xffffff80083aa984`, so `reclaimed=false`. A zero result returns unchanged.
On nonzero result the wrapper performs `stlr w0,[page+0x34]` with value 1,
then returns the nonzero result. KALLSYMS ReferenceManager entries show caller
sites at `0xffffff80083a7770` and `0xffffff800844a818`, plus one data reference
without a containing function. That data reference at
`0xffffff8009294e80` is the KALLSYMS address-table slot for `remove_mapping`
(entry 9552); the adjacent slot at `0xffffff8009294e88` is entry 9553 for
`__remove_mapping`. The table begins at Image offset `0x1202400`; the exact
decoded names/addresses and marker validation are recorded in
`remove-mapping-kallsyms-address-table-check-20261213.txt`. Thus the wrapper's
three recorded incoming refs are two direct calls and its KALLSYMS slot.
These are Ghidra entry-reference results, not proof that computed or
unrecorded references do not exist.

## Caller branches compared

* `invalidate_inode_page()` checks for a mapping, clean state, no writeback,
  no page-table mappings, and releasable private data before the wrapper call.
  The factory has these checks in its selected body and reaches the wrapper at
  `0xffffff80083a7770`. Active `mm/truncate.c:207–226,257–270` expresses the
  same sequence through `invalidate_inode_page()` and its inlined/outlined
  `invalidate_complete_page()` helper. Factory bit tests correspond to the
  reconstructed `PG_dirty`, `PG_writeback` and private-page state positions;
  it also calls a page-mapped check before reaching `remove_mapping()`.
* `page_cache_pipe_buf_steal()` locks the page, resolves its mapping, waits for
  writeback, attempts private-buffer release, then calls the wrapper at
  `0xffffff800844a818`. Success sets `PIPE_BUF_FLAG_LRU` and returns success;
  failure unlocks and returns failure. Active `fs/splice.c:46–85` matches
  this order and result handling. The factory supplies the expected page and
  mapping in `x0/x1` at the wrapper call.

The wrapper's successful tail corresponds to active
`mm/vmscan.c:975–985`: `remove_mapping()` calls
`__remove_mapping(mapping, page, false)`, then `page_ref_unfreeze(page, 1)` and
returns 1; failure returns 0. Active `include/linux/page_ref.h:173–181`
implements the refcount update with `atomic_set_release()`, which corresponds
to the Image release store. The captured config has `CONFIG_DEBUG_PAGE_REF`
and `CONFIG_DEBUG_VM` unset, consistent with compiled-out tracing/assertion
branches, but the config is not cryptographically bound to the Image.

Current active-source SHA-256 values:

| File | SHA-256 |
|---|---|
| `mm/vmscan.c` | `00f1dbde5a98fbcb40c567f611ce40b28e678306af8872f9d892a06a20d4bb13` |
| `mm/truncate.c` | `1e7c89069ae5d8a9e1baaa445d13fab920a307591be3b12e381020b15d2676e3` |
| `fs/splice.c` | `0d3431484ab111b25f049529483a02af30b357e64ab7f2fb89acb7115d0e3011` |
| `include/linux/page_ref.h` | `e5b6adb6149635b5767e7cd32154595a8a9a32fe0558295c3bf0e339aa1b53e1` |

## Disposition and limits

The previously noted second `__remove_mapping()` reference is now identified
as the `remove_mapping()` wrapper and compared with both factory callers and
active source at bounded scope. The recorded data reference is confirmed to
be the KALLSYMS address-table entry, not another callsite. No source
discrepancy or patch was indicated. Lower atomic/refcount implementation
internals, runtime page/refcount/private-buffer states, indirect callbacks,
compiled layout/object parity, and broader reclaim paths remain outside this
check.
Allocator/IRQ row 845 remains Partial. Static only; no build, test, generated
config, device action, boot, or flash was performed.
