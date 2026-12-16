# FASTMETA mass-storage support: exact Image findings and source reconstruction

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; VA base `0xffffff8008080000`.

## Exact binary evidence

The saved factory config enables `CONFIG_USB_CONFIGFS_MTK_FASTMETA=y`, `CONFIG_USB_F_MTK_FASTMETA=y`, `CONFIG_USB_CONFIGFS_UEVENT=y`, `CONFIG_USB_CONFIGFS_MASS_STORAGE=y`, and ACM/configfs ACM. The exact Image KALLSYMS contains these compiled functions:

| Symbol | VA / Image offset | Observed role |
|---|---|---|
| `fsg_inquiry_show` | `0xffffff8008ce65c8` / `0x00c665c8` | Formats `common->inquiry_string` as a newline-terminated sysfs value. |
| `fsg_inquiry_store` | `0xffffff8008ce65f8` / `0x00c665f8` | Rejects `size >= 29`; parses one `%28s` token into the inquiry string and returns `size` on success. |
| `fsg_sysfs_update` | `0xffffff8008ce6644` / `0x00c66644` | ABI `(struct fsg_common *, struct device *, bool create)`; creates links named `lun`, `lun0`…`lun14` to each LUN's `dev.kobj`; reverse-removes links on teardown/partial failure. Uses `nluns = _fsg_common_get_max_lun(common) + 1`. |
| `mass_storage_function_init` | `0xffffff8008cd90ec` / `0x00c590ec` | Initializes the Android wrapper's mass-storage function instance and its FSG common/LUN sysfs state. |
| `mass_storage_function_cleanup` | `0xffffff8008cd92d4` / `0x00c592d4` | Removes LUN links, releases the USB function and instance, and clears its allocation. |
| `mass_storage_function_bind_config` | `0xffffff8008cd9320` / `0x00c59320` | Adds the function to a USB configuration; logs a failure, while the observed wrapper returns zero. |

The Image pseudocode for the three `mass_storage_function_*` bodies is saved in `early-boot/fastmeta-mass-storage-stock-20261201.c`; the exact FSG helper bodies and arguments are in the same export. The call graph is the Meta Android-gadget route, reached through level-7 `meta_usb_init` only when `meta_dt_get_mboot_params()` returns nonzero (FASTMETA mode 1 or 2). This is distinct from configfs ACM function registration at level 6 and does not identify the ACM endpoint observed in reconstructed-kernel attempt #103.

## Source reconstruction applied

The active `linux-4.19.191-stock-reconstruction` now contains the FASTMETA `meta.c`/`mtk_gadget.h` candidates from the BL8000 source tree, the two exact config options and `libcomposite` Kbuild entry, plus the FSG LUN-name field, inquiry show/store helpers, and sysfs-link create/remove logic guarded by `CONFIG_USB_CONFIGFS_MTK_FASTMETA`. The Image function bodies agree with the source logic for the reviewed helper and mass-storage wrapper paths. The donor `meta.c` is also byte-identical to the local Xiaomi Ruby donor; that identity is provenance only, not proof of full Image parity.

Still open: whole-file `meta.c` instruction/source parity, all Android gadget callbacks and error edges, exact `configfs.c` vendor additions, configfs/UEVENT conditional closure, and the larger boot-critical USB/DT/probe closure. No build, test, flash, or device operation was performed; the audit remains active.

Evidence and source references:

- Image pseudocode: `early-boot/fastmeta-mass-storage-stock-20261201.c`.
- Read-only export log: `early-boot/fastmeta-mass-storage-export-20261201.log`.
- Stock config: `diagnostics/android-stock-boot-20261130/kernel-config.txt`.
- BL source scaffold: `sources/bl8000-linux-4.19/drivers/usb/gadget/meta.c`, `function/f_mass_storage.c`, and `Kconfig`.
- Active reconstruction: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/gadget/meta.c`, `function/f_mass_storage.c`, `Kconfig`, and `Makefile`.
