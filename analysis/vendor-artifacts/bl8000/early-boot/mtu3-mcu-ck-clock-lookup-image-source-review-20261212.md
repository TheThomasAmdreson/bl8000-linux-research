# MTU3 optional `mcu_ck` lookup — factory Image/source review (2026-12-12)

## Scope and artifact identity

This continues the ordered pre-PHY MTU3 resource path after `ref_ck`. It checks
the Image call/branch, optional-get semantics, and whether the authenticated
factory FDT supplies a clock named `mcu_ck`. Static audit only; no runtime
provider/list state is inferred.

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Evidence: retained Image listing
`mtu3-probe-stock-disassembly-20261202.s` (SHA-256
`4b3a672eea3525963d7cd7e84e202e574dcee0af70dcc7b248dbad3c9f6cf1a9`),
saved optional-wrapper listing `devm-clk-get-optional-stock-20261201.s`
(SHA-256 `8e79e1ad9e55fed630045586bcb4ba245b658d6142e3be127c54b8ba0b075df1`),
and authenticated factory FDT resource review
`factory-usb-fdt-resource-closure-20261211.md` (SHA-256
`81bfa8bc4508901d9b05f53cae3a4473f338a0d9737e66430177c5f82360e8b6`). No
new Ghidra export was needed: the Image caller and exact argument sequence
were already retained.

## Factory Image branch and source comparison

At Image VA `0xffffff8008ca2d9c`, the factory `mtu3_probe` path calls
`devm_clk_get_optional` at `0xffffff80086ae180`. The caller's argument
construction resolves to the string `mcu_ck` at VA `0xffffff80098571c5`.
The result is stored at `ssusb + 0x48`; `cmn x0,#0xfff` followed by the
unsigned error-pointer branch at `0xffffff8008ca2da8` sends an error to the
common resource failure path `0xffffff8008ca2eb0`. The next request is
`dma_ck` at call site `0xffffff8008ca2db8`.

The saved wrapper calls the clock lookup and converts only `ERR_PTR(-ENOENT)`
to NULL. Other error pointers, including `-EPROBE_DEFER`, survive unchanged.
The active `drivers/clk/clk-devres.c` and `drivers/usb/mtu3/mtu3_plat.c`
implement the same optional handling and `IS_ERR`/`PTR_ERR` propagation at
this bounded scope. Their SHA-256 values are
`63d7705c93c2e54144cc9036be5cd402bf4bf37748cd69a76050d79a956fedc1` and
`956944f0b1b1b9f8b65ac09a9becb38cf69ceba2dbaa69498ccfd200dfce3953`.

## Factory FDT and finding

The authenticated merged factory FDT lists MTU3 clock names in order as
`sys_ck`, `ref_ck`, `dma_ck`, and `host_ck`; it has no `mcu_ck` name or
corresponding fifth clock specifier. In active generic OF clock lookup, no
matching named entry starts as `-ENOENT`; the optional wrapper converts that
specific result to NULL. Thus the factory static path expects the `mcu_ck`
field to be NULL and proceeds to `dma_ck` without a defer from this absent
optional resource.

**Confirmed:** Image call/address/argument, result offset and error branch;
optional API semantics; absence of `mcu_ck` from factory FDT; next request is
`dma_ck`. No mismatch with active source was found, so no kernel patch was
made.

**Not established:** runtime clock-provider list contents, whether any runtime
lookup returned a different error, or whether the factory FDT used on a
particular boot exactly matched this authenticated merged input. This review
does not identify the first runtime defer and does not use #103 pstore as a
static source gate.
