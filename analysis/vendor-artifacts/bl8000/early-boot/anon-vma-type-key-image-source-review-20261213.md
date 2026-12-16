# Factory anon_vma type-key and layout — Image/source review (2026-12-13)

## Factory identity and retained evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
KALLSYMS maps the exact global `anon_vma_cachep` to
`0xffffff800a172538`. Relevant function identities:

| Factory function | VA | Image offset | Evidence |
|---|---:|---:|---|
| `__anon_vma_prepare` | `0xffffff80083dbd20` | `0x35bd20` | `anon-vma-allocation-free-stock-export-20261213.txt` |
| `anon_vma_clone` | `0xffffff80083dbea0` | `0x35bea0` | `anon-vma-related-stock-export-20261213.txt` |
| `anon_vma_fork` | `0xffffff80083dc1a8` | `0x35c1a8` | same combined export |
| `anon_vma_ctor` | `0xffffff80083dc304` | `0x35c304` | `anon-vma-ctor-stock-export-20261213.txt` |
| `page_get_anon_vma` | `0xffffff80083dc340` | `0x35c340` | `page-get-anon-vma-stock-export-20261213.txt` |
| `page_lock_anon_vma_read` | `0xffffff80083dc414` | `0x35c414` | `anon-vma-related-stock-export-20261213.txt` |
| `__put_anon_vma` | `0xffffff80083dc558` | `0x35c558` | `anon-vma-allocation-free-stock-export-20261213.txt` |

The saved Ghidra 12.2 project was queried read-only with `-noanalysis`. The
`page_get_anon_vma` export SHA-256 is
`615eb45df2980b57cc5fb6e8c3811217c5a7ede62be0e566328c1b3c09bb7729`; its
incoming-xref export is
`e458501a08f616cec86f11e7cef0852e64c3cec0f2e0aa58a2690e7b371bd954`.
The combined `anon_vma_clone` / `anon_vma_fork` / `page_lock_anon_vma_read`
export SHA-256 is
`a5e9fd88d43ac9f481e1a054cbbb2b7afd4423be54f740aad06586da4dab8e43`; the
allocation/free export SHA-256 is
`a9174574c2846d1d8b8d3cf17c3eaa58eb57b2f3780cafc7936d2acc2d28d74c`.
The global cache-key xref listing SHA-256 is
`953d47a6324318d860b5ec970fd748b4feda56e042c6330dc8c1b23dfe56e207`.
Function-specific xrefs for the combined export are separately retained in
the `anon-vma-*-stock-xrefs-20261213.tsv` files and indexed by address.

## Factory behavior and source comparison

The selected factory branches were checked against active
`include/linux/rmap.h` and `mm/rmap.c`:

* `page_get_anon_vma()` validates the anon-mapping tag and mapped state, then
  compares the 64-bit field at `anon_vma + 0x70` with the value loaded from
  `anon_vma_cachep` before incrementing the refcount at `+0x40`. A failed
  comparison returns NULL through the RCU-unlock path. After a successful
  increment, it rechecks `page_mapped()` and drops the reference if needed.
* `page_lock_anon_vma_read()` performs the same cache-key check on the page's
  `anon_vma`, reads its root, checks the root's key too, and only then tries
  the root rwsem. This prevents a reused non-anon allocation from being
  treated as either object.
* Both factory allocation sites initialize the key. `__anon_vma_prepare()`
  initializes refcount, degree, the `+0x50` field, self-root/parent and the
  cache key. `anon_vma_fork()` initializes the same cache key, then writes
  degree `0` and `+0x50 = 1` for the fork-created object before linking it.
  `anon_vma_clone()` tests degree `<= 1` and requires the `+0x50` field to be
  zero before reusing an existing anon_vma.
* `__put_anon_vma()` clears the key at `+0x70` before freeing each anon_vma
  object through `anon_vma_cachep`. The factory constructor initializes the
  rwsem at `+0x08`, refcount at `+0x40`, and cached rb-root words at `+0x60`
  and `+0x68`.

These are direct Image instructions, exact KALLSYMS identities and Ghidra
xrefs. Xiaomi's similar `private` key was used only as a naming/logic
cross-check; it was not the evidence for the BL8000 behavior.

The active source lacked the key, the corresponding validation in both
readers, the fork-specific `+0x50` state, and the factory field offsets. The
source now adds the key and validation, clears it before free, records the
factory offsets, and restores the observed anon_vma-clone reuse gate and
fork-specific state. The field at `+0x50` is named `factory_mode` as a working
label; its original semantic name is unresolved. The 4-byte alignment field
before `degree` likewise records layout only. The KASAN disable/enable wrapper
around the key read is retained as a defensive source-level helper; the
captured stock config has `CONFIG_KASAN=n`, so the wrapper has no Image-level
effect and is not claimed as a recovered factory instruction sequence.

## Disposition and limits

This is a confirmed source discrepancy and the minimal source restoration is
in active `include/linux/rmap.h` and `mm/rmap.c`. The key comparison, init,
clear, fork-mode values and reuse condition match the reviewed factory
branches. Exact semantics of `factory_mode` are not named by KALLSYMS and
remain provisional; other anon_vma lifecycle callers and full RCU/refcount
interleavings are outside this bounded review. No build, test, config
generation, or device operation was run.
