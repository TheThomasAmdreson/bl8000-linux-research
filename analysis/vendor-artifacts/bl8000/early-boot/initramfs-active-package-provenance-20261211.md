# Active reconstruction initramfs/package provenance — 2026-12-11

## Question

Does the saved `/dev/console` correction belong to an initramfs and boot image
that can currently be attributed to the active
`sources/linux-4.19.191-stock-reconstruction` tree?

## Packer behavior

`tools/prepare-delayed-acm-initramfs.py` (SHA-256
`f62db701d8b060db9585db577ff913c61577db9fe9166c66278bd4b4494f2463`) has the
correction: it creates an empty `dev/console` placeholder, rewrites that
newc header to character device major/minor 5:1 mode 0600, decompresses and
reads the archive back, and rejects it unless the node is a character device
5:1. It also checks the `/init` shebang, `/bin/sh -> /bin/busybox`, BusyBox
ELF64 little-endian AArch64 identity, program-header bounds, and an available
executable interpreter. This establishes that the current packer source
contains the correction; it does not establish that it was run against a
ramdisk paired with the latest active reconstruction.

`tools/package-vendor419-alpine-acm.sh` (SHA-256
`a8d94bb2bd196d88681b137fabc6bddf08eab8d9f7bd0739d40235488418e885`) defaults
to `build/vendor-4.19-dev-out`. That output's `source` symlink resolves to
`sources/bl8000-linux-4.19`, the Xiaomi comparison worktree documented in
`source-tree-provenance-20261211.md`, not the active stock reconstruction.
The script uses the external
`build/independent-4.19/known-good-kernel/ramdisk` and invokes the corrected
packer, but the existing Nov-30 package artifacts are therefore historical
comparison-tree outputs and cannot verify the active source tree.

The only inspected output directory named for active stock reconstruction,
`build/stock-reconstruction-usb-bringup-20261208`, has a Dec-08 `.config`
(SHA-256 `0d9b25738cee556c379f8b8eb64ca9050b2e88a2da23e5c78a9a11e0bcf75313`)
with `CONFIG_INITRAMFS_SOURCE=""` and a 512-byte `usr/initramfs_data.cpio`
(SHA-256 `01b178748e71baf337fee7c43fe874d9a88a93fdb74b2e65c2dc0b696ee5b1ea`).
It has no retained `Image`/`Image.gz` or packaged boot image. Its timestamps
precede the Dec-10/11 active-source corrections, so it is only a historical
configuration snapshot and is not evidence of the current resolved config,
compiled object set, or external initramfs contents.

## Audit disposition

The console-node fix is present in the packer, but no current external
initramfs + Image + package has been established from the latest active
reconstruction. The Nov-26 CPIO remains the artifact that produced the
`unable to open an initial console` warning. The Nov-30 package recipe/output
uses the Xiaomi comparison tree by default. Keep the checklist row open until
a package recipe is tied to an active-tree build output and the exact ramdisk
is inspected; that package/build step must wait until static audit closure,
per the project constraint. No script was run to generate or alter an
archive, and no build, test, phone operation, boot, or flash was performed.
