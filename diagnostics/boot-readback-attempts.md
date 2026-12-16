# Readback attempts for boot_a

Date: 2026-11-23

Original goal: read only the active-slot `boot_a` partition before Magisk patching.

## Attempts

SP Flash Tool v5.2228 Linux was run in console Readback mode with configuration files under `tools/`. Each configuration contained only one `readback-withoutscatter` item for `boot_a`; no Download, Format, Write EFUSE, or other write operation was included.

1. Windows Selector v1.2136 `MTK_AllInOne_DA.bin` (DA build v3.3001, contains MT6877 markers).
2. Windows Selector v1.2136 `DA_SWSEC.bin`.
3. Linux SP Flash Tool v5.2228 bundled `DA_SWSEC.bin`.

For all three attempts, the tool waited for USB, observed a reconnect as MediaTek VID:PID `0e8d:2001`, printed `Connect port:`, then ended with `All command exec done!` / `Disconnect!`. No SP Flash Tool `boot_a` output file was created and no partition was read or written by those attempts.

The `0e8d:2001` interface appeared as a CDC ACM device. The tool did not establish the DA session. Earlier diagnostics had briefly observed BROM PID `0e8d:0003`, but that state was not reached during these attempts. The current blocker is getting a successful BROM/DA handshake (and, if required by this locked device, valid manufacturer authentication/certification files).

## Files

- `tools/readback-boot-a.xml` — attempt with Windows `MTK_AllInOne_DA.bin`.
- `tools/readback-boot-a-swsec.xml` — attempt with Windows `DA_SWSEC.bin`.
- `tools/readback-boot-a-linux-da.xml` — attempt with Linux-bundled `DA_SWSEC.bin`.

Expected output paths were `backups/boot_a-readback.img`, `backups/boot_a-readback-swsec.img`, and `backups/boot_a-readback-linux-da.img`; none exists.

## Available firmware image

The only extracted stock firmware inventory currently recorded is `BL8000_S1_20240108V10`, while the phone reports build `BL8000_EEA_V930_V1.0_01_20250510V09`. Its `boot.img` is therefore from a different firmware release and is not a verified substitute for a backup of the phone's active `boot_a`. Do not patch or flash it as the phone's boot image without first establishing an exact build match.

Update: after the user unlocked the bootloader and installed Magisk, ADB root became available. The current active `boot_a` and related raw partitions were successfully saved and size-checked; see `../backups/README.md`. That capture is post-Magisk and does not provide the original stock boot image.
