# MTU3 `vusb33` lookup and #103 runtime evidence

## Inputs and identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- #103 flashed boot image SHA-256, recorded at `diagnostics/usb103-success-20261126.md`: `ec21899ae9b148ab6a5f365d941ba94d8353db0f90f1f43354d12a419696e4bb`.
- Unfiltered #103 serial capture SHA-256: `8b9edae2593c92daedbc5d1ba2d172f39f3e9a08dce54ff6bd08d46f1f7579eb`.
- The existing stock live DT capture contains no `vusb33-supply` property. It is a separate capture, not cryptographically tied to #103.

## Reconstructed driver contract

In the factory Image, inlined `mtu3_probe` calls `devm_regulator_get` at VA
`0xffffff8008ca2d00` with `(dev, "vusb33")`; exact KALLSYMS resolves the
callee to `0xffffff80086f7dc8`. The acquired handle is stored at controller
offset `+0x30`. The same probe calls `regulator_enable` at VA
`0xffffff8008ca2ee0` (callee `0xffffff80086ef8ac`) before the clock/PHY
sequence. A nonzero result branches to the error path. This matches
`get_ssusb_rscs()` and `ssusb_rscs_init()` in the active 4.19.191 tree: a real
regulator-enable error aborts probe and unwinds resources; the ordinary
successful path does not test or force output voltage.

The regulator core's `have_full_constraints()` returns true if either the
board declared full constraints or `of_have_populated_dt()` is true. In this
tree `of_have_populated_dt()` is `of_root != NULL`. With a populated DT, a
normal regulator lookup that has no matching supply returns the dummy
regulator and logs `supply vusb33 not found, using dummy regulator`; regulator
core documentation explicitly says this assumes the physical supply is
present and enabled. The dummy regulator is initialized by
`regulator_init()` at `core_initcall`, well before the device-level MTU3
driver-init callback. Thus this missing property does not, by itself, require
a regulator-provider defer.

## Direct #103 runtime corroboration

The #103 unfiltered capture reports at uptime `0.706049`:

```text
mtu3 11201000.usb0: 11201000.usb0 supply vusb33 not found, using dummy regulator
```

Then at `0.712474` T-PHY emits its PHY register line; MTU3 reports controller
version/FIFO/IRQ setup; and `probe of 11201000.usb0 returned 1` appears at
`0.738400`. The same boot later raises gadget D+ at `1.810858`, and the host
configures the gadget at high speed at `2.201799`. This is direct evidence
that, in #103, the absent Linux `vusb33` mapping did not prevent MTU3 probe or
USB ACM enumeration. It is not evidence that Linux toggled a physical 3.3-V
rail: the regulator-core dummy path assumes it is already present/enabled.
The separate bootloader VUSB33 status dumps are not needed for this conclusion.

The same log brackets these messages inside `deferred_probe_initcall` (entry
`0.705314`, return `0.739151`). It confirms the successful MTU3 probe occurred
during the deferred-probe sweep, but does not log the earlier defer errno or
identify its supplier/cause. Do not attribute that delay to `vusb33`: the dummy
lookup succeeded and the probe continued.

The #103 attempt used an independent reconstructed kernel and enabled a
force-VBUS patch; it is a runtime behavior anchor, not binary/source identity
proof for the current source tree or factory Image. Its watchdog was disabled,
and the later reset cause remains unproven as documented in
`diagnostics/usb103-success-20261126.md`.

## Audit conclusion and limits

This closes the `vusb33` missing-supply failure concern for the recorded #103
USB startup and matches the generic 4.19 regulator semantics represented by
the current reconstruction. It does not establish the #103 final FDT bytes,
the LK-maintained physical rail state, exact factory `regulator_enable()`
instruction parity, or the remainder of MTU3/provider source parity. The
factory Image remains authoritative for those binary details.

No build, test, boot, flash, or device operation was performed during this
review.

## `vbus` supply follow-up (2026-12-11)

The authenticated factory base-plus-DTBO FDT also has no `vbus-supply` on
`/usb0@11201000` (`fdtget -p` property census; FDT SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`). The
Image's inlined `mtu3_probe` obtains `devm_regulator_get(dev, "vbus")`, stores
the handle in the OTG object, and the exact `ssusb_set_vbus` entry
`0xffffff8008cac980` takes `(otg_switch_mtk *otg_sx, int is_on)`. The helper
returns success for a NULL handle; for a non-NULL handle it calls
`regulator_enable()` on `is_on`, returns that error if any, and ignores the
`regulator_disable()` return on the off path. This matches the active
`mtu3_plat.c` / `mtu3_dr.c` source at the reviewed bounded scope.

The unfiltered #103 serial capture SHA-256
`8ee49dd4ed0a62f6cc59c41db2a2fb3798a766f477f7a0dc644170dd844eeeb7`
directly records, during `deferred_probe_initcall`, `supply vbus not found,
using dummy regulator` at uptime `0.707943`, followed by the MTU3 OTG route,
T-PHY initialization, controller setup, and later successful ACM enumeration.
Thus the missing mapping itself did not defer or abort that #103 probe. The
dummy lookup does not prove that Linux physically switched VBUS; do not infer
host-mode VBUS operation from device-mode ACM success. The exact #103 final FDT
and physical rail state remain unproven.

Exact VBUS-helper listing is retained in `ssusb-vbus-state.s` (SHA-256
`c6a3ac2dfa0406e4c78c34a3195436190318fb2ba99a3fe212f2fb48a7985dc5`). It
confirms the `regulator_enable` call target `0xffffff80086ef8ac` and
`regulator_disable` target `0xffffff80086efa90` under the stock helper at
`0xffffff8008cac980`; the helper ABI and branch summary above are derived from
those instructions and the exact KALLSYMS identity.
