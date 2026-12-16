# Same-capture LK allocation to Linux memory-resource cross-check

## Capture identity

`diagnostics/android-stock-boot-20261130/README.md` attributes `pl_lk.txt`, `iomem.txt`, `dmesg.txt`, the stock config, and bootprof output to the same rooted ADB capture: Android 13, slot `_a`, stock `4.19.191+ #1`, uptime 167 s, `sys.boot_completed=1`. `capture-index.txt` records SHA-256 `c107290c702557da73778609480a4cf3ed74af09737b997330fd702960e10ee2` for `pl_lk.txt` and `4a9d012abe05d287ce31af9c7ffebcb441a1787f0a19ac7518e079460aafbe83` for `iomem.txt`. This gives a same-capture LK/Linux comparison, unlike the separately retained 2026-11-23 DTB snapshot.

## LK addresses and the later Linux resource view

The matching LK log reports:

| LK reservation / value | LK log | Linux `/proc/iomem` observation | Assessment |
|---|---|---|---|
| `dtb_kernel_addr_mb` base `0x47c80000`, reserved `0x80000` | lines 2430, 3061 | nested `reserved` range `0x47c80000-0x47cbefff` | Base address agrees. Linux-visible range is `0x4f000` bytes, smaller than LK's allocation; source/node responsible for that exact size is not established. |
| kernel base `0x40080000`, reserved `0x7c00000`; real `kernel_sz=0x00d4889a` | lines 2431, 2479, 3062, 3078 | kernel code `0x40080000-0x41c1ffff`, gap marked reserved `0x41c20000-0x41d5ffff`, kernel data `0x41d60000-0x4287afff` | Kernel code starts at the LK load address and code/data are represented within the reserved kernel destination. The full LK workspace is not a single Linux `/proc/iomem` node. |
| ramdisk base `0x51100000`, reserved `0x4000000`; LK logs ramdisk size `15369620` bytes | lines 2432, 3078 | nested `reserved` range `0x51100000-0x51fa8fff` | Base address agrees; Linux-visible reservation is about 16 MiB, far below LK's 64 MiB workspace, consistent with the loaded payload occupying only part of the destination. Exact initrd-end for this run is not independently captured in `iomem`. |

The LK sequence records successful AVB result after an earlier `boot_a` hash-mismatch message, then creates the named workspaces and jumps to Linux at `0x40080000` with ramdisk at `0x51100000`. Linux `/proc/iomem` corroborates those base addresses and shows the kernel's later resource subdivision. The `iomem` file alone does not expose the input FDT bytes or identify every reservation producer.

## Evidence boundary

This strengthens address-level attribution for the **2026-11-30 stock boot** because LK and `/proc/iomem` are in the same capture. It does not provide the exact FDT pointer/bytes or explain the `0x47c80000` range size. It must not be reused as the numeric memory map for #103: its PLLK dump has LK log size zero, and no matching #103 LK trace or exact flashed #103 boot image is retained. The separate 2026-11-23 live DTB is not the binary tree for this capture.

## Read-only live cross-check on 2026-12-01

ADB currently enumerates the same BL8000 serial. Read-only `uname -a` reports `4.19.191+ #1 SMP PREEMPT Mon Jan 8 11:37:06 CST 2024`; `/proc/uptime` reports `60028.25 s`, consistent with the 2026-11-30 capture's boot time. A read of `/proc/device-tree/chosen/linux,initrd-start` succeeds; its big-endian cell decodes to `0x51100000`, matching the LK ramdisk base and saved `iomem` range. The stock config/capture already identifies the kernel as factory `#1`.

The raw `/sys/firmware/fdt` file is listed as mode `0400` but is denied to the `su` shell's Magisk SELinux context; `/proc/cmdline` is also denied. Therefore no new FDT bytes, end address, or command line are claimed from this live read. No property or device state was modified.

The file metadata still provides one exact FDT fact. The device lists `/sys/firmware/fdt` as 254,202 bytes (`0x3e0fa`). Factory config has `CONFIG_SYSFS=y`; the exact stock Image has `of_fdt_raw_init` at Image `0x01c02e18` (runtime `0xffffff8009c82e18`), `of_fdt_raw_read` at Image `0x00df7028` (runtime `0xffffff8008e77028`), and late initcall descriptor `__initcall_87_1452_of_fdt_raw_init7` at `0x01cb9e98`. The descriptor contains a pointer to CFI veneer `0x011f2360`, which branches to `of_fdt_raw_init`. `of_fdt_raw_init(void)` verifies the CRC and stores `fdt_totalsize(initial_boot_params)` at `of_fdt_raw_init.of_fdt_raw_attr` field `+0x10`. The `of_fdt_raw_read(filp, kobj, bin_attr, buf, off, count)` callback copies `count` bytes from `initial_boot_params + off` to `buf`. Thus the observed sysfs size is the initial FDT's exact totalsize, despite the blob bytes being inaccessible in this shell. It does not alone establish the initial FDT physical address or contents. Instruction listing: `early-boot/of-fdt-raw-init-stock-image-disassembly-20261201.s`.

The separate 2026-11-23 live DTB file is 254,206 bytes (`0x3e0fe`), four bytes larger than the current `/sys/firmware/fdt` metadata. Its `/chosen/linux,initrd-start` and `linux,initrd-end` values are `0x51100000` and `0x51fa8594`; the latter equals the same-capture LK start plus logged ramdisk payload size (`0x51100000 + 0x00ea8594`). The payload-end match corroborates the stable boot values across captures, but the four-byte size delta and capture separation prevent treating the 2026-11-23 DTB as the exact current blob.

No source change was justified by this comparison. No build or device write/flash was performed.
