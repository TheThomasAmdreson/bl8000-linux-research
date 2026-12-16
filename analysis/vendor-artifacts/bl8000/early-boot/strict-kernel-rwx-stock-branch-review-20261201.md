# Stock `STRICT_KERNEL_RWX` branch review

## Exact source branch

The factory config has `CONFIG_STRICT_KERNEL_RWX=y` (`diagnostics/android-stock-boot-20261130/kernel-config.txt:631`). In the reconstructed Linux 4.19.191 `init/main.c`, `rodata_enabled` is initialized to `true` under `CONFIG_STRICT_KERNEL_RWX || CONFIG_STRICT_MODULE_RWX`; only a `rodata=<bool>` command-line option changes it. `mark_readonly()` calls `rcu_barrier_sched()`, `mark_rodata_ro()`, and `rodata_test()` when true; when false it emits `Kernel memory protection disabled.`

The matching stock command line (`diagnostics/android-stock-boot-20261130/cmdline.txt`) has no `rodata=` token. Thus the source/config/input combination selects the true arm, absent an unobserved mutation before `kernel_init`. The kernel command line is logged in stock dmesg and does not contain that token either.

## Evidence boundary

The captured stock dmesg does not contain the false-arm message `Kernel memory protection disabled.` This is consistent with the true arm but is not direct proof that every page-table write-protection operation completed: this branch has no success printk. No runtime register/page-table capture is available. Therefore record the **selected source branch** as high-confidence, and the **runtime completion of `mark_rodata_ro()`** as not directly observed.

This closes the `rodata_enabled` input-selection ambiguity from the `kernel_init` audit, but does not close general stock-versus-reconstruction source parity or candidate-boot attribution. No build or device operation was performed.
