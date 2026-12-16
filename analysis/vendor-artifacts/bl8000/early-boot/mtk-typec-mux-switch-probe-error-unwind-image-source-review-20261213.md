# MTK Type-C switch/mux provider probe error unwind — 2026-12-13

## Result

Factory `typec_mux_switch_probe()` and active `mux_switch.c` agree on the
bounded allocation, switch-then-mux registration order, and failure unwinds:

- Context allocation failure returns `-ENOMEM`.
- Switch registration failure returns that error; no switch unregister is
  attempted because no switch was registered.
- If mux registration fails after switch registration, the factory unregisters
  the switch child, logs the mux error, and returns the mux errno. Active source
  performs the same rollback and returns `PTR_ERR(ctx->mux)`.
- Successful probe publishes the context to the singleton and platform drvdata
  and returns zero.

Both factory and active source also omit freeing the raw context allocation on
the switch/mux registration failure paths. This is preserved factory behavior,
not an active-source discrepancy. No patch was made.

## Artifact identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact function from retained KALLSYMS/profile mapping:
  `typec_mux_switch_probe`, VA `0xffffff8008bd18bc`, Image offset `0xb518bc`;
  body through `0xffffff8008bd1a10`.
- Saved raw listing: `typec-mux-probe-stock-disassembly-20261203.s`, SHA-256
  `d09aacf620026dff6a7675e2448427cdeed77345e2c65fdf5744dce3be1367b2`.
- Active source:
  `sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/typec/switch/mux_switch.c`,
  post-edit SHA-256 `71cca5055993ce69a23be6a82353064cdda7e4f3e2da0e73789163c2d38f6a31`.

## Branch/source mapping

Factory allocates a zeroed 0x20-byte context at
`0xffffff8008bd1910`; NULL branches to `-ENOMEM` at
`0xffffff8008bd1968..0x8bd196c`. It stores `dev`, creates the switch
descriptor, and calls generic `typec_switch_register()` at
`0xffffff8008bd193c`. The error-pointer check/return branch is
`0xffffff8008bd1940..0x8bd1964`. Active source uses `kzalloc(sizeof(*ctx),
GFP_KERNEL)`, sets `ctx->dev`, calls `typec_switch_register()`, and returns
`PTR_ERR(ctx->sw)` on error.

On switch success, factory constructs the mux descriptor and calls generic
`typec_mux_register()` at `0xffffff8008bd198c`. Its error branch at
`0xffffff8008bd1990..0x8bd19bc` loads the switch handle from context `+8`,
calls `typec_switch_unregister()` at `0xffffff8008cfe0f4`, logs, and returns
the mux error from context `+16`. It does not free the context. Active source
does the same switch unregister and returns `PTR_ERR(ctx->mux)`; it likewise
does not free `ctx`.

Success branch `0xffffff8008bd19c0..0x8bd19e4` writes the singleton pointer at
`0xffffff800a5631c8`, stores context as platform drvdata (`pdev+0xc8`), logs,
and returns zero. Active source calls `platform_set_drvdata(pdev, ctx)` and
`WRITE_ONCE(mux_switch, ctx)` before returning zero. The factory remove entry
at `0xffffff8008bd1a14` returns zero without teardown; active source preserves
the success-only stub.

## Limits

This compares probe control flow and cleanup scope only. It does not prove
runtime provider registration success, allocation success/leak impact, FDT
probe reachability, orientation event delivery, or compiled-object parity.
Static only; no config generation, build, test, device operation, boot, or
flash.
