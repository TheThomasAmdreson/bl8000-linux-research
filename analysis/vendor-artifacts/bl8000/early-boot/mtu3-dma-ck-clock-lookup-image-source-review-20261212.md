# MTU3 optional `dma_ck` lookup — factory Image/source review (2026-12-12)

## Scope and artifact identity

This checks the next factory MTU3 clock request after optional `mcu_ck` and
before `host_ck`/PHY acquisition. It is a static Image/source/FDT review only.

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Retained caller listing `mtu3-probe-stock-disassembly-20261202.s` SHA-256:
`4b3a672eea3525963d7cd7e84e202e574dcee0af70dcc7b248dbad3c9f6cf1a9`.
Optional wrapper listing `devm-clk-get-optional-stock-20261201.s` SHA-256:
`8e79e1ad9e55fed630045586bcb4ba245b658d6142e3be127c54b8ba0b075df1`.
The authenticated factory FDT clock mapping is recorded in
`factory-usb-fdt-resource-closure-20261211.md`.

## Image call and source semantics

At Image VA `0xffffff8008ca2db8`, `mtu3_probe` calls
`devm_clk_get_optional` at `0xffffff80086ae180` with `"dma_ck"` as its name.
The returned pointer is stored at `ssusb+0x50`; the error-pointer check at
`0xffffff8008ca2dbc` branches to common probe failure at
`0xffffff8008ca2eb0`. Successful or NULL lookup proceeds to the next optional
clock, `host_ck`, at `0xffffff8008ca2dd4`.

The retained wrapper converts only `ERR_PTR(-ENOENT)` into NULL and preserves
`-EPROBE_DEFER` and other errors. Active `drivers/clk/clk-devres.c` and
`drivers/usb/mtu3/mtu3_plat.c` have matching behavior at this bounded scope;
their SHA-256 values are
`63d7705c93c2e54144cc9036be5cd402bf4bf37748cd69a76050d79a956fedc1` and
`956944f0b1b1b9f8b65ac09a9becb38cf69ceba2dbaa69498ccfd200dfce3953`.

## Factory FDT provider edge

The authenticated merged FDT specifies `dma_ck` as `<0x45 0x2d>` in the
MTU3 clock list. Phandle `0x45` resolves to `infracfg_ao_clk` with one clock
cell; ID `0x2d` (45) maps to factory table entry `ifrao_apdma`. This proves
the static consumer-to-provider/index mapping, not provider binding or a
non-NULL clock slot at runtime.

**Confirmed:** ordered call, argument, storage offset and error branch in the
factory Image; matching optional/error behavior in active source; FDT mapping
to IFRAO ID 45. No discrepancy or source edit was found.

**Not established:** IFRAO provider bind/slot state, a runtime result or defer,
and exact final LK FDT identity on any individual boot. No runtime pstore
claim is used here.
