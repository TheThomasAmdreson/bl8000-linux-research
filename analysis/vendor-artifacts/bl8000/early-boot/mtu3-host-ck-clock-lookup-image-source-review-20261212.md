# MTU3 optional `host_ck` lookup — factory Image/source review (2026-12-12)

## Scope and artifact identity

This checks the final MTU3 clock request before PHY acquisition. It reviews
the retained factory Image caller, optional-get semantics, active source and
the authenticated factory FDT supplier edge. Static only.

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Caller listing `mtu3-probe-stock-disassembly-20261202.s` SHA-256:
`4b3a672eea3525963d7cd7e84e202e574dcee0af70dcc7b248dbad3c9f6cf1a9`.
Optional wrapper listing `devm-clk-get-optional-stock-20261201.s` SHA-256:
`8e79e1ad9e55fed630045586bcb4ba245b658d6142e3be127c54b8ba0b075df1`.

## Image call and source semantics

At Image VA `0xffffff8008ca2dd4`, `mtu3_probe` calls
`devm_clk_get_optional` at `0xffffff80086ae180` with the "host_ck" name
(string VA `0xffffff800974b1a6`). The result is stored at `ssusb+0x58`. The
error-pointer check at `0xffffff8008ca2de0` branches to common probe failure
at `0xffffff8008ca2eb0`. On success or NULL, the function proceeds to count
the `phys` property at `0xffffff8008ca2df8`.

The saved wrapper converts only `ERR_PTR(-ENOENT)` into NULL; it preserves
`-EPROBE_DEFER` and other errors. The active
`drivers/clk/clk-devres.c` and `drivers/usb/mtu3/mtu3_plat.c` behavior matches
at bounded scope. Their SHA-256 values are
`63d7705c93c2e54144cc9036be5cd402bf4bf37748cd69a76050d79a956fedc1` and
`956944f0b1b1b9f8b65ac09a9becb38cf69ceba2dbaa69498ccfd200dfce3953`.

## Factory FDT provider edge

The MTU3 clock list gives `host_ck` specifier `<0x45 0x33>`. Phandle `0x45`
resolves to `infracfg_ao_clk`, with one clock cell. ID `0x33` (51) maps to
factory table entry `ifrao_ssusb_xhci`. The lookup is optional only for a
missing named entry (`-ENOENT`); a known provider that is not registered at
lookup time can still produce `-EPROBE_DEFER` and abort this attempt.

**Confirmed:** factory Image order/argument/field/error branch; active source
semantics; factory FDT consumer-to-provider/index mapping. No discrepancy or
source edit was found.

**Not established:** runtime IFRAO binding/slot state, whether this lookup
deferred on any boot, or exact final LK FDT identity. This report does not
attribute the first runtime defer.
