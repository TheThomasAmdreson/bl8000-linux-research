# Factory CFI slowpath and failure handler — 2026-12-15

## Artifact identity and export

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Embedded factory IKCONFIG SHA-256:
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
  It enables `CONFIG_CFI=y`, `CONFIG_CFI_CLANG=y`,
  `CONFIG_CFI_CLANG_SHADOW=y`, `CONFIG_LTO_CLANG=y`, and modules; it leaves
  `CONFIG_CFI_PERMISSIVE` unset.
- Exact factory KALLSYMS identities: `__cfi_slowpath` at
  `0xffffff8008372bc8`; `__ubsan_handle_cfi_check_fail_abort` at
  `0xffffff8008372cf0`.
- Ghidra project: saved `bl8000-vendor-4.19-corrected`, program
  `vendor-4.19.Image`. A single batch processed these two addresses with
  `analyzeHeadless -readOnly -noanalysis`; it did not import the Image,
  re-run analysis, or save project changes.
- Raw instructions, pseudocode and ReferenceManager refs are retained in
  `cfi-slowpath-chain-ghidra-readonly-20261215.log` and the split
  `cfi-slowpath-chain-image-instructions-20261215.s`,
  `cfi-slowpath-chain-image-pseudocode-20261215.c`, and
  `cfi-slowpath-chain-image-xrefs-20261215.tsv`.
- The first function has one 74-instruction body range
  `0xffffff8008372bc8..0xffffff8008372cef`; Ghidra recorded 14,561 incoming
  references to addresses in that body and 32 outgoing references. This is a
  body-reference count, not a count of unique callers. The abort handler has
  six instructions, two incoming DATA refs and three outgoing refs.

## Checked Image behavior

At `__cfi_slowpath`, the AArch64 entry ABI is `(type_id, target, diagnostic)`
in `x0`, `x1`, `x2`; Ghidra's recovered function signature is untyped and is
not used as ABI proof. The body reads a global pointer at
`0xffffff8009d73800`, enters the read-side critical section, and checks
whether the target lies within the shadow object's module-address bounds. For
an in-range target it calculates a page index, loads a 16-bit shadow entry,
rejects the invalid sentinel, and derives an indirect checker address. If the
shadow path has no checker, it leaves the read-side section and takes a
preemption-protected module lookup; a module checker field is used when
available, otherwise the code falls back to a kernel checker address formed
at `0xffffff8008372cc4..0xffffff8008372cc8`. It finally calls the selected
checker indirectly with the original three arguments.

The checker address is an observed computed-call target
(`0xffffff8008194000`) in the saved ReferenceManager. Its exact KALLSYMS
identity and body have not yet been recovered, so this report does not claim
that the target is definitively named `__cfi_check` or compare its type-ID
matching algorithm. The Image body shows the dispatcher and the selected
fallback address only.

The exact KALLSYMS abort handler at `0xffffff8008372cf0` loads the
`CFI failure (target: %pF)` diagnostic, passes it to the Image printk helper,
then executes `brk #0x800`. This is the emitted failure path. This review did
not decode its `__bug_table` record or claim how a particular runtime trap is
handled.

## Source comparison and confirmed gap

The local Xiaomi `ruby-s-oss` tree at commit
`914ba8403bb3a957ed37b99dcecdbafce9d16121` is used only as a generic source
comparison. Its `kernel/cfi.c` (SHA-256
`7d00878754efe69eb564a0f13346a828c1492cd963504c5c1ecdcb9941f03455`)
defines `cfi_slowpath_handler` as `__cfi_slowpath` and
`cfi_failure_handler` as `__ubsan_handle_cfi_check_fail_abort` when CFI is
enforcing. Its `ptr_to_check_fn()` / `find_cfi_check()` implement a shadow
lookup with fallback to `__module_address()` and the kernel `__cfi_check`; its
failure helper logs the target and executes `BUG()`. That generic logic is
consistent with the checked Image dispatcher and abort-handler shape. This
does not prove Xiaomi's patch revision is BL8000's source.

The active reconstruction does not contain `kernel/cfi.c` or
`include/linux/cfi.h`; its `arch/Kconfig`, `arch/arm64/Kconfig`, kernel
Makefile, compiler header, and build rules have no CFI/LTO selectors or
instrumentation. The exact active-tree hashes are recorded in
`factory-clang-lto-cfi-source-closure-gap-20261215.md`. This confirms that the
CFI runtime and build support still need reconstruction. No donor files were
copied: the target CFI checker at `0xffffff8008194000` and its data/layout
context remain open, and the Xiaomi tree is not BL8000 authority.

## Limits and next step

This establishes the factory Image's CFI dispatch/failure control flow and
the active source gap at bounded static scope. It does not show that a CFI
failure occurred, that a USB callback ran, or that omission of CFI alone
prevents boot. Next resolve the exact checker target
`0xffffff8008194000` (including whether it is a named function, jump-table
dispatcher, or another generated body), compare its type-check path with
factory data/config, and then identify factory-provenance Android 4.19 CFI
source before any implementation change. Static only; no build, test, config
generation, device operation, boot, or flash.

## Addendum — exact generated checker and failure edge (2026-12-15)

The saved project was queried again read-only/no-analysis for
`0xffffff8008194000`. A fresh exact-Image KALLSYMS decode (`symbols=168096`,
address table and compressed-name markers validated) identifies this address
as `__cfi_check`, superseding the unresolved-name caveat above. Image SHA-256
remains
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The checker body is `0xffffff8008194000..0xffffff80081fff77`. Ghidra records a
computed call from `__cfi_slowpath` at `0xffffff8008372cd8` and one DATA
reference at `0xffffff8009288e08`. The raw body and all recorded in/out refs
are retained in `cfi-checker-ghidra-readonly-20261215.log` (SHA-256
`91caf98e0bc5a4c9ce17e89e7f49243aeb8fbd16b0ece3ebcb3d0afd2896f6eb`).

The entry uses x0 in repeated 64-bit comparisons and branches across a large
generated dispatch body; the slowpath passes its type ID in x0 and target in
x1. The selected leaf compares x1 against expected target addresses and
returns on an allowed match. The shared failure edge at
`0xffffff80081f9894` calls exact KALLSYMS `__cfi_check_fail`
(`0xffffff8008372d08`); that six-instruction function logs via the Image
printk helper at `0xffffff80082a7870` then executes `brk #0x800`. The checker's
whole-function pseudocode export failed with Ghidra's
`Flow exceeded maximum allowable instructions`; therefore no claim is made
that every generated type-ID leaf or every expected target has been enumerated.
The bounded dispatch shape and failure edge are confirmed, but individual
USB callback type IDs remain unassigned.

The active tree still lacks the Android 4.19 CFI compiler/runtime source and
build integration identified in the companion source-gap report. This
compiler-generated `__cfi_check` body cannot be restored by copying a generic
device tree or by adding config symbols. No active source patch is justified
by this slice. This closes the generated checker identity and failure edge,
not the factory CFI source closure or any runtime CFI outcome. Next focused
edge: map one MTU3/xHCI indirect callback's Image type ID, target and
`__cfi_check` path to the exact callback/CFI table before addressing source
provenance.

## Correction — MTU3 checker edge closed (2026-12-15)

The focused MTU3 callback review now resolves the selected type-ID leaf and
the module-shadow fallback. For `platform_drv_probe` type ID
`0xcaa8ce70472f848f`, `__cfi_check` at `0xffffff8008194000` checks the range
starting `0xffffff800926f0ac`; the stored MTU3 thunk at `0xffffff800926f470`
is accepted at index 241 of the `0x1c8` entry range. The earlier apparent
range mismatch was an incorrect ADRP immediate decode and is withdrawn. The
module shadow is populated for module ranges; the built-in MTU3 thunk falls
through the Image's `__module_address` lookup to the kernel checker. Details,
saved read-only exports and limits:
`mtu3-probe-cfi-typeid-image-source-review-20261215.md`. This closes one
static callback CFI edge; whole-function checker pseudocode and authenticated
factory CFI/ThinLTO source support remain open. No source patch or runtime
CFI outcome is inferred.
