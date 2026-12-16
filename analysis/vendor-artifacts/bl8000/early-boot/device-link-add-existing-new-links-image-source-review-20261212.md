# `device_link_add()` existing/new links and dependency walk — Image/source review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Image symbol: `device_link_add`, offset `0x7fdc3c`, runtime address
`0xffffff800887dc3c`; main function ends at `0x7fe0b0`. The immediately
following `device_is_dependent()` helper occupies `0x7fe0b4..0x7fe1d4`.
KALLSYMS entry is recorded in `android-device-link-kallsyms-20261201.txt`.

Raw listing `device-link-add-stock-image-disassembly-20261201.s`, SHA-256
`ff8c86b7900d7f55dfc15c1589a79b1849f7a5f2cd9d30cbd113176ad7d7c771`.
Active source `drivers/base/core.c`, SHA-256
`eb1ee88663ebe01a35ca9b14ba7ce3220a912e948e86aed64c683658eb822f71`.
Factory/candidate reviewed struct offsets agree in the later layout evidence
summarized in `device-struct-layout-image-vs-source-open-20261212.md`.

## Main `device_link_add()` body

Arguments at entry are `(consumer=x0, supplier=x1, flags=w2)`; the compiler
keeps supplier in `x19`, consumer in `x20`, and incoming flags in `w21`.
The earlier report closes the validation and early runtime-PM acquisition
slice. This review covers the body from the supplier/cycle gate through return.

| Image offsets and observed branch | Active source | Result |
|---|---|---|
| `0x7fdcec..0x7fdd68`: acquire device-link and PM locks; read supplier readiness at `supplier+0x12c`; sync-only skips cycle walk; normal link calls `device_is_dependent(consumer, supplier)`; failed readiness/cycle path unlocks and, when needed, balances the runtime-PM reference before returning NULL | `core.c:332–347`, `468–475` | Match; field offsets corroborated by the later KABI-aware layout dump |
| `0x7fdd6c..0x7fdd7c`: `AUTOREMOVE_SUPPLIER` clears the competing `AUTOREMOVE_CONSUMER` bit before searching | `core.c:349–355` | Match |
| `0x7fdd70..0x7fde90`: walk `supplier->links.consumers`; compare each link's consumer pointer with the requested consumer; existing edge enters the upgrade path | `core.c:357–359` | Match; list head `supplier+0xc0`, `s_node` at `link+0x08`, consumer pointer at `link+0x18` |
| `0x7fde90..0x7fdec4`: for an existing edge, add runtime-PM link accounting only if absent; increment `rpm_active` only for `RPM_ACTIVE` | `core.c:361–368` | Match; flags at `link+0x34`, runtime count at `link+0x38` |
| `0x7fdec4..0x7fdf10`: stateless request increments kref, sets `STATELESS`, and reorders only when converting a managed sync-state-only edge; otherwise returns through common unlock | `core.c:370–380` | Match; kref at `link+0x3c` |
| `0x7fdf14..0x7fdf40`: extend existing link lifetime from consumer-auto-remove to supplier-auto-remove, or clear both auto-remove bits when the new edge must outlive either | `core.c:382–395` | Match |
| `0x7fdf28..0x7fe088`: if existing edge is unmanaged, acquire kref, set `MANAGED`, compute initial status from supplier/consumer device-link states; upgrading sync-only to regular clears `SYNC_STATE_ONLY` and takes reorder path | `core.c:396–405` | Match; status at `link+0x30`, flags at `link+0x34`; status source helper is `device_link_init_status()` at `core.c:159–194` |
| `0x7fe08c..0x7fe0b0`: common reorder and info log for managed non-sync-only links; sync-only link emits its dedicated debug message and bypasses reorder. The common exit at `0x7fdd34..0x7fdd68` releases PM/device-link locks and puts the `PM_RUNTIME|RPM_ACTIVE` reference when no link was returned | `core.c:449–475` | Match in branch order and cleanup polarity; see limits below for outlined helper bodies |
| `0x7fdda0..0x7fddbc`: allocate `0x78` bytes; allocation failure proceeds to common unlock/PM cleanup with NULL result | `core.c:410–412` | Match; `0x78` is the observed factory allocation size |
| `0x7fddc0..0x7fde1c`: initialize `rpm_active=1`, optional extra active ref and runtime-link accounting; hold supplier and consumer device refs; initialize both list nodes, flags and kref | `core.c:414–430` | Match; observed fields: supplier `+0`, s_node `+8`, consumer `+0x18`, c_node `+0x20`, status `+0x30`, flags `+0x34`, rpm_active `+0x38`, kref `+0x3c` |
| `0x7fde1c..0x7fdf40` and `0x7fdfac..0x7fe088`: stateless link starts at `DL_STATE_NONE`; managed link selects initial state from supplier/consumer states; consumer-probe plus `PM_RUNTIME` resumes supplier | `core.c:432–444`; `device_link_init_status()` | Match at bounded branch/state-value scope |
| `0x7fdfe8..0x7fe034`: append s_node to supplier consumers and c_node to consumer suppliers, with list-hardening validity branches around both writes | `core.c:446–447` | Match at list/ordering scope |
| `0x7fe034..0x7fe08c`: sync-only new link emits debug log and exits without reorder; other links enter reorder/info path | `core.c:449–466` | Match |

## `device_is_dependent()` cycle helper

Image helper offset `0x7fe0b4`, runtime address `0xffffff800887e0b4`;
reviewed instructions end at `0x7fe1d4` (the next function starts at
`0x7fe1d8`). Active source is `core.c:119–157`.

| Image branch | Source behavior | Result |
|---|---|---|
| `0x7fe0d0..0x7fe124`: direct `dev == target` returns true; otherwise follow `target->parent` until NULL and return true on a match with `dev` | `device_is_dependent()` lines 138–139 via `device_is_ancestor()` lines 108–116 | Match |
| `0x7fe128..0x7fe16c`: if `dev->p` exists, initialize a child-list iterator, obtain each child, recursively test it, stop on a nonzero result, and exit iterator | `device_for_each_child()` lines 2927–2947 with callback `device_is_dependent` | Match in iteration/recursion/early-exit structure |
| `0x7fe16c..0x7fe1b0`: walk `dev->links.consumers`; skip exactly flags `0xc0` (`SYNC_STATE_ONLY|MANAGED`); direct consumer match returns true; otherwise recurse and stop on nonzero result | `core.c:145–155` | Match; `links.consumers` is `dev+0xc0`; link flags `+0x34`, consumer `+0x18` |
| `0x7fe1b4..0x7fe1d4`: stack-canary failure path | compiler-generated epilogue for the helper | No source behavior difference asserted |

### Ghidra evidence addendum — 2026-12-13

The saved read-only Ghidra project was queried with
`ExportFunctionRefsAndPseudo.java` in `-readOnly -noanalysis` mode for the
single missing facet set at `0xffffff800887e0b4`; the existing raw listing was
reused. The factory Image SHA-256 is
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS resolves the exact entry as
`device_is_dependent$87cf7002265f8ea4a2fa7948cad20539`. Ghidra names the
function object `FUN_ffffff800887e0b4`; the decompiler produced pseudocode
without an error.

Incoming references recorded by the export are calls from
`0xffffff800887dd28` (`device_link_add`), recursive calls at
`0xffffff800887e14c` (child path) and `0xffffff800887e19c` (consumer-link
path), plus a call from `0xffffff8009267d1c` and a data reference at
`0xffffff80092b2e50`. For the selected `device_link_add()` edge, entry
arguments are `(dev=consumer, target=supplier)`; both recursive branches retain
the same target and pass either the child or `link->consumer` as `dev`.

The exported body confirms the source-semantic branches in `core.c:108–157`:
direct equality and target-ancestor walk; child iteration only when `dev->p`
exists, recursively stopping on nonzero; then consumer-link traversal, exact
`flags == 0xc0` skip, direct consumer equality and recursive early exit. The
Image accesses the consumer-list head at `dev+0xc0`, flags at `link+0x34`,
consumer at `link+0x18`; these agree with the reviewed factory/candidate
layout. This closes the helper body for static branch/source comparison, not
runtime dependency state. The additional incoming call and data reference are
recorded but not assigned to a specific boot-path behavior here. The compiler
stack-canary path has no source-level behavior claim.

Canonical output:
`device-is-dependent-image-refs-pseudo-20261213.json`, SHA-256
`7ca3afef2e1e1dddd45e27c366c1b93c31802c4eadd9f10665914231983bbb96`.
No source discrepancy was found; no source patch is indicated.

## Limits / closure boundary

The checked main CFG and recursive cycle-walk semantics match active C at
bounded source-semantic scope. The raw listing predates this addendum; the
focused pseudocode/xref export above fills those missing indexed facets. The
visible `device_reorder_to_tail()` helper body
was subsequently exported and compared separately; see
`device-reorder-to-tail-image-source-review-20261212.md`. This report does
not claim implementation parity for runtime-PM helper bodies, reference-count
primitives, list-hardening validation, or the klist iterator internals.
Those outlined helpers can be audited separately if they remain on the
selected boot path.

The allocation size, flags, state transitions and cleanup conclusions are
Image-derived; no attempt #103 runtime behavior is used. No source change,
config generation, build, test, device operation, boot or flash was performed.
