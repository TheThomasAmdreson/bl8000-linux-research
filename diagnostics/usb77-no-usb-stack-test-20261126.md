# USB/Type-C stack disabled from #70 — candidate #77

## Build

- Source baseline: `sources/linux-4.19.191-kernel70-usb`; watchdog remains disabled as in #70. DTB and test kernel command line are unchanged.
- Disabled USB, gadget, xHCI/MTU3, USB role switch, Type-C, MT6360 TCPC, MTK Type-C, MTK extcon, MTK USB PHY, and MT6877 USB clock provider. `PSTORE`, `PSTORE_RAM`, and `PSTORE_CONSOLE` remain enabled.
- Build script: `tools/build-independent-usb77-no-usb.sh`.
- The first image used the known-good ACM initramfs: `build/independent-kernel77-no-usb/boot/bl8000-independent-usb77-no-usb.img`, SHA-256 `2ebbece2a3782cd5fe9da9dea34cbe98b847344945bcaf944a0299ecd94294db`. This image reached Alpine PID 1, but its init tried to create `acm.usb0`; with USB gadget disabled the command failed and PID 1 exited, causing a kernel panic at `0.164546 s`. This first run does not show what happens after userspace startup.
- Rebuilt the same #77 kernel with a headless initramfs that mounts proc/sys/devtmpfs, keeps PID 1 alive, and writes one heartbeat per second to `/dev/kmsg`. The corrected image is `build/independent-kernel77-no-usb/boot/bl8000-independent-usb77-no-usb-headless.img`, 5,425,152 bytes, SHA-256 `9bb9647116eaa3bf9e9e932281fb29f526ff5bb55715cc57f9adec5ff3772b2b`.

## Device result

- Flashed the corrected #77 image to `boot_a`. No USB device or ACM appeared, as expected. MediaTek preloader was briefly visible around 45 seconds; fastboot returned at about 60 seconds.
- Restored the stock-kernel Alpine recovery image and captured fresh main ramoops. Full log: `diagnostics/pstore-after-usb77-no-usb-headless.txt` (39,768 bytes, 604 timestamped lines).
- The independent kernel reached `/init` at `0.165799 s`; the headless PID 1 started at `0.169997 s`. Pstore contains 30 consecutive heartbeats through `29.285920 s`, with no panic in the captured log. This is consistent with the inherited ~31-second hardware watchdog resetting the kernel, though the exact reset cause remains unproven.

## Interpretation

With the USB and Type-C stack disabled, logging and userspace continue for about 29 seconds. In #70 and #76, with that stack enabled, the captured console ends at the Type-C `usb_port_attached` event around `0.308 s`, after MTU3 selected DEVICE and pulled D+ high. This strongly points to a stall or failure in the enabled Type-C/PD/USB attach path, rather than ramoops capacity or the generic watchdog core. This broad disable does not identify which individual driver or callback is responsible.

The phone is currently in the stock-kernel Alpine recovery image, and `boot_a` contains that recovery image.
