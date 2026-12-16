# Factory `kernfs_get()` — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Exact KALLSYMS symbol `kernfs_get`: VA `0xffffff80084ae1ac`; Ghidra body ends
at `0xffffff80084ae1ef`. The focused function export contains 17 instructions,
pseudocode and 16 incoming references in
`kernfs-get-image-evidence-20261214.json`; one direct call comes from
`internal_create_group()` at `0xffffff80084b3488`. The exact symbol lookup is
in `kernfs-get-group-create-kallsyms-lookup-20261214.txt`.

## Checked branch

Factory code returns immediately for a NULL node. For a non-NULL node, it
checks the count; a nonzero count calls `__ll_sc_atomic_add(1, kn)`. A zero
count enters the warning/BRK block. Ghidra treats the BRK at
`0xffffff80084ae1ec` as the end of the function body, so its function export
omits the post-BRK continuation. A short read-only range export confirms the
saved Ghidra listing ends at BRK; the raw factory Image word immediately after
it at `0xffffff80084ae1f0`, independently cross-checked against the function
entry bytes, decodes as a branch to `0xffffff80084ae1c8`, the same atomic-add
setup. Raw bytes and the AArch64 branch decode are in
`kernfs-get-post-brk-image-bytes-20261214.txt` (the focused range JSON is saved
alongside it).

This matches active `fs/kernfs/dir.c:491–498`: `if (kn)`, `WARN_ON(!count)`,
then `atomic_inc(&kn->count)`. The warning exception handler's runtime
behavior is outside this review. This closes the temporary reference helper
called by the factory base PM group worker, including the code-layout
continuation after the warning trap. No source patch is supported. It does not
prove a particular node count or reference operation at runtime. No #103
evidence was used. No build, test, config generation, device access, boot, or
flash was performed.
