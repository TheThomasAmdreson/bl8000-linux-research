# MTU3 `vusb33` regulator lookup — factory Image/source review (2026-12-12)

## Scope and artifact identity

This closes one pre-PHY edge in the static MTU3 probe path: whether the
factory `devm_regulator_get(dev, "vusb33")` lookup can return
`-EPROBE_DEFER` solely because the authenticated stock FDT has no
`vusb33-supply`. It does not claim that a real regulator exists or that the
dummy provider bound successfully at runtime.

Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`,
SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Ghidra export:
`mtu3-vusb33-regulator-chain-ghidra-readonly-export-20261212.txt`.
Authenticated merged stock FDT SHA-256:
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.
Factory config SHA-256:
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.

## Image observations

- `mtu3_probe` calls `devm_regulator_get` at VA
  `0xffffff8008ca2d00` (Image offset `0x00ca2d00`); the callee is
  `0xffffff80086f7dc8` (`devm_regulator_get`, offset `0x00677dc8`). The
  argument setup in the saved MTU3 listing selects the `vusb33` string.
- `devm_regulator_get` calls `_regulator_get` at
  `0xffffff80086f7e10`, passing get type zero (`NORMAL_GET`), and only frees
  the devres allocation if the returned pointer is an error.
- `_regulator_get` at `0xffffff80086ee824` calls
  `regulator_dev_lookup` at `0xffffff80086ee898` (callee
  `0xffffff80086eead0`). Its error branch distinguishes `-ENODEV` from other
  errors. For `-ENODEV`, it tests the full-constraints state; when set and
  get type is zero, the branch selects the global `dummy_regulator_rdev`.
  Other lookup errors, including a provider-not-yet-registered defer, return
  directly and do not enter that dummy fallback.
- `regulator_dev_lookup` builds the DT supply lookup path and then tries the
  regulator map/name fallback before returning `-ENODEV` when no match is
  present. The relevant bounded body and direct call references are preserved
  in the Ghidra export.
- The authenticated stock FDT report records `vusb33-supply` absent on
  `/usb0@11201000`. The factory config has `CONFIG_REGULATOR=y` and
  `CONFIG_OF=y`.

## Active-source comparison

The active tree's `drivers/regulator/devres.c` maps `devm_regulator_get()` to
`_devm_regulator_get(..., NORMAL_GET)`, which adds the devres item only on
success and frees it on error. In `drivers/regulator/core.c`,
`regulator_dev_lookup()` performs DT, map and name lookup, then returns
`-ENODEV`; `_regulator_get()` returns errors other than `-ENODEV` unchanged,
and for `NORMAL_GET` with full constraints selects
`dummy_regulator_rdev`. `have_full_constraints()` accepts a populated OF tree
(`of_root != NULL`), so the factory init ordering (OF population before the
built-in level-6 USB drivers) makes that condition the expected static branch
for this lookup. This is branch/source parity, not observation of execution.

Source hashes: `core.c`
`8e8af5930c48de6389c1f9cdaf5645192888b6554f9d6bf31d7fa4ffff4e0c72`;
`devres.c`
`fe84e6fc72d2915c962593ea706b1d212941608ceb727031f679c6fa13468556`.
No source discrepancy was found; no source edit was made.

## Result and limits

**Confirmed at bounded static scope:** absent `vusb33-supply` by itself does
not imply an MTU3 probe defer in the factory normal-get path. The Image/source
branch routes a plain `-ENODEV` to the dummy-regulator fallback once full
constraints apply. This removes the missing FDT supply property as a sufficient
explanation for a defer; the earlier clock acquisitions remain to be checked
as possible resource-level defer points.

## Factory regulator core-initcall and dummy-probe path

The saved initcall table maps descriptor VA `0xffffff8009d380f0` (Image
offset `0x01cb80f0`, level 1) to callback slot
`0xffffff8009271fd8`. Read-only Ghidra inspection confirms the callback slot
is an unconditional branch to `0xffffff8009c5b9c0`; the descriptor's stored
pointer bytes are `d8 1f 27 09 80 ff ff ff`. The body at `0xffffff8009c5b9c0`
calls the regulator class registration helper, then
`regulator_dummy_init()` at `0xffffff8009c5ba5c`, and returns the saved class
registration result. Factory config has `CONFIG_DEBUG_FS` disabled, which
accounts for the absence of the conditional debugfs calls present in source.
This body therefore matches active `drivers/regulator/core.c`'s
`regulator_init()` sequence at the reviewed scope.

`regulator_dummy_init()` in the Image allocates platform device `reg-dummy`,
adds it, then calls `__platform_driver_register()` with the dummy driver's
object at `0xffffff8009e18790`. The object's first pointer is the callback
thunk at `0xffffff800926f4ac`; that thunk branches to executable code at
`0xffffff80086f7354`. The bounded raw instruction range shows that probe code
calls `regulator_register()` at `0xffffff80086f7398`, stores its returned
pointer at the `dummy_regulator_rdev` global (`0xffffff800a1850c8`), and has an
error branch that logs and returns the error. This corresponds to active
`drivers/regulator/dummy.c`'s `dummy_regulator_probe()` and
`regulator_dummy_init()`.

The Ghidra database has no FunctionManager body for the CFI entry or probe
entry, so callback/probe evidence is the exact instruction/data listing, not
decompiler pseudocode or a claimed complete CFG. The read-only exports are
`regulator-core-initcall-body-ghidra-export-20261212.txt`,
`regulator-core-initcall-address-details-20261212.txt`,
`regulator-dummy-driver-callback-addresses-20261212.txt`, and
`dummy-regulator-probe-ghidra-range-20261212.txt`. `dummy.c` SHA-256 is
`c112ca05821d980fcb29e33ba08fcbe094c650d29ac57e9259b1b8a2fa8221d2`.

**Still unknown:** whether platform-device/driver registration and the probe
actually succeeded on a particular boot, or whether `regulator_register()`
returned an error; subsequent clock and PHY provider availability; final LK
runtime FDT fixups; and the first actual `-EPROBE_DEFER` on any run. The
factory initcall order places this level-1 callback before OF population
(level 3s) and built-in level-6 USB drivers.

The prior Ghidra export called `regulator_init` at `0xffffff8008b53d54` was a
misleading manual label: it loops over regulator records and calls
`_regulator_get`; it is not the core-initcall callback. The correct CFI
descriptor/callback path is now resolved above.

No pstore, attempt-103 runtime event, build, test, config generation, device
operation, boot or flash evidence was used.
