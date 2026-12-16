# FUSB304 orientation callback — factory Image/source comparison (2026-12-14)

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Saved raw listing `fusb304-stock-disassembly-20261203.s` SHA-256:
`c29b68d8e4ef35e7f35c2a14923a3c22c54386f3d9426fb7528a65acb200d008`.
Function `fusb304_switch_set` is KALLSYMS-identified at VA
`0xffffff80080fcfc8` (Image offset `0x7cfc8`); body ends at
`0xffffff80080fd068`.

## Factory behavior in the bounded callback

The callback obtains `struct fusb304 *` through the registered Type-C
switch's driver data, logs the orientation, and dispatches on the integer:

| Orientation | Factory object fields / calls | Result |
|---|---|---|
| `NONE` (0) | If `disable` at state `+0x30` is non-null, call `pinctrl_select_state(pinctrl at +0x10, disable)`. | Return 0. |
| `NORMAL` (1) | If `enable` at `+0x28` is non-null, select it; then, independently, if `sel_up` at `+0x18` is non-null, select it. | Return 0. |
| `REVERSE` (2) | If `enable` at `+0x28` is non-null, select it; then, independently, if `sel_down` at `+0x20` is non-null, select it. | Return 0. |
| Other values | No pinctrl selection. | Return 0. |

Each pinctrl call's return value is ignored. NORMAL/REVERSE enable selection
does not depend on the result of the enable call; the second optional state is
checked and selected next. NONE does not select enable or either direction.

## Active source comparison

Active source `sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/typec/switch/fusb304.c`, SHA-256
`24b80aae435f598cd151a49059cff488d2bdec700002b388d1cbc2e8faaac2a8`, has
the same enum switch and call order at lines 25–56. The field offsets match the
Image-backed state map in `fusb304-typec-bridge-source-review-20261203.md` and
the 2026-12-14 CFI/tail evidence. The registered callback pointer is separately
resolved to the CFI entry and this body in
`fusb304-cfi-target-image-evidence-20261214.md`.

No source discrepancy was found and no source edit was warranted. Scope is
this callback's four orientation-value branches and return behavior; it does
not establish pinctrl provider availability, selection-call success, callback
execution on a given boot, full Type-C class parity, or compiler output parity.
Static only; no build, test, config generation, device run, boot or flash.
