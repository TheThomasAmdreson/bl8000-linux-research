# GSI super preparation — BL8000

Inventory of the 2026-11-23 stock `super.img` backup and the rebuilt LineageOS GSI image. The device itself has not been flashed.

## Device and logical partition layout

- Android 13, API 33; Treble enabled; ARM64 userspace (`arm64-v8a`); A/B and dynamic partitions enabled; active slot `_a`.
- The raw `super.img` backup is 8 GiB. SHA-256: `00878801ee66def4c581bb431c99547c61443cf797b6358fea0896bd3745a491`.
- LP metadata is version 10.2, virtual A/B. Slot 0 has `product_a`, `system_a`, `system_b`, and `vendor_a`; `product_b` and `vendor_b` are empty. In the rebuilt image `system_a` and `product_a` have no LP `readonly` attribute; `vendor_a` remains readonly.
- Slot-A logical sizes from LP extents: `product_a` 5,191,864 sectors (2,658,234,368 bytes); `system_a` 6,731,160 sectors (3,446,353,920 bytes); `vendor_a` 1,475,088 sectors (755,245,056 bytes). The `main_a` group maximum is 8,587,837,440 bytes; these three images fit.
- Existing extracted images are in `analysis/super-slot0/`.

## Where applications and hardware components live

- `product_a/app` contains Google apps including Calendar, Chrome, Drive, Gmail, Contacts, Fit, Translate, Keep, Maps, Meet, Photos, Google speech services, WebView, YouTube Music, and YouTube.
- `product_a/priv-app` contains Google services/apps including Android Auto, GMS Core, Play Store (`Phonesky`), Google Dialer, Messages, Files, Find My Device, Google Restore, Google Partner Setup, Search/Assistant, and related services. It also contains the vendor-named `DKRadioService`.
- `system_a` contains Doke/Blackview apps (`DK*`), HCT customization apps, and regional OPxx telephony/UI packages. A GSI replacing `system_a` replaces these files as part of the system image.
- `vendor_a` contains overlays and services under `/app` (including network/tethering overlays, `SensorHub`, and `t6`) and `GpuGameDriver` under `/priv-app`. It also contains vendor libraries, firmware, and hardware service files. Preserve `vendor_a` intact by default; app-looking APKs there can be overlays or hardware-facing services rather than user apps.

## Meaning of read/write for this device

The LP `readonly` attribute is metadata, while runtime system write access is governed by filesystem mount mode and Android Verified Boot. The selected EXT4 GSI and its product image are writable. The rebuilt super has writable LP metadata for `system_a` and `product_a`. The original `vbmeta_system_a` still authenticates the stock system/product hashes, so AVB must be disabled or updated before booting the replacements. No vbmeta image or device partition has been changed.

## Rebuilt image

- Source archive: `/home/Twin/Downloads/LineageOS-23.2-20260524-GAPPS-EXT4-GSI.7z` (archive SHA-256 `22b3c069445cc3d54819361a1636f7b27ff455dc547f300b868cecddb1b2e22d`).
- Extracted GSI system image SHA-256: `321ff2fc3a498109bec94a38b515f3c709cc1534320c897cddb587f6aa4303d4`.
- Rebuilt raw super: `build/lineage23-gsi/super-lineage23.2-rw.img`, 8,589,934,592 bytes, SHA-256 `5b8dbd1f39cfc4ffce65a6867af0488c3e638925a697c70dde70b642f792df49`.
- `system_a` is the GSI image unchanged. `product_a` is made from the GSI's own embedded `/system/product` tree because this device's fstab separately mounts logical `/product`; GSI apps and GApps are retained. This replaces stock product apps such as `DKRadioService`.
- `vendor_a` is byte-identical to the stock backup, preserving device drivers, firmware, overlays, and hardware services. `system_b` retains the original placeholder; empty `product_b` and `vendor_b` remain empty.
- LP layout was unpacked and compared against all input images; ext4 product image passed a read-only filesystem check. See `build/lineage23-gsi/README.md` for the detailed manifest.

## Corrected and flashed layout — 2026-12-03

The one-shot image above was superseded after the user clarified that GSI must be flashed separately. The final image is `build/stock-gsi-super/super-stock-debloated-gsi-layout.img`: it keeps stock system/product files with selected app directories removed, leaves `vendor_a` unchanged, marks `system_a` and `product_a` writable, and expands the stock `system_a` logical partition to 3,446,353,920 bytes. It does not contain GSI contents. Its SHA-256 is `638bfdb05e16e4951faf7ddb9570bfe66f85cddee748f2127bd4e06103055337`.

On 2026-12-03, stock `vbmeta_a` and `vbmeta_system_a` were flashed with AVB verification disabled before `super`; the rebuilt super was flashed from ordinary fastboot; the original GSI was flashed separately to `system_a`; the GSI product tree was flashed to `product_a` because BL8000 mounts a separate logical product; and `fastboot -w` erased/reformatted userdata. The phone was rebooted, but Android's first boot has not yet been confirmed. See `build/stock-gsi-super/README.md` and `removed-app-directories.txt` for details.
