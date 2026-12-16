# `boot_a` kernel payload is byte-identical to the decompiled stock Image

## Result

The compressed kernel payload in the saved `backups/boot/boot_a-current-before-flash.img` decompresses to exactly the project's extracted stock kernel `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`.

| Item | Value |
|---|---|
| Whole saved boot image SHA-256 | `0759ee8eccce886bfe58087d3994c787830d4c2cafe75098d1937a7002f3076a` |
| Android boot header | legacy header; `page_size=0x800`, `kernel_size=0xd4889a`, `kernel_addr=0x40080000` |
| Kernel payload compressed SHA-256 | `96e0b4d44f846fb1960b6048e97ceb358fe60089a6485c18a500fa6f55f812a7` |
| Gzip output length | `32,860,160` bytes |
| Gzip output SHA-256 | `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35` |
| `vendor-4.19.Image` SHA-256 | `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35` |
| Decompressed bytes equal file | yes |
| ARM64 Image magic | `ARMd` at offset `0x38` |

`backups/boot/boot_a.img` and `boot_a-current-before-flash.img` have the same whole-image SHA-256. Session records identify this as the working Magisk-patched image; therefore the whole image/ramdisk is not claimed to be factory-identical. The extracted kernel payload itself is an exact match to the stock Image. This validates which kernel binary the LK audit/source reconstruction targets and confirms the kernel remains untouched in that saved image.

## Method

Read the Android boot header, seek to `page_size` (`0x800`), read `kernel_size` (`0xd4889a`) bytes, decompress the gzip member, then compare the complete decompressed byte sequence and SHA-256 with `vendor-4.19.Image`. No image was modified, rebuilt, flashed, or booted.

## Scope limit

This is artifact identity, not evidence that attempt #103 used this stock kernel. #103 was a reconstructed-kernel run and its Linux pstore/ACM evidence belongs to that separate image. The exact source-to-runtime mapping for #103 remains a separate audit item.
