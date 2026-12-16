# MTU3 OTG `vbus` normal regulator request — factory Image/source review

## Artifact identity and scope

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Saved `mtu3_probe` raw listing SHA-256: `f993ea37dc75de5623361ac4fb948022a6acc7f039c2eea7e15b1dc6b43df07d`.
- Authenticated merged base+DTBO FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.
- Active `mtu3_plat.c` SHA-256: `956944f0b1b1b9f8b65ac09a9becb38cf69ceba2dbaa69498ccfd200dfce3953`.
- Active regulator core/devres hashes: `core.c` `8e8af5930c48de6389c1f9cdaf5645192888b6554f9d6bf31d7fa4ffff4e0c72`; `devres.c` `fe84e6fc72d2915c962593ea706b1d212941608ceb727031f679c6fa13468556`.

This checks one concrete MTU3 resource edge after the PHY loop: the ordinary
`vbus` regulator request. It does not infer a provider's runtime registration
or resolve the earlier clock/PHY defer candidates.

## Factory Image call and selected source branch

At `mtu3_probe` VA `0xffffff8008ca33a4` (Image offset `0x00c233a4`), the Image
sets `x0` to the MTU3 device and `x1` to the string `"vbus"` (Image offset
`0x01717f70`), then calls `devm_regulator_get` at
`0xffffff80086f7dc8`. The call follows the host-capable-mode setup; the
authenticated USB node has `dr_mode="otg"`, so it is on the path that
acquires `vbus`. The FDT has no `vbus-supply` property.

The saved read-only Ghidra export
`mtu3-vusb33-regulator-chain-ghidra-readonly-export-20261212.txt` covers the
shared callee chain. `devm_regulator_get` passes `NORMAL_GET` to
`_regulator_get()` at `0xffffff80086ee824`, which calls
`regulator_dev_lookup()` at `0xffffff80086eead0`. The Image's lookup order is
DT supply lookup, registered device/supply map, then regulator-name lookup;
an unresolved DT phandle returns `-EPROBE_DEFER`, while exhausted lookup
returns `-ENODEV`. `_regulator_get()` propagates errors other than
`-ENODEV`. With full constraints and `NORMAL_GET`, its `-ENODEV` branch selects
`dummy_regulator_rdev`.

## Active-source comparison

The active call is `devm_regulator_get(&pdev->dev, "vbus")` in
`drivers/usb/mtu3/mtu3_plat.c:443–448`. `drivers/regulator/devres.c` selects
`NORMAL_GET`; `drivers/regulator/core.c` has the same DT → map → name lookup
order and the same distinction between `-ENODEV` dummy fallback and direct
propagation of other errors. No source discrepancy or patch was found.

For the captured populated-DT input, the absent `vbus-supply` alone does not
identify a deferred provider. The fallback conclusion is conditional on the
lookup reaching `-ENODEV` and the dummy regulator being available; the Image
has a level-1 regulator/dummy initialization path documented in
`mtu3-vusb33-regulator-dummy-image-source-review-20261212.md`, but its
runtime registration result is not established. The direct factory call graph
for supply-alias registration is now mapped: the bulk registration route is
through `mfd_add_device`, which does not establish an alias for the
OF-created root-level MTU3 node. The captured-input non-DT regulator map/name
fallback was then checked for static `vbus` names/references; see
`mtu3-vbus-map-name-fallback-image-fdt-review-20261213.md`. Runtime map state,
indirect/dynamically constructed alias registration, and successful dummy
registration remain unproven. Therefore this review does not claim that the
actual `vbus` lookup returned a dummy or succeeded on a boot. Direct alias
callers and limits are in
`regulator-vbus-supply-alias-image-source-review-20261213.md`.

## Conclusion and remaining evidence

Confirmed at bounded static scope: for the captured OTG FDT, factory probe
requests `vbus` using normal-get semantics at the recorded point in the
resource sequence, and active source matches. A missing FDT supply property
by itself is not evidence that this request returned `-EPROBE_DEFER`.

The captured base+DTBO inputs show no direct `vbus` provider-name or
consumer-map reference and the direct alias caller path is bounded. Remaining
evidence is for indirect/dynamically constructed maps/aliases, successful
dummy-regulator registration, and the final runtime FDT/provider state.
No build, test, config generation, device action, boot, or flash was performed.
