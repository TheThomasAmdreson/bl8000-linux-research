# Factory migration anon_vma acquisition call edge — 2026-12-13

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Captured config SHA-256:
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`;
  it explicitly has `# CONFIG_KSM is not set`.
- Caller: `migrate_pages()` VA `0xffffff80083f3a68`; call to
  `page_get_anon_vma` at `0xffffff80083f3d00`.
- Callee: `page_get_anon_vma` VA `0xffffff80083dc340`, Image offset
  `0x35c340`; factory KALLSYMS identity and direct xref are retained in the
  existing anon-vma evidence.
- Caller export SHA-256:
  `88ce27cf44dbb5f5c5bc00665e8314a838c09ae7896c1129dfa716b01b4552a8`.
- Callee export SHA-256:
  `615eb45df2980b57cc5fb6e8c3811217c5a7ede62be0e566328c1b3c09bb7729`;
  callee xrefs SHA-256:
  `e458501a08f616cec86f11e7cef0852e64c3cec0f2e0aa58a2690e7b371bd954`.

## Branch comparison

After the preceding lock/writeback gates, factory `migrate_pages()` tests the
page mapping's anonymous tag and reaches `page_get_anon_vma()` at
`0xffffff80083f3d00` on the anonymous-page path. The callee itself validates
the exact anon mapping tag (`mapping & 3 == 1`), verifies the page remains
mapped, checks the cache key, acquires the anon_vma reference, then rechecks
mapped state and drops the reference on the failure path. Its behavior matches
active `mm/rmap.c::page_get_anon_vma()` and the Image-checked anon_vma key/layout
restoration recorded in `anon-vma-type-key-image-source-review-20261213.md`.

The caller's active source condition is `PageAnon(page) && !PageKsm(page)` at
`mm/migrate.c:1066–1067`. Because the provenance-backed captured config has
`CONFIG_KSM=n`, the active `PageKsm()` macro is `TESTPAGEFLAG_FALSE(Ksm)` and
the condition compiles to the anonymous-tag test observed at the factory call
site. This closes the config-selected caller edge and the previously checked
callee at bounded static scope. No source patch.

## Limits

No runtime page state, anon_vma success, reference-count interleaving, or
particular migration execution is claimed. This does not close the subsequent
new-page trylock, movable-page path, try_to_unmap, migration PTE restoration,
or the overall allocator/GIC row. Factory Image behavior is the authority;
the captured config's provenance/hash is recorded above.
