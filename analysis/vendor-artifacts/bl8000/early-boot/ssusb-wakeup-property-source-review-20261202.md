# MTU3 wakeup-property parser review

## Evidence

- Factory `vendor-4.19.Image` SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; load base `0xffffff8008080000`.
- KALLSYMS function `ssusb_wakeup_of_property_parse`: `0xffffff8008ca4f20..0xffffff8008ca4ff4` (next function `ssusb_wakeup_set`). Exact bounded listing: `ssusb-wakeup-property-stock-disassembly-20261202.s`.
- Candidate source: primary reconstruction `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_host.c`, parser at `ssusb_wakeup_of_property_parse()`. The previous path named `linux-4.19.191-kernel6`, a separate historical tree, and was stale for the current audit. The parser body was checked in the primary tree; this path correction does not assert parity for the rest of either source tree.

## Recovered behavior

Calling convention is `x0=struct ssusb_mtk *`, `x1=struct device_node *`. The Image calls `of_find_property(dn, "wakeup-source", NULL)` and stores the boolean at `ssusb+0x14a`; this is `uwk_en`. If absent, it returns zero without parsing a syscon phandle. If present, it calls `of_parse_phandle_with_fixed_args(dn, "mediatek,syscon-wakeup", 2, 0, &args)`. A parse error is returned directly.

On success, `args.args[0]` and `[1]` are copied to `ssusb+0x158` (`uwk_reg_base`) and `ssusb+0x15c` (`uwk_vers`). It converts `args.np` at stack `sp+8` with `syscon_node_to_regmap`, then drops the node reference with `of_node_put`. The resulting pointer is stored at `ssusb+0x150` (`uwk`). It logs the register offset/version and returns `PTR_ERR_OR_ZERO(uwk)`. A regmap error is therefore propagated after the parsed node reference has been released.

The active source matches the observed call order, optional-property early return, fixed argument count/index, field values, node put, log, and error propagation. In `mtu3_probe`, this parser is called only after the peripheral-mode early return; the static factory-DT route is OTG, so the parser is reached on that tree if it binds. The available factory-DT capture and this binary flow do not establish the exact #103 FDT values or whether the parser ran in that attempt.

## Audit limits

This closes the parser's bounded source comparison. It does not establish wakeup-source presence, syscon phandle provider readiness, regmap success, or wakeup register activity for attempt #103. The syscon/regmap provider and wakeup-set register update are separate paths. Static only; no build, test, device, or flash operation.

## Authenticated factory FDT join — 2026-12-13

The authenticated base-plus-DTBO FDT
`../lk-main-dtb-overlay0-20261130.fdt` (SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`)
was queried directly for `/usb0@11201000`. Its property list has neither
`wakeup-source` nor `mediatek,syscon-wakeup`; its `dr_mode` is `otg`. Therefore
the Image-matched first property test stores false in `uwk_en` and returns
before parsing a syscon phandle or calling `syscon_node_to_regmap()` on this
authenticated stock FDT input. The separate `ssusb_wakeup_set()` path is also
gated by this false field in the source-level stock path. This closes only
the factory FDT-selected no-wakeup-property branch; it does not establish
runtime probe execution or the final post-LK FDT for another boot.
