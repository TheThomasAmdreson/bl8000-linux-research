# FUSB304 Type-C registration and pinctrl-get error unwind — 2026-12-13

## Result

The saved factory `fusb304_probe` listing and active source agree at the
bounded switch-registration and mandatory pinctrl-acquisition failure edges.
If the MTK switch registration fails, probe returns that error without calling
unregister on an unregistered handle. If `devm_pinctrl_get()` fails after a
successful switch registration, probe logs the error, unregisters the switch
handle, and returns the original pinctrl errno. The active source follows the
same order and return behavior. No patch was needed for this subpath.

## Evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory function: `fusb304_probe`, VA
  `0xffffff80080fcd38` (Image offset `0x7cd38`), ending at
  `0xffffff80080fcfa8` in the retained FUSB listing.
- Raw AArch64 listing: `fusb304-stock-disassembly-20261203.s`, SHA-256
  `c29b68d8e4ef35e7f35c2a14923a3c22c54386f3d9426fb7528a65acb200d008`.
- Active source:
  `sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/typec/switch/fusb304.c`,
  SHA-256 `24b80aae435f598cd151a49059cff488d2bdec700002b388d1cbc2e8faaac2a8`.
- The factory wrapper `mtk_typec_switch_register` at
  `0xffffff8008bd15c4` is now separately confirmed to normalize generic
  registration errors to `-EINVAL`; see
  `mtk-typec-switch-register-error-normalization-image-source-review-20261213.md`.

## Checked branches

1. `0xffffff80080fcd9c` calls the switch wrapper with the FUSB device and
   descriptor. The error-pointer check at `0xffffff80080fcda0..0xffffff80080fcda8`
   branches to the common error return without pinctrl initialization. The
   active source checks `IS_ERR(fusb->sw)` and returns `PTR_ERR(fusb->sw)`.
2. On switch success, the Image stores the handle at state `+8`, sets platform
   drvdata, then calls `devm_pinctrl_get()` at
   `0xffffff80080fcddc`. The error path at
   `0xffffff80080fcde4..0x80fcde10` logs, calls
   `mtk_typec_switch_unregister()` at `0xffffff8008bd16c0`, and joins the
   common error return. The active source performs `platform_set_drvdata`,
   calls `fusb304_pinctrl_init`, unregisters `fusb->sw` on nonzero return, and
   returns that `ret`.
3. Successful pinctrl acquisition continues through optional named-state
   lookups, calls the initial `fusb304_switch_set(...,
   TYPEC_ORIENTATION_NONE)` and reaches the success return. The callback
   currently returns zero on every branch, matching the factory probe's
   explicit zero return after this call.

## Limits

This compares the retained probe body and active source for these error and
success joins. It does not establish runtime probe success, the actual
`devm_pinctrl_get()` result, lower pinctrl/provider behavior, final LK FDT
reachability, the unexplained 0x20-byte FUSB allocation tail, or full FUSB304
driver/compiler parity. Static only; no config generation, build, test,
device operation, boot, or flash.
