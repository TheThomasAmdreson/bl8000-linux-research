# Factory CFI module-shadow callbacks — Image/source review (2026-12-15)

## Artifact and method

- Factory Image: `vendor-4.19.Image`
- SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Saved Ghidra project: `bl8000-vendor-4.19-corrected`, program `vendor-4.19.Image`.
- Read-only/no-analysis range export queried the two callbacks in one pass;
  Ghidra did not have Function objects for these addresses, so the script read
  existing Listing instructions and references without creating functions or
  changing the project.
- KALLSYMS assigns `add_module_to_shadow` to
  `0xffffff8008372ab8..0xffffff8008372b4b` and
  `remove_module_from_shadow` to `0xffffff8008372b68..0xffffff8008372bc7`.
- Saved raw output: `cfi-shadow-callback-ranges-image-instructions-20261215.s`
  (SHA-256 `22aa75e6c491650e72799b4054d063b65825a4566dbe1fb6761abb7863ac302f`).
- Saved reference listing:
  `cfi-shadow-callback-ranges-image-xrefs-20261215.tsv`
  (SHA-256 `d136f3a84155da340e38a6d98493ab5e82fdc378b70f24a3478a68a87c7f9ef0`).
- Complete Ghidra log:
  `cfi-shadow-callback-ranges-ghidra-readonly-20261215.log`
  (SHA-256 `83fcac7daa13837bc35781bd39e3cc3c763d204e13779cc470ffe3b8462327ee`).

## Image control flow

### `add_module_to_shadow`

The callback receives the new shadow in `x0` and module in `x1`; this is
corroborated by `update_shadow` at `0xffffff80083728f8`, which sets `x0` to
the new shadow, `x1` to the module and calls its callback through `blr x20`
at `0xffffff8008372998`. The Image reads the module checker pointer at
`mod+0x108`, derives its 4 KiB page index relative to shadow `min_page`
(`shadow+0x10`), and stops without adding entries if the checker page cannot
be represented in the 0xff0-entry shadow. A non-page-aligned checker branches
to `brk #0x800` at `0xffffff8008372b48`.

It rounds `mod->core_layout.base` down to a page and rounds
`base + text_size` down to a page; the observed fields are `mod+0x180` and
`mod+0x18c`. For each page in that inclusive range, an out-of-shadow page is
skipped. A valid shadow slot must contain `0xffff` (invalid); an already
occupied slot branches to `brk #0x800` at `0xffffff8008372b44`. Otherwise the
callback stores the checker page index in the 16-bit slot.

### `remove_module_from_shadow`

The callback uses the same module core-text bounds (`mod+0x180`, `mod+0x18c`)
and shadow `min_page` (`shadow+0x10`). It walks the inclusive, page-rounded
range, skips indices outside the shadow, and writes `0xffff` to each
representable 16-bit slot. It does not first test that the slot contains this
module's checker index.

## Callers and source comparison

Factory wrapper `cfi_module_add` at `0xffffff80083728dc` forms the add callback
pointer at `0xffffff80083728e8`; the load-side caller prepares that callback
at `0xffffff80082f2a6c` and calls `update_shadow` at `0xffffff80082f2a74`.
Factory wrapper `cfi_module_remove` at `0xffffff8008372b4c` forms the remove
callback pointer at `0xffffff8008372b58`; the free-side caller prepares it at
`0xffffff80082eff48` and calls `update_shadow` at `0xffffff80082eff50`.
Those saved call windows establish the callback selection and call order at
these sites, not that any particular module was loaded or removed at runtime.

The logic matches the generic Xiaomi Ruby `kernel/cfi.c` functions
`add_module_to_shadow()` and `remove_module_from_shadow()` (commit
`914ba8403bb3a957ed37b99dcecdbafce9d16121`; file SHA-256
`7d00878754efe69eb564a0f13346a828c1492cd963504c5c1ecdcb9941f03455`;
source lines 133–177). This is only an API/algorithm comparison. The active
BL8000 reconstruction has no `kernel/cfi.c` or `include/linux/cfi.h`, and its
`module.c`/`module.h` lack the corresponding CFI integration. The donor match
does not authenticate Xiaomi as the BL8000 source revision.

No source patch is made: this callback slice identifies behavior and field
offsets in the Image, but the complete Android 4.19 CFI/ThinLTO implementation
and provenance remain open. No pseudocode was available because the saved
Ghidra project had no Function objects at these two callback addresses; the
conclusions above are from the complete saved Listing ranges, xrefs, caller
windows and comparison source. This does not establish a CFI event or module
load outcome during boot.

## Next static step

Trace the already identified load/free callsites into their surrounding module
lifecycle branches and compare the CFI callback ordering with active
`kernel/module.c`; keep the missing authenticated Android 4.19 CFI runtime and
compiler/build support as an explicit source-closure gap. No build, test,
config generation, device access, boot or flash.
