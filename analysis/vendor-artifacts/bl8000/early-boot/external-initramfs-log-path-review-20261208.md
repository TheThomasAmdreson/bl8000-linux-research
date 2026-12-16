# External initramfs path for the log-capture target — 2026-12-08

## Active kernel config

The resolved active BL8000 initramfs config has `CONFIG_BLK_DEV_INITRD=y`,
`CONFIG_RD_GZIP=y`, `CONFIG_INITRAMFS_SOURCE=""`, and
`CONFIG_INITRAMFS_FORCE` unset. `CONFIG_BLK_DEV_RAM` is unset. The empty
`INITRAMFS_SOURCE` means no archive is compiled into the kernel; it does not
disable a bootloader-supplied initramfs.

## Source path

In active `init/initramfs.c::populate_rootfs()`, the kernel first unpacks any
built-in archive, then, when `initrd_start` is nonzero and
`INITRAMFS_FORCE` is unset, it passes the bootloader-supplied range to
`unpack_to_rootfs()`. With `CONFIG_BLK_DEV_RAM` unset, the `#else` branch
still unpacks that range directly as initramfs; `BLK_DEV_RAM` is required for
the alternate block-initrd fallback, not for the gzip-compressed cpio route.
`kernel_init_freeable()` later tries `/init` before the normal root-device
mount path, as covered by the existing `start_kernel`/init-path reviews.

The retained post-Magisk boot image contains a gzip CPIO ramdisk with an
executable `/init`, but its factory provenance is not exact. Separately,
attempt #103 used an external Alpine initramfs and reached PID 1 with
bidirectional USB ACM shell I/O. This is runtime proof for #103's own kernel,
DT and ramdisk combination, not the current reconstructed kernel candidate.

The retained #103 build script makes the package boundary explicit: it passes
`alpine-usb2-force-vbus-103.cpio.gz` as `mkbootimg --ramdisk`, then unpacks the
result and byte-compares the `package-check/ramdisk` against that CPIO. Both
retained CPIO files currently hash to
`383434a51cab688655b3cce2ede1f3ab47846ca0500fe1fc3e707ed249e9319d` (4,031,154
bytes; gzip expands to 8,728,064 bytes). The exact image flashed during #103
is recorded as `ec21899ae9b148ab6a5f365d941ba94d8353db0f90f1f43354d12a419696e4bb`,
but is not present in the workspace; the present rebuild is a different image
(`03407382e578d566057f8fb30cbc6de78591ff1e429dae8a21a24e78c44f2a6c`). Since
the build script was rerun after #103, the retained CPIO and unpack check prove
the rebuild's packaging, not cryptographic identity of the external ramdisk
used by the successful run. The #103 retained pstore independently records
`populate_rootfs()` returning 0 after `Unpacking initramfs...` and `Freeing
initrd memory: 3936K` at 0.044–0.123 s. Its recorded boot command line also
contains `init=/init`; later capture shows PID 1 and bidirectional ACM. This
proves that the flashed #103 package delivered a usable external initrd and
that the requested `/init` path ran, while the exact compressed bytes remain
unverified.

The retained compressed CPIO is 4,031,154 bytes; integer division by 1024 is
3936 KiB, matching #103's `Freeing initrd memory: 3936K` line. Together with
the Nov 26 artifact timestamp and the runtime unpack success, this strongly
corroborates that the retained CPIO is the same-sized ramdisk payload used by
#103. It still cannot authenticate byte identity without the missing flashed
boot image.

For the retained recipe/artifact pair, the expected exclusive initrd end is
`0x51100000 + 0x003d82b2 = 0x514d82b2`. This is a package-derived candidate
value only; the ARM64 consumer requires the LK-final `/chosen` properties and
the exact #103 end value was not captured. Do not write this as an observed
runtime register/FDT value.

The retained rebuild recipe uses Android boot header v2, base `0x40078000`,
and `ramdisk_offset=0x11088000`; their sum is ramdisk load address
`0x51100000`. This matches the ordinary stock LK ramdisk destination recorded
in the independent stock LK/Linux cross-check. It establishes address
consistency of the retained rebuild recipe with stock placement, not the
physical address or `linux,initrd-start/end` values in #103's unavailable
flashed image. For Linux, the reviewed ARM64 FDT callback requires both
`/chosen/linux,initrd-start` and `linux,initrd-end`; the exact #103 final values
are not retained. The successful `populate_rootfs()` log is the direct
runtime evidence that usable initrd bounds did reach #103 Linux.

The saved #103 pstore command line also contains the exact kernel-image string
from the preserved `mkbootimg --cmdline`: `bootopt=64S3,32N2,64N2
buildvariant=user loglevel=8 ignore_loglevel printk.always_kmsg_dump=Y
init=/init`. The base/candidate FDT `/chosen/bootargs` contains the stock
console/root/vmalloc arguments but not these additions. This joins the
historical package recipe to the #103 runtime command line and confirms LK
passed the image's `init=/init` selector. It does not authenticate the
retained rebuilt image as the exact flashed image.

## Disposition

The active config/source supports the required external initramfs and does not
require `BLK_DEV_RAM` for cpio. A tested historical package recipe and the
current rebuild's ramdisk segment are recoverable, while the exact successful
#103 image/ramdisk bytes and its final FDT/LK handoff are not. The active
reconstruction has not been built or packaged. This closes the config/source
mechanism and clarifies the #103 artifact boundary only. No build, test, boot,
reboot, flash, or device operation was performed.
