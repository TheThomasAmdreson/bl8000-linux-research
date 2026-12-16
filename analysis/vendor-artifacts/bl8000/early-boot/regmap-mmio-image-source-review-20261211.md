# Syscon `regmap_init_mmio()` Image/source review

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/base/regmap/regmap-mmio.c`.

## Evidence

| Function | Factory Image VA | Saved export | SHA-256 |
|---|---:|---|---|
| `__regmap_init_mmio_clk` (the `regmap_init_mmio()` path) | `0xffffff80088afdec` | `regmap-init-mmio-image-export-20261211.txt` | `12b9f7755bf1fd4ea95b1fc5f9f3ecfb4063134095d983be0df1071d1f7bad2b` |
| `regmap_mmio_gen_context` (unnamed/inlined helper) | `0xffffff80088afe50` | `regmap-mmio-gen-context-image-export-20261211.txt` | `2d0d091ab129a64641e225ef6ddbaa595b491692f980db6cb6b8b7d946fdcf1a` |

The syscon caller and captured stock config/DT evidence are summarized in
`syscon-node-regmap-image-source-review-20261211.md`. The saved live DT's
TOPCKGEN syscon has base `0x10000000`, size `0x1000`, and no endian or
`reg-io-width` override; the IFRAO syscon similarly has no override. This is
not proof that #103 received byte-identical FDT contents.

## Bounded control-flow comparison

The Image wrapper invokes the context helper at `0xffffff80088afe50`, returns
the error pointer unchanged via `ERR_CAST`, and otherwise calls the generic
`__regmap_init` at `0xffffff80088a6e18`. The latter allocation/registration
body is covered by `regmap-core-init-image-source-review-20261211.md`. The
selected 32-bit little-endian callback bodies are also closed there via the
factory callback table and CFI targets; the syscon-specific regmap read/write
operation chain is covered in `regmap-operation-path-image-source-review-20261211.md`.

The captured `regmap_mmio_gen_context()` body follows active source lines
223-331: validate supported register widths and zero padding, compute the
minimum stride from value width, reject undersized stride, allocate and clear
the context, save MMIO base/value byte count, select endian-specific read/write
callbacks, and optionally acquire/prepare a clock. With `clk_id == NULL`, it
returns the context without clock operations. The syscon caller passes NULL.
For a 32-bit/4-byte syscon config on this little-endian ARM64 build, source
selects `regmap_mmio_read32le` and `regmap_mmio_write32le`. The MMIO bus has
`fast_io = true` and default little-endian value format.

The active syscon source derives `reg_bits=32`, `val_bits=width*8`,
`reg_stride=width` from DT, with default width 4; those values satisfy the
MMIO helper's checks. However, that outcome is only established for the saved
DT evidence, not the unknown exact #103 final FDT. Exporter pseudocode and
instruction bounds support the control-flow comparison; no source-to-binary
claim is made here for endian helper internals; the callback body comparison
is in the companion core report.

## Remaining work

- Retain exact #103 FDT/provider success and USB/MTU3 runtime attribution as
  open evidence questions.
- Other bus/cache/range regmap branches remain outside this syscon-specific
  bounded review.

This is static analysis only. No kernel source/config changes, build, test,
config generation, phone operation, or flash was performed.
