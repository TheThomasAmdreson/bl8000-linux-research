# Factory `get_swap_page()` Image/source review — 2026-12-13

## Evidence identity and scope

- Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory KALLSYMS identifies `get_swap_page` at `0xffffff80083ebd24`;
  `add_to_swap()` calls it at `0xffffff80083e5dc0`.
- Read-only Ghidra export:
  `get-swap-page-ghidra-evidence-20261213.json`; function body
  `0xffffff80083ebd24–0xffffff80083ebf63`, 144 instructions, 3 incoming
  references (two calls and one data reference), with pseudocode. No data-table
  export is needed for this function. Exact-entry Ghidra references do not
  exclude computed or otherwise unrecorded references.
- Captured running-stock config evidence is the saved config
  `diagnostics/android-stock-boot-20261130/kernel-config.txt` (SHA-256
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`) and
  derived preprocessor view `stock-config-exact-autoconf-20261205.h` (SHA-256
  `905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb`). It
  was captured from the live stock `4.19.191+ #1` kernel documented in that
  directory's README; exact equivalence between that running kernel and this
  Image is not independently established. The capture enables `CONFIG_SWAP`,
  `CONFIG_MEMCG_SWAP` and `CONFIG_MEMCG_SWAP_ENABLED`, and has no
  `CONFIG_TRANSPARENT_HUGEPAGE` definition. The separate
  `stock-config-olddefconfig` is a remapped Kconfig result and is not treated
  as independent proof of this Image's build settings.

## Checked behavior against active source

Factory `get_swap_page()` matches active `mm/swap_slots.c:310–359` at bounded
control-flow scope:

1. It initializes an empty swap entry. The active source's
   `PageTransHuge()`/`CONFIG_THP_SWAP` branch is compiled out in this Image's
   observed body: the factory function proceeds directly through the ordinary
   slot-cache path. The running-stock config capture also has no
   `CONFIG_TRANSPARENT_HUGEPAGE` definition, consistent with that body, but is
   not treated as independent proof of this Image's config provenance.
2. For ordinary pages, it obtains the current CPU's slot cache and invokes the
   cache-active check. The Image checks enabled/initialized state and compares
   global free swap pages with per-online-CPU thresholds. Its constants
   `0x140` and `0x80` correspond to active `THRESHOLD_ACTIVATE_SWAP_SLOTS_CACHE`
   and `THRESHOLD_DEACTIVATE_SWAP_SLOTS_CACHE` (`5*64` and `2*64`). On crossing
   the lower threshold it deactivates the cache and drains per-CPU slots;
   activation occurs above the upper threshold.
3. If the cache is active and allocated, the Image takes the per-CPU allocation
   mutex, consumes and clears one cached entry when available, or refills with
   up to `SWAP_SLOTS_CACHE_SIZE` entries via exact factory `get_swap_pages()`
   at `0xffffff80083e6d98`. If there is no usable cache entry, it calls that
   function for one entry. These arguments and branches match
   `refill_swap_slots_cache()` and the direct fallback in active source.
   `get_swap_pages()` internals are reviewed separately in
   `get-swap-pages-image-source-review-20261213.md`.
4. The common path calls the body at `0xffffff80083fb218` with the page and
   entry, then if charging fails calls `put_swap_page()` at
   `0xffffff80083e7878` and zeros the returned entry. This agrees with active
   `mem_cgroup_try_charge_swap()` and `get_swap_page()`; the captured config
   enables memcg swap accounting. It does not establish that a charge succeeds
   on any particular boot.

## Disposition and limits

No confirmed Image/source discrepancy was found; no source patch is justified.
The checked swap-entry selection, slot-cache threshold/refill/fallback and
memcg failure cleanup branches match. The exact final LK FDT and runtime swap
availability, slot-cache activation, selected branch, and charge outcome are
not inferred. Lower-level swap-map/provider branches remain open. The
live-stock config capture comes from a
documented `4.19.191+ #1` boot but has not been independently tied to this
Image hash; compile-time statements about this Image are therefore based on
the Image body, with the captured config serving only as consistent context.
Row 845 remains Partial. Static audit only;
no config generation, build, test, device operation, boot or flash.

Active-source snapshot hashes: `mm/swap_slots.c`
`aef679fbcd2fcd697d173078d3f6a38307de1f0c6f2d9c0118c08eec5ee7ee24`,
`include/linux/swap_slots.h`
`2c3613d622ae6a690690b3571d905baf74c75e4e6d21a6e0c59ae7d15b6d0f76`, and
`mm/memcontrol.c`
`8ee0adc2424901316c7d351559ed5c4504033bab721b89f2405244e889b104e5`.
