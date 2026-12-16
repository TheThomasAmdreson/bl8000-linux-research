# MTK Type-C mux state callback and CFI dispatch — 2026-12-14

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
`typec-mux-set-stock-disassembly-20261203.s` SHA-256:
`75ea3f4a6b0ecf0080a76cf0c59083bc7c15093dc1a3b36ccd48992a224d2a2b`.
`typec-mux-probe-stock-disassembly-20261203.s` SHA-256:
`d09aacf620026dff6a7675e2448427cdeed77345e2c65fdf5744dce3be1367b2`.

## Factory callback flow

`mtk_typec_mux_set` is KALLSYMS-identified at VA `0xffffff8008bd1a1c`.
The saved body:

1. Gets the MTK mux-switch provider context from the mux object's driver data
   (`[mux+0xb8]`), reads previous state at context `+0x1c`, logs it and the
   requested state.
2. Returns zero immediately when old and requested states match.
3. Otherwise locks the MTK mux list and walks its records. For each non-null
   mux handle it loads the callback at mux-object offset `+0x3b8`.
4. It compares that callback pointer with `0xffffff80092522e8`. Equality takes
   the indirect `blr x8` at `0xffffff8008bd1a94`; mismatch enters the Image's
   CFI failure path. After traversal it stores the requested state at context
   `+0x1c`, unlocks and returns zero. Callback return values are ignored.

The saved provider probe listing constructs its `typec_mux_desc` with callback
pointer `0xffffff80092522e8` at `0xffffff8008bd1974..0x8bd1988`, then calls
generic `typec_mux_register()` at `0xffffff8008cfe324`. Factory KALLSYMS in
`mtk-typec-mux-set-cfi-target-kallsyms-20261214.txt` labels
`0xffffff80092522e8` both as the CFI entry for `mtk_typec_mux_set` and as the
type-id address for `int(typec_mux *, int)`. The raw Image word at that address
(file offset `0x11d22e8`, Image mapping base `0xffffff8008080000`) is
`cd fd e5 17`, little-endian `0x17e5fdcd`; decoding its AArch64 branch
immediate yields target `0xffffff8008bd1a1c`. This resolves the indirect
callback to the named body and confirms the same canonical CFI entry is used
at registration and dispatch.

## Active source comparison

Active `drivers/misc/mediatek/typec/switch/mux_switch.c` SHA-256
`71cca5055993ce69a23be6a82353064cdda7e4f3e2da0e73789163c2d38f6a31`
matches this flow at `mtk_typec_mux_set()` lines 173–191: drvdata lookup,
old-state no-op, mutex/list traversal, callback invocation, state update,
unlock and zero result. The active `typec_mux_switch_probe()` assigns
`mux_desc.set = mtk_typec_mux_set` and its context; generic
`drivers/usb/typec/mux.c` SHA-256
`5eb6174fde74efcf6ccd6b1676bca87a1f9682b38ef62f272e627e4c83d035b2`
stores descriptor callback/context at registration (lines 313–340).

No source discrepancy was found. This closes the bounded mux-state CFI
callback edge only; it does not establish FDT-based probe reachability, mux
provider registration success, physical lane switching or generated CFI/build
parity. Saved listings and KALLSYMS plus direct Image bytes were sufficient;
no new Ghidra export was needed. No build, test, config generation, device
run, boot or flash was performed.
