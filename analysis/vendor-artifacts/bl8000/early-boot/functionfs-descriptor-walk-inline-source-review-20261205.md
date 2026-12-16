# Factory FunctionFS descriptor walk: inlined source review — 2026-12-05

## Evidence identity

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The exact KALLSYMS span for `ffs_func_bind` is
`0xffffff8008cefbe8..0xffffff8008cf0e30`. It contains no standalone symbol
for `ffs_do_descs()` or `ffs_do_single_desc()`; the active source helpers are
inlined into the bind path. The Image-bounded listing and names are
`functionfs-stock-disassembly-20261205.s` and
`functionfs-stock-kallsyms-20261205.txt`.

## Source-to-Image control-flow match

The active source is `drivers/usb/gadget/function/f_fs.c`, principally
`ffs_do_descs()` (line 2068), `ffs_do_single_desc()`, and the invocations from
`_ffs_func_bind()` (line 2978). The optimized Image keeps the same traversal
shape but duplicates/inlines it for the speed-specific descriptor passes.

- The loop maintains a descriptor ordinal and advances through the raw byte
  stream. When the ordinal reaches the declared count, it passes a null
  descriptor to the entity callback; the callback runs before the null check,
  then the parser returns bytes consumed (`_len - len`). The emitted traversal
  has the callback dispatch and null termination in the corresponding loops
  around `0xffffff8008cf01d8`, `0xffffff8008cf0460`, and their later copies.
- For a present descriptor, the Image checks that at least the two-byte
  header is available, reads `bLength`/`bDescriptorType`, rejects a length
  exceeding remaining input, and dispatches the descriptor-type switch. The
  switch uses a bounded jump table; malformed/unsupported cases converge on
  `-EINVAL` (`-22`). The source `ffs_do_single_desc()` likewise validates the
  descriptor length and each supported descriptor's required structure size.
- Entity callbacks receive the expected `(type, valuep, desc, priv)` register
  tuple. Interface/string/endpoint entities use descriptor-relative byte
  addresses; negative callback returns leave the parser and propagate through
  the bind error path. Calls through the `__ffs_func_bind_do_descs` CFI thunk
  are present at `0xffffff8008ceffd8`, `0xffffff8008cf0004`,
  `0xffffff8008cf01e8`, and `0xffffff8008cf0480`. Calls through the
  `__ffs_func_bind_do_nums` thunk include `0xffffff8008cf06f8`,
  `0xffffff8008cf0760`, and `0xffffff8008cf07d0`; the OS-descriptor callback
  thunk is called at `0xffffff8008cf0bb4`.
- Successful descriptor parsing decrements the remaining-byte count by the
  returned descriptor length, advances the data pointer by that same length,
  increments the ordinal, and repeats. The active source's `len -= ret`,
  `data += ret`, and `++num` sequence matches this observed loop structure.
- Bind errors from the speed passes and renumbering pass converge on the
  existing `error:` return path. The factory body does not visibly release
  already claimed USB endpoints on that path, matching the source's explicit
  `/* XXX Do we need to release all claimed endpoints here? */` comment. This
  is an observed cleanup limitation, not a reconstruction fix.

## Limits and remaining work

This verifies the descriptor-stream traversal and callback/error propagation
at the semantic control-flow level for the inspected inlined passes. The large
body is compiler-optimized and shares blocks among descriptor types and speed
passes; no source-line/PC map or byte-for-byte compiler parity is claimed.
The formula/order/alignment of VLA items is now cross-checked in
`functionfs-vla-unbind-error-unwind-review-20261205.md`; exact numeric runtime
offsets and conditional OS-descriptor slice contents still depend on the FFS
counts and OS-string state. The complete error/refcount unwind across all
configurations and mount lifecycle are still open. The callback bodies and
bind prologue are reviewed separately in
`functionfs-descriptor-callback-source-reconciliation-20261205.md` and
`functionfs-bind-prologue-source-review-20261205.md`.

Static Image/source inspection only. No kernel build, test, phone operation,
flash, boot, or reboot was performed.
