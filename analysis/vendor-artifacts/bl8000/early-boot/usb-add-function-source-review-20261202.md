# USB composite `usb_add_function()` source review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Image symbol `usb_add_function`: `0xffffff8008cd05fc..0xffffff8008cd08c4`; next symbol is `usb_remove_function` at the end address.
- Raw bounded listing: `usb-add-function-stock-disassembly-20261202.s`.
- Symbol references and helper targets: `usb-add-function-helper-symbols-20261202.txt`.
- Candidate: `drivers/usb/gadget/composite.c::usb_add_function()` and `usb_function_deactivate()`.
- Direct caller: `configfs_composite_bind()` at Image `0xffffff8008cd72bc`, already reviewed separately.

## Recovered ABI and control flow

ABI is `usb_add_function(config, function)`, with `x0=config`, `x1=function`. The Image requires non-NULL `function->set_alt` at `+0x70` and `function->disable` at `+0x80`; otherwise it returns initial `-EINVAL`. It stores `function->config` at `+0x38`, then appends the function's list node (`function+0xc0`) to `config->functions` (`config+0x50`). The ordinary list-debug validation helper is `0xffffff8008663b9c`.

If `function->bind_deactivated` (byte `function+0xe0`, bit 0) is set, the Image uses `cdev->lock` at `cdev+0x90` and the `deactivations` counter at `cdev+0x88`. A nonzero counter increments under lock. A zero counter drops the lock, calls `usb_gadget_deactivate(cdev->gadget)` at `0xffffff8008cdc0a4`, reacquires the lock, and increments only on success. A deactivation error returns through the error path; configfs bind's outer unwind then purges the inserted function.

When `function->bind` at `+0x50` is non-NULL, stock range-checks the target against a 13-entry CFI target table and indirect-calls it with `(config, function)`. The return value is preserved. Negative bind results remove the node and clear `function->config`; zero and positive results continue. The exact 13 target identities were recovered in the superseding section below and the companion target-list artifact; the #103 ACM bind callback has a separate bounded review.

The success tail sets the configuration speed-support bits when the corresponding descriptor pointer is present: FS `function+0x18` → config bit 2; HS `+0x20` → bit 1; SS `+0x28` → bit 0; SSP `+0x30` → bit 3. Existing speed bits are preserved. These offsets and actions agree with the source descriptor fields and `usb_add_function()` logic.

## Comparison and limits

Required callback checks, function/config links, list insertion, optional deactivation locking/count behavior, bind callback arguments/CFI gate, negative-return rollback, and speed-capability accumulation agree with active `composite.c`. The path is consistent with configfs moving the function back to its original list when this helper returns an error. No semantic mismatch was found in the bounded helper.

The helper's whole compiler/CFI target-table parity, all 13 bind callbacks, all transitive function bind paths, and factory configfs-vs-FASTMETA route attribution remain open. No build, test, boot, flash, or device operation was performed.

## Exact CFI bind target set recovered (2026-12-05)

The earlier open target-set note is superseded for the `usb_add_function()`
CFI guard. At Image VA `0xffffff8008cd06a4`, the helper forms CFI-table base
`0xffffff800925b0e8`, subtracts it from `function->bind` (`function+0x50`),
rotates right by two, and accepts only unsigned indices below 13 before the
indirect call at `0xffffff8008cd06c4`. The exact Image bytes at the 13
four-byte entries `0xffffff800925b0e8..0xffffff800925b118` are unconditional
AArch64 branches. Decoding those branch immediates and joining their exact
Image destinations against the factory KALLSYMS table resolves the entire
set: `acm_bind`, `usb_interface_id`, `gser_bind`, `f_midi_bind`, `audio_bind`,
`mtp_function_bind`, `fsg_bind`, `acc_function_bind_configfs`,
`ffs_func_bind`, `hidg_bind`, `rawbulk_function_bind`, `rndis_bind`, and
`usb_add_function`. Raw instruction words, target VAs/offsets and full names
are in `early-boot/usb-add-function-cfi-bind-targets-20261205.txt`.

Entry 0 at `0xffffff800925b0e8` branches directly to exact symbol start
`acm_bind` at `0xffffff8008121c04`, whose body is independently compared in
`acm-bind-source-review-20261202.md`. This closes the factory CFI allowlist
and proves `acm_bind` is an admitted target of the helper. The runtime route
and installed callback pointer for #103 remain subject to the separate
ConfigFS-vs-FASTMETA and exact final-FDT/runtime boundaries. No build, test,
boot, flash, or device operation was performed.
