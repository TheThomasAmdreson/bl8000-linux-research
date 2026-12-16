# Retained boot image ramdisk and `/init` entry

## Scope and identity

This is a static inspection of the retained `backups/boot/boot_a.img`; it is
not a factory-clean image. Project records say the saved `boot_a` is the image
after Magisk installation, and no verified pre-Magisk `boot_a` backup exists.
No device, build, boot, or flash operation was performed.

`unpack_bootimg` identifies this as Android boot image header v2, kernel load
address `0x40080000`, ramdisk load address `0x51100000`, page size 2048, and
DTB address `0x47c80000`. The image SHA-256 is
`0759ee8eccce886bfe58087d3994c787830d4c2cafe75098d1937a7002f3076a`.

## Observed ramdisk contents

The unpacked gzip ramdisk has SHA-256
`c90055b8d5195e1f0d16e3e2ae7b97ac95f932bf775f9fea1e4eb49ca3fba0b6`, matching
the existing `build/kernel83-stockdtb-extract/ramdisk` byte-for-byte. The
unpacked image also has the same kernel SHA-256 as that existing extraction:
`96e0b4d44f846fb1960b6048e97ceb358fe60089a6485c18a500fa6f55f812a7`.

Listing the gzip-compressed CPIO archive shows a top-level `init` file with
mode `0750`, owner `root:root`, size 184,376 bytes, plus
`system/etc/init/hw/init.rc`. The archive also has `system/bin/init` and a
`system/bin/ueventd -> init` symlink. This confirms that the retained image's
ramdisk contains an executable `/init` path.

## Relation to kernel init selection

The captured factory config has `BLK_DEV_INITRD=y`, `RD_GZIP=y`, and an empty
kernel-built `INITRAMFS_SOURCE`; it takes the command line from the bootloader
and the captured stock command line has neither `rdinit=` nor `init=`. Thus
the static kernel default `/init` is consistent with the inspected ramdisk
and the Android init markers in the retained stock boot logs.

This closes the **artifact-existence** question for this retained ramdisk. It
does not establish that this Magisk-modified image was byte-for-byte the
factory boot image used in the 2026-11-30 capture, nor directly observe the
kernel's `ksys_access("/init")` result during that boot. Those remain distinct
runtime/provenance questions.
