# Reconstructed source baseline for independent kernel #6

## Goal and source of truth

The successful #6 boot image remains the immutable hardware reference in `backups/boot/independent-kernel6/`. Its kernel gzip SHA-256 is `9ab733f692d191a0e4190aeb1e0d20ddd22cf18676598efd3b3ce6aa78b73237`; initramfs SHA-256 is `4636a52260d3f79da68309bfa7e5d7054da5a566850275a90ef35b76e6dc5c29`; DTB SHA-256 is `bafa4640263138241a1f18b4fb7db4670c28421f148fb51e4cf5ef90192777bd`.

The exact #6 source tree and `.config` were not archived separately. A reconstruction was made in `sources/linux-4.19.191-kernel6` from the local pristine Linux 4.19.191 tarball plus the BL8000 driver changes present in the known source tree. The original `sources/linux-4.19.191` was left untouched. The Xiaomi tree was not used.

## Changes retained in the #6 reconstruction

- ARM64 `bl8000_initramfs_defconfig`, with watchdog disabled. The later `CONFIG_WATCHDOG=y` and `CONFIG_MEDIATEK_WATCHDOG=y` settings were removed; the generated `.config` confirms `# CONFIG_WATCHDOG is not set`.
- Reconstructed MT6877 USB clock subset (`clk-mt6877-usb.c`, Kconfig and Makefile).
- LK devinfo NVMEM provider and T-PHY calibration support.
- MTU3 optional `host_ck` support.
- Generic Linux PSCI, reserved-memory, MTU3, pstore and gadget support selected by the BL8000 defconfig.
- Reserved-memory table limit is 32, matching the #6-era value; no later 64-entry change is present.

The pstore from successful #6 explicitly logs the reconstructed USB clock provider and a successful deferred MTU3/ACM bind. The custom files were present in the source tree before the #6 build timestamp. No Xiaomi Type-C/extcon code was added.

## Rebuild comparison

The reconstructed kernel was built with the saved #6 timestamp, user, host, and build number. Its uncompressed Image has the same length as the saved #6 payload (2,619,400 bytes), the same visible `#6` version/timestamp, and differs in 35 byte positions. Its gzip SHA-256 is `f59cb6b5fd31129386a9a35e9e1e742872b33799688763e63cd857ec96d1900c`, versus the archived payload hash above. Therefore the source/config reconstruction is close and useful as a clean baseline, but it is not claimed to be a bit-exact rebuild. The missing original #6 `.config` prevents proving that no other hidden build input differed.

Build output is isolated at `sources/linux-4.19.191-kernel6/build/independent-kernel6-reconstructed/`. No image from this reconstruction has been flashed. The phone's `boot_a` remains the known Alpine recovery image.

## Packaged candidate with reconstructed early stack

`build/independent-4.19/boot/bl8000-independent-k6-reconstructed-revstack.img` was packaged from the reconstructed kernel and the exact #6 Alpine initramfs/DTB. The unpacked ramdisk hash (`4636a522...`) and DTB hash (`bafa4640...`) match #6; boot header v2, load addresses, cmdline, OS version and patch level match the known-good package. Image SHA-256: `20c35ad8302293a8239d72eef6975a15999a53338d9f1c6a1b9194a22df1f096`.

This candidate has the reconstructed CPU/PSCI, memory baseline and USB clock/PHY/MTU3 code present. It does not add the missing Type-C/PD/extcon event path. The stock comparison shows that path delays USB device role and D+ pull-up until VBUS is validated; #6 instead pulls up early. That remains the next specific USB layer to reconstruct. The candidate is packaged only and has not been flashed.
