# Stock Android boot capture — 2026-11-30

Captured from the BL8000 over rooted ADB before rebooting to the bootloader. Root was confirmed as `uid=0(root)` in Magisk SELinux context. Device identity at capture:

- Android 13, fingerprint `Blackview/BL8000_EEA/BL8000:13/TP1A.220624.014/1746844441:user/release-keys`
- Running stock kernel `4.19.191+ #1 SMP PREEMPT Mon Jan 8 11:37:06 CST 2024`
- Slot `_a`; uptime `167.03 s`; `sys.boot_completed=1`
- `ro.boot.bootreason=kernel_panic`

`capture-index.txt` lists the captured sources, byte counts, exit codes and SHA-256 hashes. Main files are `dmesg.txt`, `logcat-all.txt`, `pstore.txt`, `pl_lk.txt`, `bootprof.txt`, `getprop.txt`, `kernel-config.txt`, and the USB/platform snapshots. `/proc/last_kmsg` was unavailable. Pstore includes retained records from earlier boots, including #119's I2C5/MT6360 panic and a distinct `4.19.191+ #9` panic; those records are historical and must not be attributed to the current #1 boot without additional provenance. The current boot was live and Android reported boot completed when captured.

After capture, `adb reboot bootloader` succeeded; fastboot enumerated product `k6877v1_64_k419`, slot `a`. No partition was written in this log-capture step.
