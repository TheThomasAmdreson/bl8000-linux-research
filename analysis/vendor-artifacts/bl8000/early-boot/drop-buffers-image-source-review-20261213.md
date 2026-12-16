# Factory `drop_buffers()` reclaim helper — Image/source review (2026-12-13)

## Identity and retained evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The selected fallback from `try_to_release_page()` is factory `FUN_ffffff80084574d8` (`try_to_free_buffers()` behavior-mapped body). Its internal `drop_buffers()` helper begins at `0xffffff80084575f8` and ends at `0xffffff8008457727`; Ghidra provides no local KALLSYMS name for this entry.

One Ghidra 12.2 read-only/no-analysis query against the saved project exported the single helper. Retained facets:

* `drop-buffers-ghidra-evidence-20261213.json`, SHA-256 `275834b9157680a5326cf630fa1d01bb65003f92dad89c01c22bb2fc7e0269a4`.
* `drop-buffers-ghidra-disassembly-20261213.s`, SHA-256 `d801947ad3fa4703da9f1dea207ff60561af485a810622fca618ca36f5e29abd`.
* `drop-buffers-ghidra-pseudocode-20261213.c`, SHA-256 `c8772fbd4e81dea05eb38cede6ea68648219fd1c47969129a0a42887fa7304c6`.
* `drop-buffers-ghidra-xrefs-20261213.tsv`, SHA-256 `441c7707e6a60e829e960fdb564d9c9c0807e4c901009e3892367cad75fe081b`.

The body has 75 instructions and three entry references. Its callers include both `try_to_free_buffers()` branches at `0xffffff800845754c` and `0xffffff800845759c`; the third caller is retained in the xref sidecar.

## Checked factory branch

The helper asserts `PagePrivate` through the page-buffer precondition, reads the head of the page's circular buffer ring, and performs a full first traversal. Each buffer rejects the release if `BH_Dirty` or `BH_Lock` is set or its `b_count` is nonzero. A busy buffer returns zero before list detachment or page state changes. Once every buffer passes, the second traversal removes each buffer's associated-mapping node when present and clears its `b_assoc_map`.

On success the factory writes the ring head through the out pointer, clears `PagePrivate` and `page->private`, then drops the page reference. A zero refcount reaches the factory page-release path; success still returns one. The caller subsequently frees every detached buffer head. These are static branch semantics; buffer contents, callback state and refcount values are not runtime claims.

## Active-source comparison and limits

Active `fs/buffer.c` SHA-256: `54dac9e182b3ecf87941b1bb4d81750a8ef8bbf8797202ecb401b4a22d6773fd`.
The factory body matches `drop_buffers()` at `fs/buffer.c:3238–3261`: `buffer_busy()` checks `b_count | (BH_Dirty | BH_Lock)` at `:3231–3235`, then the assoc-list removal and page-buffer detach occur only after a full clean pass. `page_buffers()` supplies the `PagePrivate` assertion in `include/linux/buffer_head.h:141–146`. Active `__clear_page_buffers()` at `fs/buffer.c:124–129` clears the private flag/value and calls `put_page()`, matching the factory state/refcount sequence. No source discrepancy or patch was found.

This closes the `drop_buffers()` body used by the selected `try_to_release_page()` fallback at bounded source-semantic scope. The helper's local KALLSYMS name is unproven; list validation, page-refcount release, `free_buffer_head()` internals and indirect callers remain separate. This does not close allocator row 845. No build, test, config generation, device access, boot or flash was performed.
