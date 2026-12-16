# Type-C mux probe error-unwind correction

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Stock `typec_mux_switch_probe` starts at `0xffffff8008bd18bc`; exact bounded
  listing `typec-mux-probe-stock-disassembly-20261203.s` ends at
  `0xffffff8008bd1a18`, SHA-256
  `d09aacf620026dff6a7675e2448427cdeed77345e2c65fdf5744dce3be1367b2`.
- Factory registration targets: `typec_switch_register`
  `0xffffff8008cfe008`, `typec_mux_register` `0xffffff8008cfe324`, and
  `typec_switch_unregister` `0xffffff8008cfe0f4`.
- Active source: `drivers/misc/mediatek/typec/switch/mux_switch.c`, SHA-256
  after correction `2b4874bd3034cd4da57da9ef8acf606674204654022d2b3a53584c5886cb5ed8`.

## Image behavior and source correction

The probe allocates a zeroed 0x20-byte context (`x0=dev`, allocation size in
`w2=0x20`) and stores the device at context `+0`. It calls
`typec_switch_register(dev, &sw_desc)` with descriptor `{fwnode, set, ctx}`.
The returned handle is stored at context `+8`. If it is an error pointer, the
Image returns that exact error from `ctx+8` without calling a free routine.

On switch success it calls `typec_mux_register(dev, &mux_desc)` with the same
fwnode/context and the mux CFI callback; the returned handle is stored at
context `+16`. If mux registration fails, stock calls
`typec_switch_unregister(ctx->sw)` and returns the original error from
`ctx+16`. It does not free the 0x20-byte context on this path either. The
success path stores the context at platform-device `+0xc8` and the singleton
slot `0xffffff800a5631c8`, then returns zero. The remove callback is the
success-only stub at `0xffffff8008bd1a14..0x8bd1a18`.

The active candidate previously called `kfree(ctx)` on both registration
failure paths. Removed those two calls so the source follows the Image's
observed error behavior. The remaining registration order, handles, error
values, rollback call and success stores match the bounded listing. The
unreleased context on these rare failure paths is recorded as factory behavior,
not as a recommendation for new code. This closes only the probe's bounded
error-unwind slice; registration-core and full driver/compiler parity remain
separate. No build, test, device, boot, reboot, or flash operation was
performed.
