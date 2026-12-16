# Stock kernel vs independent kernel #6 — 2026-11-25

## LK handoff

| Boot | Kernel bytes reported by LK | Ramdisk | Handoff |
|---|---:|---:|---|
| Stock Alpine control | `0x00d4889a` | 4,629,260 bytes | `booting linux @ 0x40080000`, then `jump to K64` |
| Independent #6 | `0x0011c618` | 4,028,747 bytes | same load address, then `jump to K64` |

Stock LK capture is `alpine-stock-20261125/lk.log`; independent capture is `lk-after-independent-stockdtb-test.txt`. The independent log includes `reserved_memory_conflict_check:1728 failed i:15 0:1:1:1` and the text `fatal error keep while (1)`, yet the captured sequence continues to the kernel handoff, which is independently confirmed by #6 pstore. That LK message is not by itself proof of a blocked handoff.

## Early memory messages

- Independent #6 prints the `OF: reserved mem: not enough space all defined regions.` warning 11 times. The available stock dmesg starts at 0.692 s, after early reserved-memory setup, so its lack of that warning cannot be treated as proof the warning was absent. It does show vendor `@@@@ reserved` entries around 1.01 s. The stock LK log separately records the vendor mblock map.
- Independent #6 reports `11966596K/12228908K available` and `262312K reserved`. The available stock dmesg has no corresponding `Memory:` summary, so these totals cannot be compared from the saved logs. No captured message indicates global RAM exhaustion in #6.
- Independent #6's `dma_init_reserved_memory` initcall returns `-12` because its DT has no `linux,dma-default` pool. Stock dmesg does not show this generic initcall. This is separate from the 32-entry OF table overflow and is not evidence of OOM.

## USB and watchdog timeline

- Stock MTU3 probes at about 0.789 s in auto/OTG mode, calibrates the U2/U3 PHY, and initially reports FLOAT. The initramfs starts around 2.085 s. At about 2.2–2.46 s the Type-C/BC1.2 path switches to device role, reports `VBUS_VALID`, powers the PHY, and pulls up D+.
- Independent #6 starts its MTU3 probe around 0.122 s, logs a temporary `failed to get phy-0`, succeeds on deferred probe around 0.127 s, and pulls up D+ / binds ACM around 0.144 s. This is much earlier than stock and lacks the logged Type-C/BC1.2 `VBUS_VALID` transition. It is a more direct lead for USB enumeration than the reserved-memory warning.
- Stock dmesg explicitly reports the MTK watchdog enabled with a 31-second timeout. The short #6 pstore ends after ACM bind and has no corresponding watchdog status or reset-cause record, so it cannot establish whether the independent image kept kicking the watchdog.

Sources: `alpine-stock-20261125/dmesg.txt`, `alpine-stock-20261125/lk.log`, `pstore-after-independent-stock-dtb-test.txt`, and `lk-after-independent-stockdtb-test.txt`.
