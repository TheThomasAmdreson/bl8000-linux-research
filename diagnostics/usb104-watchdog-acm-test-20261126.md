# USB/watchdog test #104

Date: 2026-11-26

## Result

The independent kernel with the MediaTek watchdog enabled booted Alpine and responded over USB ACM. A direct serial read identified `4.19.191-bl8000-usb104-force-vbus-watchdog` and reported uptime `140.85 s`. The console showed one-second `BL8000_USB104 heartbeat` messages and repeated `[wdtk] kick watchdog` messages through uptime `140.196602 s`. This confirms that the kernel watchdog driver probed and continued kicking the watchdog during the run; USB remained usable beyond the ~29-second cutoff seen in #103.

The host enumerated `1d6b:0105 FunctionFS Gadget` and exposed `/dev/ttyACM0`. The initial sandboxed serial open raced the transient device node and failed with `ENOENT`; a direct serial read outside the sandbox succeeded. Captured console data: [`usb104-acm-live-capture.raw.txt`](usb104-acm-live-capture.raw.txt).

## Build and image

- Build script: `tools/build-independent-usb104-force-vbus-watchdog.sh`
- Init script: `tools/alpine-acm-rndis-init-usb104-force-vbus-watchdog`
- Image: `build/independent-kernel104-force-vbus/boot/bl8000-independent-usb104-force-vbus-watchdog.img`
- Image SHA-256: `4a67d81ac62f41e7a9b65552dd6b2a5071b347035500b0337423c3df9ef534d8`
- Config: `CONFIG_WATCHDOG=y`, `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y`, `CONFIG_MEDIATEK_WATCHDOG=y`
- USB/MTU3 force-VBUS changes and High-Speed ACM+RNDIS gadget are carried forward from #103.
- Pre-test LK dump: [`fastboot-pllk-before-usb104-watchdog.txt`](fastboot-pllk-before-usb104-watchdog.txt).

The #103 source tree and build artifacts were archived outside the project at `../independent-kernel103-source.tar.zst` (SHA-256 `8dc437e912b1b2036307e84bb12f838125ad24c10e8593bbfc0a643f823350f7`). `zstd -t` passed. The archive contains the full baseline kernel source tree, the #103 output directory including patched-source snapshots and config, and the #103 build/init scripts and reports.

## Device state

The test image was written to `boot_a` (`Sending OKAY`, `Writing OKAY`) and launched with `fastboot reboot`. At the time of capture the phone was still running #104 and answering on ACM. It has not yet been returned to fastboot or had the Alpine recovery image restored.
