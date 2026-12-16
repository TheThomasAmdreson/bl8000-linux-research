# PI3USB30532 driver applicability to the BL8000 factory Image — 2026-12-13

## Result

PI3USB30532 source parity is not part of the compiled factory Image path
identified here. The captured stock-device kernel config explicitly has
`CONFIG_TYPEC_MUX_PI3USB30532` unset. Independently, the authenticated factory
Image's decoded 168,096-entry KALLSYMS table has no `pi3usb30532` symbol, and
the Image byte search has no `pi3usb` string (including the expected OF
compatible). These findings support treating the donor PI3USB30532 driver as
out of scope for source reconstruction of this Image, rather than as an open
boot-critical parity requirement.

The saved LK main-DTB and overlay inputs also contain no `pi3usb` string. They
are inputs, not proof of the final merged FDT passed to Linux.

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS census:
  `analysis/vendor-artifacts/bl8000/early-boot/pi3usb30532-kallsyms-census-20261213.txt`,
  SHA-256 `1026d63bbe8d5b4b48ec983e7760c5f1cf5948562344850852c2902d976d09fd`.
  The decoder validated the expected symbol count and marker offsets; a
  targeted `rg` search of its output found no `pi3usb` name. The decoder also
  prints its built-in PWM subset, unrelated to this search.
- Captured stock config:
  `diagnostics/android-stock-boot-20261130/kernel-config.txt`, SHA-256
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`, line
  4109: `# CONFIG_TYPEC_MUX_PI3USB30532 is not set`. Its adjacent
  `identity.txt` reports the BL8000 Android 13 build and Linux
  `4.19.191+ #1 ... Jan 8 2024` stock banner.
- LK embedded main FDT SHA-256
  `f98edb3ae5b5d973550e7736da13ade7b8dbbaa841d84e51dbd89c49f3b85882`,
  overlay 0 SHA-256
  `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`, and
  extracted DTBO entry SHA-256
  `046273401cb1e9b3fc7a824dd154149bdfda290ad359f198b1cf8c1da2ffb26c`.
  Read-only byte searches in these three saved inputs found no `pi3usb` text.
- Active donor-source file SHA-256:
  `eeeee510f931b3053ce718826afdb8925a5036ae5655fddd97a3c57b651a0579` for
  `sources/linux-4.19.191-stock-reconstruction/drivers/usb/typec/mux/pi3usb30532.c`.

## Limits

The live stock config capture is not cryptographically bound to this Image.
The Image's own missing symbols/string provide the direct compiled-path
evidence; the config is corroboration. The saved LK FDTs are not the final
runtime merged FDT, so their absence of a node name does not prove final-FDT
absence. This review only removes PI3USB30532 from the factory Image's
compiled-driver parity scope; it does not close the broader USB role/provider
row or establish runtime Type-C wiring. Static only; no config generation,
build, test, device operation, boot, or flash.
