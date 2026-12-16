# Dedicated retained-RAM boot markers — candidate #75

## Design

The #74 run had a unique kernel banner in its binary, but the readable pstore remained the old #70 record. Candidate #75 adds an independent scratch log in retained DRAM so early progress and watchdog-probe status can be recovered even if the normal ramoops backend does not update.

The live BL8000 DT has an unallocated gap from `0x48180000` to `0x48c00000`, between the reserved minidump and ATF regions. Candidate #75 reserves `0x48200000..0x48240000` (256 KiB) as `/reserved-memory/bootmarker@48200000`, inserted first in the reserved-memory children so the current 32-entry reservation table includes it. The kernel writes using the existing `persistent_ram` format with signature zero and the same buffering mode as ramoops.

Markers are written after `mm_init` and in the MediaTek watchdog path:

- `BL8000 bootmarker #75: reached mm_init`
- `watchdog probe entered`
- `watchdog inherited active`
- `watchdog disabled by kernel` or `watchdog disable failed`

The test kernel continues to use its original vendor ramoops area. A separate recovery image points its ramoops console at the scratch zone, mounts pstore in Alpine init, and prints the saved marker record to ACM. The two images therefore share the scratch zone without changing the stock pstore/log-store region.

## Artifacts

- Build script: `tools/build-independent-usb75.sh`
- DTB transformer: `tools/prepare-bootmarker-dtb.py`
- Kernel patch: `tools/patches/independent-bootmarker.patch`
- Test image: `build/independent-kernel75-usb/boot/bl8000-independent-usb75.img`, 5,666,816 bytes, SHA-256 `933aa0da79822ede107b25a036fc79284a43dc6b903d627b010f404eca2f633b`
- Recovery image: `build/bootmarker-recovery/alpine-bootmarker-recovery.img`, 18,753,536 bytes. Current SHA-256: `77d11a3904dab606a92ccacf914a865a3442f21e2da979602aa1ec1f6ad461a7`

Both boot images were unpacked after packaging; kernel/ramdisk/DTB component comparisons passed, and both fit the `boot_a` size limit.

## DTB format and LK handoff check

- The stock `boot_a` header is Android boot v2, with `dtb_size=189717` and `dtb_addr=0x47c80000`. Its DTB component begins with Android DT table magic `d7b7ab1e`; the FDT payload starts at byte 64 with `d00dfeed` and is 189653 bytes.
- The FDT payload hash is `f98edb3a…f3b85882`. The exact same FDT occurs inside `backups/firmware/lk_a.img` at byte offset 1421136; LK's PLLK dump also reports `lk_main_dtb` size 189653 and then loads the board DTBO overlay.
- #75 preserves the Android DT table wrapper. Its boot v2 header reports `dtb_size=189817`, same `dtb_addr=0x47c80000`; only the FDT payload was rebuilt to add the 100-byte reserved-memory node. `unpack_bootimg` round-trip comparison confirms the packaged component is byte-for-byte the intended table.
- Live recovery `/proc/device-tree/reserved-memory` contains `bootmarker@48200000`, and its `reg` is `<0x0 0x48200000 0x0 0x00040000>`. This proves LK passed the modified boot-image DTB through to the running kernel in the recovery test. Recovery uses the same table format and DT transformation as #75.

Conclusion: there is no evidence that #75 uses a different or malformed DTB format. Android's wrapper is retained for LK to parse; the kernel receives the FDT payload. The live-tree check also shows LK is not simply ignoring the boot-image DTB. The #75 failure is still later or elsewhere in the handoff/startup path; no marker or pstore record was recovered.

## Hardware test status

## First hardware attempt

- Captured the pre-test LK dump, flashed #75 to `boot_a` (Sending/Writing OKAY), and rebooted. USB briefly enumerated as MediaTek preloader, then disappeared; fastboot returned at approximately 50 seconds. No ACM/ADB endpoint appeared during the kernel run.
- Captured the post-test LK dump in `diagnostics/fastboot-pllk-after-usb75.txt`. Current status tuple is `0/0/0`; a retained `0x6/0x44/0x6` tuple remains non-specific. The dump has no clear #75 handoff marker.
- Flashed the first recovery image and rebooted. It did not expose scratch pstore. `/proc/cmdline` showed why: LK appended its original `ramoops.mem_address=0x48090000` parameters after the modified DTB's scratch arguments, overriding them. The `console-ramoops-0` path was empty; therefore this did not test or disprove the #75 marker write.
- Fixed the recovery image build script to append scratch ramoops parameters at the end of the Android boot-header command line, after LK's appended defaults. On boot, `/proc/cmdline` and ramoops sysfs confirmed that the recovery kernel bound ramoops at `0x48200000` with a 256 KiB region.
- The first shell check came too late: Alpine init had already read and removed pstore files. The rebuilt recovery init now copies any pstore records to `/run/bootmarker-pstore.log` before the interactive ACM shell starts. New recovery SHA-256: `77d11a3904dab606a92ccacf914a865a3442f21e2da979602aa1ec1f6ad461a7`.

## Second hardware attempt and result

- Reflashed #75 to `boot_a`; the kernel again produced no ACM/ADB endpoint and returned to fastboot after about 60 seconds. The host saw a brief MediaTek USB enumeration before fastboot returned.
- Flashed the rebuilt recovery and read it over ACM with elevated serial access. Recovery confirmed `ramoops.mem_address=0x48200000`, `mem_size=262144`, and `/proc/iomem` listed `0x48200000-0x4823ffff : persistent_ram`.
- `/sys/fs/pstore` was empty, `/run/bootmarker-pstore.log` was empty, and recovery dmesg had no ramoops or bootmarker initialization messages. This confirms that the readout path was active, but no #75 marker survived or was exposed to recovery. It does not establish whether #75 failed before `mm_init`, the scratch write failed, or LK/boot transition cleared the contents.
- The phone remains in the Alpine stock-kernel recovery image with ACM available. `boot_a` currently contains the recovery image (SHA-256 `77d11a3904dab606a92ccacf914a865a3442f21e2da979602aa1ec1f6ad461a7`).
