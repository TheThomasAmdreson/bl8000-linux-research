# #109 MT6359 poweroff candidate boot test

Date: 2026-11-26

- #109 image built from `sources/linux-4.19.191-kernel109-mt6359-poweroff/` and flashed to `boot_a` after fastboot device `BL8000EEA0005007` was confirmed.
- Flashed image SHA-256: `62d522cb2816068bde600ac13015e9f8b00b350a6d7f0b13e32753a220da9e7a`.
- `fastboot reboot` returned OKAY. No #109 USB gadget (`1d6b:0109`) or ACM console came up. User clarified that Orange State did not appear: the normal boot splash appeared, the phone vibrated, then rebooted, repeating in a loop. USB enumeration alternated between MediaTek Preloader `0e8d:2000` and an Android device identified as MT6877. This indicates repeated early boot stages but does not establish whether Linux kernel handoff occurred.
- Poweroff command was not issued. Therefore this test does not verify the MT6359 PWRHOLD shutdown callback. No runtime logs were recovered. An incomplete PWRAP/PMIC clock-provider or an error in the new PWRAP/poweroff path remains a hypothesis, not a confirmed cause; a captured boot log/ramoops or a controlled comparison is needed to localize the failure.
- Recovery image to restore: `build/alpine-stock-screenoff/alpine-stock-screenoff.img`, SHA-256 `7f77a4f6a2a194fab842f53ef8ca7b24e25e5a86121783f20c776a6b80329216`.
- Rollback is pending because fastboot is currently not enumerating. Once the phone is manually back in fastboot, flash the recovery image to `boot_a` and reboot; do not retry #109 before analysis.
