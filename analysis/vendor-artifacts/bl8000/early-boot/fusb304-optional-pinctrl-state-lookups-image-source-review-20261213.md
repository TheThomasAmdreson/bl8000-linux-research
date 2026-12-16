# FUSB304 optional pinctrl-state lookup branches — 2026-12-13

## Result

All four named pinctrl-state lookups in factory `fusb304_probe` are optional:
each lookup error is logged and the corresponding context pointer is cleared
to NULL, while probe continues. Successful lookups retain the returned state
and log success. Active `fusb304_pinctrl_init()` has the same names, order,
pointer slots, and error policy. After the lookups, both paths issue the
initial switch callback with `TYPEC_ORIENTATION_NONE`; the callback returns
zero. No discrepancy or source patch was found.

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Function: `fusb304_probe`, VA `0xffffff80080fcd38` (Image offset
  `0x7cd38`), ending at `0xffffff80080fcfa8` in the saved listing.
- Raw AArch64 listing: `fusb304-stock-disassembly-20261203.s`, SHA-256
  `c29b68d8e4ef35e7f35c2a14923a3c22c54386f3d9426fb7528a65acb200d008`.
- Active source:
  `sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/typec/switch/fusb304.c`,
  SHA-256 `24b80aae435f598cd151a49059cff488d2bdec700002b388d1cbc2e8faaac2a8`.

## Branch/source mapping

After successful `devm_pinctrl_get()`:

| Factory state slot | Factory lookup and error/success branch | Active source |
|---|---|---|
| `fusb+0x18` | `sel_up`, lookup at `0xffffff80080fce1c`; error logs, stores NULL at `0xffffff80080fce40`; success logs and retains pointer | `fusb304_pinctrl_init()`, `sel_up = pinctrl_lookup_state(...)`, `IS_ERR` → NULL |
| `fusb+0x20` | `sel_down`, lookup at `0xffffff80080fce5c`; error logs, stores NULL at `0xffffff80080fce84`; success retains pointer | `sel_down = pinctrl_lookup_state(...)`, same optional-error handling |
| `fusb+0x28` | `enable`, lookup at `0xffffff80080fce9c`; error logs, stores NULL at `0xffffff80080fcec8`; success retains pointer | `enable = pinctrl_lookup_state(...)`, same optional-error handling |
| `fusb+0x30` | `disable`, lookup at `0xffffff80080fcee0`; error logs, stores NULL at `0xffffff80080fcf0c`; success retains pointer | `disable = pinctrl_lookup_state(...)`, same optional-error handling |

The factory then loads the registered switch handle and calls the FUSB callback
with orientation 0 (`TYPEC_ORIENTATION_NONE`) at
`0xffffff80080fcf24..0xffffff80080fcf28`. Active source invokes
`fusb304_switch_set(fusb->sw, TYPEC_ORIENTATION_NONE)` after the lookups. Its
callback conditionally selects `disable` only when present and returns zero.
The factory probe likewise reaches the success return after this call.

## Limits

This establishes static optional-state/error semantics only. It does not
establish that any state exists in the runtime pinctrl provider, that the
initial selection succeeds, or that the FUSB304 probe is reached from the
final LK FDT. Provider internals, compiler parity and broader USB role closure
remain open. Static only; no config generation, build, test, device operation,
boot, or flash.
