# BL8000 MT6877 backlight PWM bring-up

Date: 2026-11-26

## Findings

- The live DT has `disp_pwm0@1100e000`, compatible with `mediatek,mt6877-disp-pwm`, PWM period `0x99d9` ns, and clocks named `main`, `mm`, `pwm_src`.
- The MT6877 match data in the stock BL8000 Image was decoded at `sources/bl8000-linux-4.19/device/blackview/bl8000/reference/vendor-pwm-data.txt`: enable bit 0 at offset `0x00`, divider `0x18`, period/duty `0x1c`, and commit bit 0 at `0x0c`.
- Stock-kernel logs show the vendor PWM driver selects `pwm_src` as the `mm` parent. The live DT's `pwm_src` is top clock ID 71 (`osc_d4`). Clock IDs 37 (`ifrao_disp_pwm`), 98 (`fdisp_pwm_ck`), and 153 (`disp_pwm_sel`) were missing from the independent USB clock subset.
- Generic `pwm-backlight` is usable independently of a panel/DSI driver. Its DT node now has an identity table 0..255 and default brightness 0. The PWM provider explicitly clears the controller enable bit during probe because LK may have left the PWM running; a default brightness of 0 alone did not guarantee that state.

## Candidate #106

- Isolated source tree: `sources/linux-4.19.191-kernel106-backlight/`. The archived #103 source remains untouched.
- Reproducible build: `tools/build-independent-usb106-backlight.sh`.
- Image: `build/independent-kernel106-backlight/boot/bl8000-independent-usb106-backlight.img`.
- SHA-256: `f46ccd14a60a3d3c10535354c7e7fde1f3da53f952b2553ae716fd809e9f0090`.
- Build completed, image packaging round-trip checks passed, PWM/backlight Kconfig symbols are enabled, and the DT node checks confirm default brightness 0 and 256 levels.
- #106 has not been flashed or tested on hardware. It retains #105's reboot-mode helper and USB/watchdog path.

## Candidate #107: boot brightness blink

- Initramfs waits up to 15 seconds for `/sys/class/backlight/backlight/brightness`, then sets `5`, `200`, `5`, `100` for 0.5 seconds each and returns to `0`.
- If the sysfs node does not appear, the initramfs logs that fact and continues to USB setup. Successful sequence is logged to `/dev/kmsg`.
- Build script: `tools/build-independent-usb107-backlight-blink.sh`.
- Image: `build/independent-kernel107-backlight-blink/boot/bl8000-independent-usb107-backlight-blink.img`.
- SHA-256: `56e5480a5d66e4fb4769aea11a5e7866b989294d898039f6c8f2950fd0552241`.
- Build and packaging checks passed. This image has not been flashed; its PWM behavior remains unverified on hardware.

### Hardware result

- #107 booted successfully and exposed USB gadget `1d6b:0107`; ACM heartbeats continued beyond 98 seconds.
- `pwmchip0` appeared for `1100e000.disp_pwm0`, so the PWM provider registered. However `/sys/class/backlight` stayed empty. Initramfs logged `backlight brightness node unavailable after 15s`; therefore the requested 5/200/5/100 sequence did not run.
- Cause: #107 changed `/pwmleds/backlight`, but `/pwmleds` is not a platform bus, so Linux did not instantiate that nested child. The next candidate puts `pwm-backlight` at the DT root as `/backlight`.

## Candidate #108: backlight node and reboot-mode diagnostics

- Uses a root `/backlight` DT node with `pwms = <0x12 0 0x99d9>`, brightness levels 0..255, and default level 0. The blink is one cycle at 0.5 seconds per level and returns to 0.
- Adds readback logging to `syscon-reboot-mode` so the next reboot attempt can report the written magic and register value.
- Fixes `tools/reboot-bootloader.c`: `LINUX_REBOOT_CMD_RESTART2` is `0xA1B2C3D4`; the old helper used `0xA1B2C3D5`, which returned `EINVAL` (22). The corrected helper caused a reset; the user observed LK/reloader rather than fastboot, so the reboot-mode write and fastboot transition remain unresolved.
- Build script: `tools/build-independent-usb108-backlight-reboot-fix.sh`.
- Image: `build/independent-kernel108-backlight-reboot-fix/boot/bl8000-independent-usb108-backlight-reboot-fix.img`.
- SHA-256: `8451336231c4ece482d0169a63d7972c1338a275b096e6a44715fb23d4b746e4`.
- Build and packaging checks passed. #108 is not flashed; the host currently has no fastboot device.

## First hardware check

After #106 is deliberately installed and the ACM shell appears:

```sh
cat /sys/class/backlight/backlight/max_brightness
cat /sys/class/backlight/backlight/brightness
echo 0 > /sys/class/backlight/backlight/brightness
echo 1 > /sys/class/backlight/backlight/brightness
```

Level 1 is the minimum nonzero entry in the linear table. Return to 0 immediately after checking. The PWM may be observable even though no framebuffer image exists yet; DSI/panel initialization is a separate task.

## Limits

The PWM register map comes from the BL8000 stock binary. Clock mux/gate details are implemented from the MT6877 clock binding and reference clock driver, cross-checked against BL8000 DT clock IDs and stock PWM logs, but remain unverified on the running independent kernel. The first hardware run should capture probe/defer errors over ACM before attempting nonzero brightness.
