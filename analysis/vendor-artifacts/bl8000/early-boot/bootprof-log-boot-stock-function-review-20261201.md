# Stock `bootprof_log_boot` source reconstruction review

Date: 2026-12-01  
Exact Image: `../vendor-4.19.Image`  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`

## Kernel callsite

In `kernel_init` (Image offset `0x011bb708`, VA `0xffffff800923b708`), callsite `0x011bb770` is a direct `BL` to `bootprof_log_boot` at Image offset `0x009be128`, VA `0xffffff8008a3e128`. The argument is x0=`Image + 0x018aa548`, whose exact NUL-terminated string is `Kernel_init_done`. It occurs after `system_state = SYSTEM_RUNNING` and `rcu_end_inkernel_boot()`, before init-path selection. Factory config has `CONFIG_MTPROF=y` and `CONFIG_MTK_SCHED_MONITOR` disabled.

## Function evidence

The exact function is bounded by KALLSYMS at Image offsets `0x009be128..0x009be313`; raw decode was produced from the byte-identical ELF wrapper. Resolved core targets include `strlen` at `0x0000c880`, `sched_clock` at `0x00261ad4`, `printk` at `0x00227870`, `mutex_lock` at `0x011be594`, `mutex_unlock` at `0x011be5e0`, and allocator paths through `kmem_cache_alloc_trace` / `__kmalloc`.

The decoded body agrees structurally with the BL8000 MediaTek source implementation:

- NULL input logs the null-buffer warning; disabled `enabled` flag returns without recording.
- It computes the string length, reads `sched_clock`, converts to millisecond fields and prints `BOOTPROF:%10lld.%06ld:%s`.
- Under `bootprof_lock`, it caps entries at `12 * 80 = 960`, allocating chunks of 80 `struct log_t` entries (Image allocation size `0x780`, which equals `80 * 24`).
- The global enabled byte is at Image data offset `0x021a25e0`; `log_count` is at `0x021a25e8`; the chunk pointer array begins at `0x021a25f0`. These locations and their use are binary-observed; C object names/layout attribution comes from the source comparison.
- Each record receives timestamp, `current->pid`, task command name, and event string. Failure to allocate the event string disables logging; all exits release the mutex.

## Runtime correlation from the current stock capture

`diagnostics/android-stock-boot-20261130/bootprof.txt` is part of the capture README attributes to the current live Android boot running stock `4.19.191+ #1` (uptime 167 s; `sys.boot_completed=1`). It contains `Kernel_init_done` at 2393.267 ms from `1-swapper/0`, followed by PID 451 `init` markers beginning at 3644.509 ms (`INIT:early-init`, then `INIT:init`). The matching `cmdline.txt` has neither `rdinit=` nor `init=`, and `bootconfig.txt` records `/proc/bootconfig` absent. Source therefore takes the default `/init` ramdisk command unless an unobserved parser-global input overrides it; successful Android userspace is consistent with `/init` accessibility and execution. There is no direct `ksys_access` result or `Run /init as init process` printk in the current capture, so exact `/init` execution remains a strong inference rather than direct syscall-path proof. Historical pstore records must not be substituted for this current run.

The available BL8000 source candidate `sources/bl8000-linux-4.19/drivers/misc/mediatek/mtprof/bootprof.c` contains this implementation, matching the Image strings/constants/control-flow shape. Its SHA-256 is `02698a5970088cea84935e9f3ef91571c30283168f245a73ec72a03d6d14cf74`; it was copied into `sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/mtprof/bootprof.c`. The matching MediaTek header SHA-256 is `132b75043eef090ed390aeaf180f8bf1e0b1238ed424f4bb3d360b6f87da1c73`; the same header was added under the reconstruction tree. The reconstruction also adds the `MTPROF` Kconfig entry and subdirectory Makefile wiring. The files are byte-identical to the available BL8000 candidate source; full instruction-by-instruction parity for every bootprof entry point has not been completed, so this is a source recovery with strong focused binary corroboration, not a claim that the entire profiler subsystem is proven identical.

## Reconstruction changes and remaining checks

The stock reconstruction now includes `linux/bootprof.h`, the `bootprof_log_boot("Kernel_init_done")` call in `init/main.c`, and the MTPROF source/Kconfig/Makefile. The standard stock config enables this built-in path. No build was run. Remaining audit work: compare bootprof init/enable state and other profiler entry points against Image/config, finish source/Kconfig integration review, and attribute the precise init-selection branch from exact boot inputs. See also `start-kernel-entry-audit-20261201.md`.
