# Fix for reserved-memory node limit — 2026-11-25

The independent 4.19 kernel emitted `OF: reserved mem: not enough space all defined regions.` because `drivers/of/of_reserved_mem.c` had `MAX_RESERVED_REGIONS` set to 32. The BL8000 DT supplies 32 fixed `mblock-*` regions followed by 11 dynamically allocated reserved-memory regions, exceeding that table.

The source limit is now 64. This retains the existing fixed-array implementation and leaves 21 slots for the current DT's 43 regions. The independent kernel rebuilt successfully from `sources/linux-4.19.191` into `build/independent-4.19`; linker emitted only unrelated `-z norelro ignored` warnings.

Reproducible packaging is in `tools/package-independent-reservedmem64.sh`. It combines the rebuilt `Image.gz` with the previously verified Alpine initramfs and corrected peripheral/no-extcon DTB from `backups/boot/independent-kernel6/`.

| Artifact | SHA-256 |
|---|---|
| `build/independent-4.19/arch/arm64/boot/Image.gz` | `42e95eaa7e83d51beebe81adc7c25372472075b48ba84c1e8fbdde4efb95ce21` |
| `build/independent-4.19/boot/bl8000-independent-reservedmem64.img` | `f401fbbcd2f7e6be20ce3a4e34309b854ed863c3131bd838fc1a538d750c0efc` |

The `#8` test did not yield fresh pstore; the record read afterward still identified `#6` and had 11 old overflow warnings. The artifact was rebuilt as unique kernel `4.19.191-bl8000-rmem64 #9` to disambiguate another attempt, flashed to `boot_a`, and rebooted. Host USB stayed absent for about two minutes; the user then returned to fastboot after seeing Orange State.

Before restoring recovery, `fastboot oem dump_pllk_log` was saved to `diagnostics/fastboot-pllk-after-reservedmem64-rmem64-test.txt`. Its header reports PL log size `0xa4af` but LK log size `0x0`; it contains no `booting linux`/`jump to K64` for this attempt. Read-only filtered expdb is `diagnostics/lk-expdb-after-reservedmem64-rmem64-test.txt`; it contains older handoffs with kernel size `0x0011c618` (#6), but no identifiable `#9` kernel size. The pstore after recovery again identifies `#6` and has 11 warnings, so it is stale and cannot validate the `#9` runtime behavior. The tail capture is `diagnostics/expdb-tail-after-reservedmem64-rmem64-test.txt`.

Alpine recovery was restored to `boot_a` after capturing PL2LK/expdb. The runtime warning fix remains unverified because neither pstore nor LK/expdb provides evidence that the `#9` kernel reached Linux.

The prior `dma_init_reserved_memory returned -12` is separate: this DT has no generic `linux,dma-default` pool. No default DMA pool was added because assigning the SSMR/CMA pool to that role without evidence could change DMA allocation behavior. The current MTU3 node does not reference a reserved DMA pool. The #6 pstore from the unsuccessful #8 attempt is retained as `diagnostics/pstore-stale-before-reservedmem64-test-20261125.txt`.
