# Factory `move_to_new_page()` — Image/source review (2026-12-13)

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves `move_to_new_page` to VA
`0xffffff80083f4504`, Image offset `0x374504`. The saved Ghidra 12.2 project
exported the function pseudocode/raw instructions and incoming xrefs in one
read-only/no-analysis pass. Export SHA-256:
`02ee7bef3e166a86d73a4ab4691578da60f20d04031ebe3c38d71224b945c3f0`;
xref SHA-256:
`7f04b6673fbb5050d58b21477180598591d8943386c0af4af8a43188d7a501cf`.
Ghidra reports two calls from `migrate_pages()` (`0xffffff80083f3df0` and
`0xffffff80083f4154`) plus one data reference without a containing function.
The saved `migrate_pages()` listing shows this is its inner page-move path.

## Compared behavior

Compared the factory function body at `0xffffff80083f4504` through
`0xffffff80083f48c3` with active `mm/migrate.c:916–994`, the fallback helper
at `mm/migrate.c:879–903`, and the called page-migration helpers. The captured
stock config is
`diagnostics/android-stock-boot-20261130/kernel-config.txt`, SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.

* The factory derives the page mapping and dispatches between ordinary LRU
  pages and `PageMovable` pages. For a movable page it checks isolation,
  treats a page no longer movable as completed, otherwise calls the mapping's
  `migratepage` callback and retains the one-time warning condition. This
  matches the non-LRU branch in active `move_to_new_page()`.
* For an LRU page, the factory selects `migrate_page()` for a null mapping,
  the address-space `migratepage` callback when present, and
  `fallback_migrate_page()` otherwise. The fallback dirty-page mode gate,
  private-buffer release path and generic migration path are present in the
  Image expansion and match the active helper.
* On success the factory clears the movable/isolation state under the same
  condition, preserves mapping flag encodings, and calls the page-cache
  flush helper. These match the active success tail. Factory config disables
  `CONFIG_ZONE_DEVICE`, so the active source's device-public-page conditional
  is compiled out on the selected captured-config build.
* The factory routes generic migration through
  `migrate_page_move_mapping` (`0xffffff80083f2f40`),
  `migrate_page_states` (`0xffffff80083f34cc`) and
  `migrate_page_copy` (`0xffffff80083f3724`), consistent with active helper
  composition. This report does not claim those helper bodies are audited.

No branch discrepancy was found in the reviewed dispatch and success cleanup.

## Disposition and limits

The `move_to_new_page()` dispatch matches active source at bounded
source-semantic scope; no patch is warranted. This does not close the enclosing
`__unmap_and_move()` state machine, anon-vma lifetime, rmap/PTE restoration,
the migration helper bodies, callback runtime results, or the overall
allocator/GIC row. The configuration is the captured 2026-11-30 stock
configuration; exact identity to every historical candidate boot is not
claimed. Static only; no config generation, build, test, or device operation.
