# Stock bootprof initcall and enabled-state review

Exact Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Raw listing: `bootprof-initcall-stock-image-disassembly-20261201.s`

## Callback registration and entry

The exact initcall descriptor at Image data offset `0x01cb7fb0` is `__initcall_180_514_init_bootprof_bufearly`, callback value `0xffffff80092718ec` (Image offset `0x011f18ec`). This is a CFI stub whose single instruction branches to the exact body `init_bootprof_buf` at VA `0xffffff8009c6ad60` (Image `0x01bead60`). It sits in the `early` callback range, so it runs from `do_pre_smp_initcalls` before SMP bring-up and before `kernel_init`.

The adjacent exact KALLSYMS function `init_boot_prof` begins at VA `0xffffff8009c6aefc` (Image `0x01beaefc`); its `device_initcall` descriptor is `__initcall_181_515_init_boot_prof6` at data offset `0x01cb9008`. It creates the `/proc/bootprof` entry. That proc endpoint is separate from enabling the logging path.

## `init_bootprof_buf` behavior

Direct Image decode shows:

1. It zeroes the 12-entry `bootprof` chunk pointer table at Image data offset `0x021a25f0` (`0x60` bytes).
2. It allocates the first 80-record chunk (`0x780` bytes) and stores it in table slot 0. The call resolves to `kmem_cache_alloc_trace`; its arguments/size match `kcalloc(80, sizeof(struct log_t))` from the BL8000 source candidate.
3. If allocation succeeds, it finds the Device Tree node named `bootprof` (`of_find_node_by_name`, exact VA `0xffffff8008e7046c`) and requests `pl_t`, `lk_t`, and `lk_logo_t` values with three calls through `of_property_read_variable_u32_array` (VA `0xffffff8008e73970`). It prints the collected values/status.
4. It reads the global `enabled` byte at Image offset `0x021a25e0`. When currently off, it reads `sched_clock`, prints the bootprof `ON` timestamp, sets `enabled=1`, and records `timestamp_on` at data offset `0x021a2650`. If allocation failed, it skips activation and returns zero, matching the source's fail label.

The compiled behavior matches the built-in (`#ifndef MODULE`) branch of the copied BL8000 `bootprof.c`: `early_initcall(init_bootprof_buf)` calls `bootprof_bootloader()` and `mt_bootprof_switch(1)`. Stock config enables `CONFIG_MTPROF=y`; no module-specific path is needed.

## Runtime correlation

The current stock capture `diagnostics/android-stock-boot-20261130/bootprof.txt` starts with `5.242461 ms : ON`, and records `Kernel_init_done` at `2393.267082 ms`. This independently corroborates that, in the captured stock boot, the early initializer enabled logging before the `kernel_init` marker call. PID 451 `init` markers follow at 3644 ms. This runtime capture is not to be conflated with historical pstore records or #103 candidate boots.

This closes the bootprof initialization dependency for the decoded `Kernel_init_done` marker path. The remaining boot audit still includes full bootprof peripheral callsite parity, exact branch/input attribution, and boot-critical source/config/DT/defer closure. See `bootprof-log-boot-stock-function-review-20261201.md` and `start-kernel-entry-audit-20261201.md`.
