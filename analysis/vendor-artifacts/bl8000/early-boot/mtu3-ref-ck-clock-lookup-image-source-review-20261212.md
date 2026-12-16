# MTU3 optional `ref_ck` lookup — factory Image/source review (2026-12-12)

## Scope and artifact identity

This continues the ordered pre-PHY resource path after mandatory `sys_ck`.
It closes the factory call-site and optional-get error semantics for
`ref_ck`, plus its authenticated FDT provider/index mapping. It does not
establish that the APMIXED provider bound or that its slot was populated during
any boot.

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Evidence reused without a new Ghidra query:
`mtu3-probe-stock-disassembly-20261202.s`,
`ssusb-otg-layout-provenance-image-export-20261211.txt`,
`devm-clk-get-optional-stock-20261201.s`, and decoded KALLSYMS mapping in
`mtu3-optional-clock-api-analysis-20261201.md`. SHA-256 values for the three
binary-oriented exports are respectively
`4b3a672eea3525963d7cd7e84e202e574dcee0af70dcc7b248dbad3c9f6cf1a9`,
`1ff32ea2887c97b1311f64a24d5bf3bd1b6a854ccae7d54faeecf8f5f56711b0`, and
`8e79e1ad9e55fed630045586bcb4ba245b658d6142e3be127c54b8ba0b075df1`.

## Factory Image branch

After the mandatory `sys_ck` call at `0xffffff8008ca2d4c`, the factory Image
calls `devm_clk_get_optional` at `0xffffff8008ca2d80`, with `dev` in `x0` and
the `"ref_ck"` string at VA `0xffffff800993d363` in `x1`. KALLSYMS maps the
callee to `0xffffff80086ae180`. The result is stored at `ssusb + 0x40`; the
error-pointer check at `0xffffff8008ca2d84` branches to common resource-error
path at `0xffffff8008ca2eb0`. The outer probe returns that error. On success,
the next ordered request is optional `mcu_ck`.

The saved wrapper instructions show `devm_clk_get_optional()` calling
`devm_clk_get()`/`clk_get()`, then converting exactly `ERR_PTR(-ENOENT)` to
NULL. Other error pointers, including `-EPROBE_DEFER`, are returned unchanged.
The direct caller performs `IS_ERR()` and propagates an error. This matches
active `drivers/clk/clk-devres.c` and `drivers/usb/mtu3/mtu3_plat.c`. Their
SHA-256 values are respectively
`63d7705c93c2e54144cc9036be5cd402bf4bf37748cd69a76050d79a956fedc1` and
`956944f0b1b1b9f8b65ac09a9becb38cf69ceba2dbaa69498ccfd200dfce3953`.

## Authenticated provider edge

The stock merged FDT at `/usb0@11201000` declares `ref_ck` with specifier
`<0x7a 0x0c>`. Phandle `0x7a` resolves to `apmixedsys_clk`, with one clock
cell; ID `0x0c` is decimal 12 and maps to the factory APMIXED table entry
`usbpll`. The exact FDT and table mapping is recorded in
`factory-usb-fdt-resource-closure-20261211.md`,
`mt6877-usb-mux-image-source-review-20261211.md`, and
`mt6877-clock-init-and-usb-supplier-audit-20261201.md`.

The shared `clk_get()` / OF-provider lookup previously reviewed against the
Image returns `-EPROBE_DEFER` when no registered provider matches the phandle.
The optional wrapper does **not** make that defer optional: only a true
`-ENOENT` becomes NULL. Thus `ref_ck` is another possible defer point before
MTU3 reaches either PHY lookup. Static provider-init ordering gives the clock
driver an earlier opportunity to register but does not prove probe success or
slot 12 population.

## Finding and limits

**Confirmed:** `ref_ck` follows `sys_ck` and precedes `mcu_ck`, `dma_ck`,
`host_ck`, and PHY acquisition. It resolves statically to APMIXED `usbpll`
ID 12. Plain lookup absence (`-ENOENT`) is tolerated as NULL by this optional
API; provider-not-ready defer and other errors propagate and abort this MTU3
probe attempt. The already reviewed platform path can preserve that defer for
retry.

**Not established:** whether the APMIXED provider was registered/bound or
whether ID 12 contained a non-NULL handle at probe time; whether `ref_ck`
deferred on any boot; or which later pre-PHY clock/PHY lookup first returned
an error. No #103 runtime log, pstore, build, test, config generation, device
operation, boot or flash evidence was used. No kernel source discrepancy or
edit was found.
