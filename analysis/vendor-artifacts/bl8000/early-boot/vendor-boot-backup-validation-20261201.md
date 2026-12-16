# Validation of saved `vendor_boot` partition images

Date: 2026-12-01

The two files named as vendor boot partition backups were checked before using
them to resolve LK's vendor boot parser path:

| Path | Length | SHA-256 | Byte content |
|---|---:|---|---|
| `backups/boot/vendor_boot_a.img` | 67,108,864 (`0x4000000`) | `3b6a07d0d404fab4e23b6d34bc6696a6a312dd92821332385e5af7c01c421351` | All 67,108,864 bytes are `0x00`. |
| `backups/boot/vendor_boot_b.img` | 67,108,864 (`0x4000000`) | `3b6a07d0d404fab4e23b6d34bc6696a6a312dd92821332385e5af7c01c421351` | All 67,108,864 bytes are `0x00`. |

The full-file byte check found zero nonzero bytes in each file. The identical
digest is therefore not evidence that the A and B vendor boot partitions
contain identical valid images: these saved files provide no header, ramdisk,
DTB, or payload bytes to compare with the LK candidate at `0x4604b700`.

`rg --files` found no other vendor-boot image in the project. The files are
retained as-is; this audit does not rewrite them. Consequently, they cannot
resolve the candidate parser's expected input structure, `+0x81c` field, or
whether the version-3/4 setter calls are used by the factory boot. The LK
binary evidence remains valid for the static instructions, but the exact
partition payload and #103 payload identity remain unknown.

Method: read-only `file`, `sha256sum`, `od`, and a complete byte scan via
Python `Path.read_bytes()` over each 64 MiB file. No device operation occurred.
