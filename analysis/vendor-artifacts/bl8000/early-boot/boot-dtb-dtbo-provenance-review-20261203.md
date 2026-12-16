# Factory boot DTB and DTBO provenance cross-check

Date: 2026-12-03  
Scope: offline artifact validation only; does not identify the exact FDT passed to #103 Linux.

## Official factory package linkage

The local firmware archive `BL8000_S1_20240108V10.zip` contains `boot.img` and
`dtbo.img`. Extracted factory `boot.img` has Android boot header v2, page size
2048, a DTB table of 189,717 bytes, and one entry at offset 64 of 189,653 bytes.
Its kernel member is gzip; decompression yields 32,860,160 bytes with SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`, exactly
the authoritative factory `vendor-4.19.Image` hash. The extracted boot base
FDT entry SHA-256 is `f98edb3ae5b5d973550e7736da13ade7b8dbbaa841d84e51dbd89c49f3b85882`;
it exactly matches the previously saved LK main-DTB artifact
`lk-main-dtb-embedded-20261130.fdt`.

The official firmware `dtbo.img` has one DTBO entry (DT table size 51,924,
entry size 51,860 at offset 64). Its extracted entry SHA-256
`046273401cb1e9b3fc7a824dd154149bdfda290ad359f198b1cf8c1da2ffb26c` exactly
matches the extracted entry in `backups/firmware/dtbo_a.img`. Applying that
overlay to the official boot base FDT with `fdtoverlay` produces SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`, exactly
the previously saved `lk-main-dtb-overlay0-20261130.fdt`. This validates the
provenance of both saved offline LK DTB artifacts against the official package
and the A-slot DTBO payload entry.

The merged stock tree's `/kp@10010000` is enabled and receives the KPD
keymap/power/reset properties from this DTBO overlay. The separate stock
runtime `input-devices.txt` capability record therefore has the expected
keypad node context. Independently, exact kernel Image code sets KEY_PROG1/2
bits unconditionally in KPD probe, as recorded in
`early-boot/extcon-update-role-source-review-20261203.md`.

## Retained #103 rebuild candidate

The preserved post-run #103 rebuild's packaged base FDT is
`build/independent-kernel103-force-vbus/dtb-usb2-only.fdt`, SHA-256
`356fddc0fad696845234905d74e5858b247eb1209282598f56b19d2b7f463272`. Its
`/kp@10010000` node has the compatible, register, IRQ, clock and boot-mode
properties but no keypad keymap/power/reset fields. Applying the same extracted
factory DTBO entry produces the candidate
`lk-kernel103-base-plus-factory-dtbo0-candidate-20261203.fdt`, SHA-256
`f2b49f548f5e9bc904424f0378d08cd54cee071f5fd80e0079468d321d3eaeb1`. Its KPD
node receives the same overlay properties; its USB node retains the #103
USB2/force-VBUS customizations. This is a reproducible *candidate merge*, not
the exact #103 final handoff FDT.

## Limits

The boot image actually flashed in #103 is recorded as SHA-256
`ec21899ae9b148ab6a5f365d941ba94d8353db0f90f1f43354d12a419696e4bb`; the
retained post-run rebuild is SHA-256
`03407382e578d566057f8fb30cbc6de78591ff1e429dae8a21a24e78c44f2a6c`. The
rebuilt DTB/config are not cryptographically attributable to the flashed
image. No same-run LK register/FDT dump exists. LK's later reserved-memory,
`/chosen`, and other fixups are absent from the candidate merge. Thus this
cross-check proves the official stock boot-base/DTBO relationship and supplies
a bounded #103 candidate, but does not prove LK selected that route, the DTBO
entry, or this exact base on #103, nor the final FDT pointer/content sent in
Linux `x0`.

### Workspace artifact-identity census (2026-12-03)

After the laptop restart, a read-only SHA-256 census covered all 285 workspace
files with suffix `.img`, `.bin`, `.fdt`, or `.dtb`. None matched the
recorded flashed #103 image digest
`ec21899ae9b148ab6a5f365d941ba94d8353db0f90f1f43354d12a419696e4bb`. The
named `build/independent-kernel103-force-vbus/boot/bl8000-independent-usb103-force-vbus.img`
is the retained rebuild and matches `03407382…`, not the flashed digest. This
bounded census rules out an exact copy among those artifact types currently in
the workspace; it does not cover extensionless files, external backups, or
recover the LK handoff FDT. The runtime provider-defer cause therefore remains
open.

No source code, kernel image, device state, or partition was modified. No
build, boot, test, or flash operation was run.

### Compressed #103 source-snapshot artifact check (2026-12-05)

The external workspace snapshot
`/home/Twin/phone/blackview/independent-kernel103-source.tar.zst` (SHA-256
`8dc437e912b1b2036307e84bb12f838125ad24c10e8593bbfc0a643f823350f7`) was
listed without extraction. Its complete `.img/.fdt/.dtb/.dtbo/.bin` inventory
contains only:

- `build/independent-kernel103-force-vbus/boot/bl8000-independent-usb103-force-vbus.img`,
  whose streamed SHA-256 is `03407382e578d566057f8fb30cbc6de78591ff1e429dae8a21a24e78c44f2a6c`;
- `build/independent-kernel103-force-vbus/dtb-usb2-only.fdt`, whose streamed
  SHA-256 is `356fddc0fad696845234905d74e5858b247eb1209282598f56b19d2b7f463272`.

Neither is the flashed #103 image SHA `ec21899ae9b148ab6a5f365d941ba94d8353db0f90f1f43354d12a419696e4bb`.
This closes the compressed snapshot as a possible source of a second exact
boot image or final DTB artifact; it does not rule out extensionless files,
external backups, or runtime LK/FDT records. The exact #103 handoff FDT
pointer/bytes remain unavailable. Read-only archive listing/stream hashing;
no extraction, build, boot, test, device or flash operation.
