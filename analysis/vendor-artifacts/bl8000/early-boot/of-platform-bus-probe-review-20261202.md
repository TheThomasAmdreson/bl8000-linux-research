# `of_platform_bus_probe` stock Image review

## Identity and ABI

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Exact KALLSYMS resolves `of_platform_bus_probe` at `0xffffff8008e72ca4`, with
the next function `of_platform_populate` at `0xffffff8008e73320`. Its C ABI is
`(root, matches, parent)` in `x0`, `x1`, `x2`.

Raw instructions: `of-platform-bus-probe-stock-disassembly-20261202.s`.

## Observed control flow

The function takes a reference to the supplied root or resolves `/` if root is
NULL. A missing root returns `-EINVAL`. On the normal path it emits the debug
messages, then checks whether the root itself matches `matches`:

* If the root matches, it calls
  `of_platform_bus_create(root, matches, NULL, parent, false)` and ignores its
  return value. It does not separately walk the root's immediate children.
* Otherwise it walks the root's immediate children. For each child matching
  `matches`, it calls `of_platform_bus_create(child, matches, NULL, parent,
  false)` and ignores the return value, continuing the child iteration.

After either branch it drops the root reference and returns zero. The recursive
`of_platform_bus_create()` helper still has its own return handling while
walking a matched bus subtree; this wrapper does not expose that status.

## Active reconstruction correction (2026-12-11)

The original restoration note above was incomplete: it checked the obsolete
`sources/linux-4.19.191-kernel6` tree, not the active
`sources/linux-4.19.191-stock-reconstruction` tree. Rechecking the latter
against the raw listing found a real mismatch. Active source previously saved
and broke on `of_platform_bus_create()` errors in the child loop and returned
that error; the exact Image ignores those helper results, continues the loop,
and returns zero after a valid root. The root-matches branch also explicitly
returns zero after its helper call. The no-root path remains `-EINVAL`.

Corrected the active `drivers/of/platform.c` accordingly. Its SHA-256 after
the additional `of_platform_populate()` correction in the follow-up report is
`0f4db87ab09daa894b00cddb4e873f3ab747e64071a5c2a2cab41346f6e8eeb6`.
The authority is the factory Image listing
`of-platform-bus-probe-stock-disassembly-20261202.s` (SHA-256
`1aee3774bfecfdd3c9475da1a11c54b0e033461e5e1e581b41274df9a781f1de`), not
the comparison tree. This closes the bounded function-body semantic mismatch
in the active tree; it does not prove runtime match-table contents, recursive
child creation success, or which node branch the exact #103 final device tree
took. No build, test, device access, or flashing was performed.
