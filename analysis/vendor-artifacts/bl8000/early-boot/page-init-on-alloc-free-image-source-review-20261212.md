# Page allocator `init_on_alloc` / `init_on_free` source review — 2026-12-12

## Scope and artifact identity

This review covers the factory Image's page-allocator zeroing controls and
their early command-line handlers, then restores the corresponding active
source behavior. It does not close the separate SLUB callsites that also read
the two global keys.

Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Ghidra Image base: `0xffffff8008080000`  
Captured factory config: `diagnostics/android-stock-boot-20261130/kernel-config.txt`  
Config SHA-256: `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.

The saved config leaves both `CONFIG_INIT_ON_ALLOC_DEFAULT_ON` and
`CONFIG_INIT_ON_FREE_DEFAULT_ON` unset. This establishes the captured defaults
only; it does not establish whether a runtime boot command line overrides
them.

## Factory evidence

* KALLSYMS identifies the global static keys `init_on_alloc` at
  `0xffffff800a1721e4` and `init_on_free` at `0xffffff800a1721e8`.
* `get_page_from_freelist()` at `0xffffff8008399164` reads both globals in
  its page-preparation branch. The retained pseudocode shows that, when
  `init_on_free` is off, it clears the page if `__GFP_ZERO` is set or
  `init_on_alloc` is enabled. The actual clear call is the factory
  `clear_page` symbol at `0xffffff800808b71c`.
* `free_unref_page_prepare()` at `0xffffff800839753c` reads `init_on_free`
  at `0xffffff8008397690`; its selected branch calls `clear_page` at
  `0xffffff80083976c0` before the page is returned to the allocator.
  `__free_pages_ok()` at `0xffffff80083966a0` is retained in the same export
  for the other free path.
* `early_init_on_alloc()` is identified at `0xffffff8009c409b8`. Its saved
  pseudocode parses a boolean with `kstrtobool` at `0xffffff800865f768`,
  rejects a null argument with `-EINVAL`, and enables/disables the key.
  `early_init_on_free()` at `0xffffff8009c40ad0` has no Ghidra Function
  object, so only its bounded raw-address window is retained. The listing is
  the corresponding static-key handler, including boolean parse and
  enable/disable paths, using the `init_on_free` cell at data address
  `0xffffff800a1721e8`.
* Existing global xref exports show additional `init_on_alloc` and
  `init_on_free` users in slab code. Those callsites have not been compared
  here and remain open.

Retained evidence: `init-on-page-stock-export-20261212.txt`,
`init-on-free-handler-stock-window-20261212.s`,
`init-on-free-page-path-stock-export-20261212.txt`,
`init-on-page-alloc-xrefs-20261212.tsv`,
`init-on-page-free-xrefs-20261212.tsv`,
`init-on-alloc-global-xrefs-20261212.tsv`, and
`init-on-free-global-xrefs-20261212.tsv`. No new Ghidra export was required.

## Active-source restoration

Restored the two default-off Kconfig controls and the Image-supported early
parameters. `include/linux/mm.h` now declares the static keys and provides
`want_init_on_alloc()` / `want_init_on_free()` (`include/linux/mm.h:2636–2656`).
In `mm/page_alloc.c:136–179`, static-key defaults and the two `early_param`
handlers restore the enable/disable branches. `kernel_init_free_pages()` at
`mm/page_alloc.c:1055–1064` clears each high page with KASAN temporarily
disabled; `free_pages_prepare()` calls it after `arch_free_page()` at
`mm/page_alloc.c:1117–1118`. The allocation path at
`mm/page_alloc.c:1946–1950,1999–2005` uses the Image-matched free-page
prezero gate and `want_init_on_alloc()`, preserving `__GFP_ZERO` behavior.
`security/Kconfig:279` sources the new two-option
`security/Kconfig.hardening`; both defaults are false, matching the captured
factory config.

Active-source hashes at review time: `mm/page_alloc.c`
`b46e449f32c075250286c1553cc7fc385bae4d97d4f83ebae2c72f58a3586f92`,
`include/linux/mm.h`
`909092211f4787b1d8d235f377b5cd8d463f17004b2479ee5f75bc859f11fc1a`,
`security/Kconfig`
`bf17e615ca2c65416d3bd173f7c0ccaab243fe43823a90852ed7a285bdc5031e`, and
`security/Kconfig.hardening`
`2451902b304f073f4a3dd5d405538d4895ee50705ecb2f70351fa4f6f4677873`.

This restores the page-allocator path only. The xref-confirmed SLUB users of
the keys, their interaction with slab zeroing, and generated object/layout
parity remain open. No build, test, config generation, or device operation
was run.
