# Stock `start_kernel` and `rest_init` handoff

Date: 2026-12-01  
Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`; `start_kernel` KALLSYMS address `0xffffff8009c2a5e8`, Image offset `0x01baa5e8`.

## Scope and method

Decoded the complete contiguous `start_kernel` body from the saved Image using the existing ELF byte wrapper `/tmp/bl8000-vendor-kernel.elf` and `llvm-objdump`. The listing covers Image offsets `0x01baa5e8..0x01baa943`; the next KALLSYMS symbol is `setup_command_line` at `0x01baa944`. The wrapper's `.data` section maps Image offset 0 at VMA 0; listing addresses are Image offsets, not full kernel VAs. Symbol targets were resolved from the Image's 168,096-entry KALLSYMS table using `analysis/scripts/extract_bl8000_kallsyms.py`; its marker validation passes. The raw listing is `start-kernel-stock-image-disassembly-20261201.s`; target lookup record is `start-kernel-call-target-symbols-20261201.txt`.

REA `analyze_function(start_kernel)` on this same Image did not return a dossier: the host tool call timed out after 450 seconds. The findings below use direct instruction decoding, exact KALLSYMS matches and checked neighboring function addresses. The call/source reconciliation is Image-specific; absent direct calls are not automatically treated as absent source semantics until checked against config and inline/stub code.

## Directly resolved callsites in the entry slice

| Image offset / call target | Exact KALLSYMS symbol | Source-level correspondence in `init/main.c` | Finding |
|---|---|---|---|
| `0x01baa610 → 0x01bacdb0` | `smp_setup_processor_id` | `smp_setup_processor_id()` | Exact direct call before interrupts are disabled. |
| `0x01baa614 → 0x01bbab90` | `cgroup_init_early` | `cgroup_init_early()` | Exact direct call before `local_irq_disable`. |
| `0x01baa628 → 0x01bb1bf4` | `boot_cpu_init` | `boot_cpu_init()` | Exact direct call after `DAIFSet` masks IRQs. |
| `0x01baa644 → 0x01bacf10` | `setup_arch` | `setup_arch(&command_line)` | Exact call; the caller passes the address of its command-line pointer in x0. |
| `0x01baa654 → 0x01baa944` | `setup_command_line` | `setup_command_line(command_line)` | Exact KALLSYMS entry and call. |
| `0x01baa674 → 0x01bc4108` | `setup_per_cpu_areas` | `setup_per_cpu_areas()` | Exact direct call. |
| `0x01baa678 → 0x01bae7c0` | `smp_prepare_boot_cpu` | `smp_prepare_boot_cpu()` | Exact direct call. |
| `0x01baa67c → 0x01bb1c80` | `boot_cpu_hotplug_init` | `boot_cpu_hotplug_init()` | Exact direct call. |
| `0x01baa684 → 0x011bbff4` | `build_all_zonelists` | `build_all_zonelists(NULL)` | Exact call; preceding instruction sets x0 to zero. |
| `0x01baa688 → 0x01bc139c` | `page_alloc_init` | `page_alloc_init()` | Exact direct call. |
| `0x01baa73c → 0x01bb6c0c` | `setup_log_buf` | `setup_log_buf(0)` | Exact call; preceding instruction sets w0 to zero. |
| `0x01baa740 → 0x01bc8b84` | `vfs_caches_init_early` | `vfs_caches_init_early()` | Exact direct call. |
| `0x01baa744 → 0x01bb2f34` | `sort_main_extable` | `sort_main_extable()` | Exact direct call. |
| `0x01baa754 → 0x01baabac` | `mm_init` | `mm_init()` | Exact direct call. |
| `0x01baa758 → 0x01bbc7b0` | `early_trace_init` | `early_trace_init()` | Exact direct call immediately after `mm_init` in this build. |
| `0x01baa75c → 0x01bb5aac` | `sched_init` | `sched_init()` | Exact direct call. |
| `0x01baa78c → 0x01c1b2a8` | `radix_tree_init` | `radix_tree_init()` | Exact direct call after the IRQ-disabled/preemption checks. |
| `0x01baa790 → 0x01bb6358` | `housekeeping_init` | `housekeeping_init()` | Exact direct call. |
| `0x01baa794 → 0x01bb290c` | `workqueue_init_early` | `workqueue_init_early()` | Exact direct call. |
| `0x01baa798 → 0x01bb7bc4` | `rcu_init` | `rcu_init()` | Exact direct call. |
| `0x01baa7b0 → 0x01bb7694` | `early_irq_init` | `early_irq_init()` | Exact direct call. |
| `0x01baa7b4 → 0x01bac8c8` | `init_IRQ` | `init_IRQ()` | Exact direct call. |
| `0x01baa7b8 → 0x01bb9eb0` | `tick_broadcast_init` | Source `tick_init()` calls `tick_broadcast_init()` and `tick_nohz_init()` | Clang inlines the small `tick_init` wrapper into `start_kernel`, leaving its `tick_broadcast_init` call direct; the wrapper also remains as an out-of-line symbol for other callers. The `tick_nohz_init` call is an inline stub because factory `CONFIG_NO_HZ_FULL` is unset (while `NO_HZ_COMMON=y`); this reconciles the missing direct target. |
| `0x01baa7bc → 0x01bb946c` | `init_timers` | `init_timers()` | Exact direct call. |
| `0x01baa7c0 → 0x01bb9560` | `hrtimers_init` | `hrtimers_init()` | Exact direct call. |
| `0x01baa7c4 → 0x01bb1eb4` | `softirq_init` | `softirq_init()` | Exact direct call. |
| `0x01baa7c8 → 0x01bb95c0` | `timekeeping_init` | `timekeeping_init()` | Exact direct call. |
| `0x01baa814 → 0x01bad770` | `time_init` | `time_init()` | Exact direct call after a stack-canary setup block. |
| `0x01baa818 → 0x01bbfb04` | `profile_init` | `profile_init()` | Exact direct call. |
| `0x01baa820 → 0x01bba408` | `call_function_init` | `call_function_init()` | Exact direct call. |
| `0x01baa7b0..0x01baa7c8` | Above exact names | `early_irq_init`, `init_IRQ`, tick/timer/softirq/timekeeping setup | Call order in this Image agrees with the 4.19 source order for these resolved operations. |
| `0x01baa844 → 0x01bb6fa8` | `console_init` | `console_init()` | Exact direct call after `DAIFClr`; IRQs are re-enabled immediately before this call. |
| `0x01baa92c → 0x011bb638` | `rest_init` | `rest_init()` | Exact final direct call in `start_kernel`; control leaves bootstrap for kernel threads/idle path. The following branch-target block at `0x01baa930` is the earlier `panic_later` error arm, not ordinary post-`rest_init` flow. |

Other direct targets in this range resolve to helpers such as `printk`, `parse_args`, `strlen`, `find_last_bit`, and `add_device_randomness`. The final body after `console_init` resolves `setup_per_cpu_pageset`, `sched_clock_init`, `calibrate_delay`, `pid_idr_init`, `anon_vma_init`, `cred_init`, `fork_init`, `proc_caches_init`, `uts_ns_init`, `buffer_init`, `key_init`, `security_init`, `vfs_caches_init`, `pagecache_init`, `signals_init`, `seq_file_init`, `proc_root_init`, `nsfs_init`, `cpuset_init`, `cgroup_init`, `taskstats_init_early`, `arch_post_acpi_subsys_init`, and `rest_init` to exact KALLSYMS entries. Config-dependent no-ops/inline paths and the conditional late-init callback are described below; this now closes the contiguous `start_kernel`→`rest_init` source path, while boot-system/initcall runtime evidence remains a separate requirement.

## Post-console path, initrd guard, and panic arm

- At `0x01baa848`, the code loads `panic_later` from VA `0xffffff800a0e11c8`; nonzero branches to the panic-format arm at `0x01baa930`. The arm passes `panic_param` and format string to `panic` (target VA `0xffffff800822c4f8`). This is the source `if (panic_later) panic(...)` check.
- If that guard is clear, the direct call at `0x01baa854` targets KALLSYMS `mem_encrypt_init` at `0x01baa5e4`; its exact body is a single `ret` in this Image.
- The next code reads `initrd_start` at VA `0xffffff800a0e1218`; null skips the check. Non-null plus `initrd_below_start_ok == 0` (VA `0xffffff800a0e1228`) enters the PFN comparison against `min_low_pfn` (VA `0xffffff800a1725a0`). If initrd is below the low-memory boundary, the Image prints the disable message and stores zero back to `initrd_start`; otherwise it continues unchanged. This matches the guarded `CONFIG_BLK_DEV_INITRD` source block.
- `setup_per_cpu_pageset` is a direct call. With stock `CONFIG_NUMA=n`, `numa_policy_init` compiles away. A pointer guard at `0x01baa8c4..0x01baa8d0` tests the KALLSYMS data symbol `late_time_init` at VA `0xffffff8009d29278` and calls through `blr x8` only if the pointer is nonzero; then the path calls `sched_clock_init` and `calibrate_delay`. Do not assume the function pointer's runtime value from the Image alone.
- The code has no direct call to `lockdep_init` or `locking_selftest`; stock config leaves `DEBUG_LOCKING_API_SELFTESTS` and lockdep-specific options unset. There is no direct call to `kmemleak_init` with `CONFIG_DEBUG_KMEMLEAK` unset, nor `debug_objects_mem_init` with `CONFIG_DEBUG_OBJECTS` unset. These are configuration-conditioned source paths, not missing implementations.
- The final calls at `0x01baa920/924/928/92c` map respectively to `cgroup_init`, `taskstats_init_early`, `arch_post_acpi_subsys_init` (a one-instruction `ret` stub at `0x01baa5dc`), and `rest_init`. ACPI/SFI source calls are absent from this path with no enabled ACPI/SFI config evidence. The `rest_init` edge and initcall dispatcher are independently reconciled in `initcall-reconstruction-review-20261201.md`.

The resolved direct calls agree with the early ordering in the available 4.19 `init/main.c`. `setup_arch` receives `&command_line` in x0; `build_all_zonelists` and `setup_log_buf` each receive zero in x0. `ftrace_init()` has no direct call; stock `CONFIG_FUNCTION_TRACER=n`, so the header-provided inline stub explains the source call even though `CONFIG_FTRACE=y`. The tick wrapper's inlined call and disabled `NO_HZ_FULL` stub are reconciled above.

Runtime cross-check: current stock Android `bootprof.txt` records bootprof `ON` at 5.242 ms, `Kernel_init_done` from `1-swapper/0` at 2393.267 ms, then PID 451 `init` begins `INIT:early-init` at 3644.509 ms. The matching capture's `cmdline.txt` has neither `rdinit=` nor `init=`, and `bootconfig.txt` records `/proc/bootconfig` absent. The source therefore selects its default `/init` ramdisk command unless the unobserved input state changed those parser globals some other way; successful Android init is consistent with `/init` being accessible and executed. The capture does not contain a direct `ksys_access` result or `run_init_process` printk, so label exact `/init` branch execution as a strong source/runtime inference rather than direct syscall proof. Details: `early-boot/bootprof-initcall-stock-review-20261201.md` and `bootprof-log-boot-stock-function-review-20261201.md`.

## `rest_init` scheduling handoff

The exact `rest_init` body is bounded by KALLSYMS at Image offsets `0x011bb638..0x011bb707`; the next symbol at `0x011bb708` is `kernel_init$6a96ebcf7d500e87eadbdfe89d9a1066`. The raw listing is `rest-init-stock-image-disassembly-20261201.s`. This function is `__ref`/non-init code, matching the source comment that protects the boot idle thread from `free_initmem()` races.

| Image offset | Exact target / data | Reconstructed operation |
|---|---|---|
| `0x011bb644` | `rcu_scheduler_starting` VA `0xffffff80082bfe58` | Marks the RCU scheduler transition before creating tasks. |
| `0x011bb658` | `kernel_thread` VA `0xffffff800822bb08`; x0 is `kernel_init.cfi_jt` at `0x011e63f4`, x1 is NULL, x2 is `0x200` | Creates PID 1 using `kernel_init` and `CLONE_FS`. |
| `0x011bb660/6ac` | `__rcu_read_lock` / `__rcu_read_unlock`, VAs `0xffffff80082c0a54/0xffffff80082c0a68` | Bracket task lookup and CPU-affinity update. |
| `0x011bb674` | `find_task_by_pid_ns` VA `0xffffff80082554d8`; x0 is returned PID, x1 points to `init_pid_ns` | Finds the just-created init task. |
| `0x011bb6a8` | `set_cpus_allowed_ptr.cfi_jt` VA `0xffffff800924f8b4` | Applies the boot-CPU cpumask to PID 1. The CFI jump-table entry resolves to the ordinary `set_cpus_allowed_ptr` implementation; this is a CFI veneer, not an unrelated wireless callsite. |
| `0x011bb6c0` | `kernel_thread` VA `0xffffff800822bb08`; x0 is `kthreadd.cfi_jt` at `0x011e6498`, x1 is NULL, x2 is `0x600` | Creates `kthreadd` with `CLONE_FS | CLONE_FILES`. |
| `0x011bb6d4` | `find_task_by_pid_ns` | Resolves the new kthreadd PID; the resulting task pointer is stored in global `kthreadd_task` at VA `0xffffff800a0e2a78`. |
| `0x011bb6f4` | Store `1` to `system_state` | Sets `SYSTEM_SCHEDULING` after both kernel threads exist. |
| `0x011bb6f8` | `complete` VA `0xffffff800828ccc0`, argument `&kthreadd_done` at VA `0xffffff8009d29280` | Releases PID 1 from its wait in `kernel_init_freeable`; it can now proceed with blocking setup. |
| `0x011bb6fc` | `schedule_preempt_disabled` (target `0x011bd420`) | Ensures the boot idle thread schedules at least once. |
| `0x011bb704` | `cpu_startup_entry` VA `0xffffff80082719fc`, x0=`0xd0` (`CPUHP_ONLINE`) | Enters the CPU idle loop on the boot CPU. |

This establishes the static source-level handoff `start_kernel → rest_init → {kernel_init, kthreadd} → boot CPU idle`, and the synchronization point by which PID 1 is allowed to start `kernel_init_freeable`. It does not prove that either thread ran successfully on every historical candidate boot.

## `kernel_init_freeable`: wait release, SMP and initcalls

The exact Image body is at `0x01baaf50..0x01bab077`; next KALLSYMS entry is `do_pre_smp_initcalls` at `0x01bab078`. Full bounded decode: `kernel-init-freeable-stock-image-disassembly-20261201.s`.

1. At `0x01baaf68`, exact `wait_for_completion` (VA `0xffffff800923e218`) receives `&kthreadd_done` (VA `0xffffff8009d29280`). This is the counterpart to `complete(&kthreadd_done)` in `rest_init`.
2. The code sets global `gfp_allowed_mask` to `0x017fffff` (`__GFP_BITS_MASK`) and copies the `N_MEMORY` node mask into the current task's memory-allowed field. The latter is compiler-inlined: the Image shows a raw spin lock/unlock pair and stores through task-relative offsets `+0x8f8/+0x900`; treat these as observed offsets, not independently type-proven field names. The current-task pointer comes from `SP_EL0`.
3. It derives `cad_pid` from the current task, then exact direct calls perform `smp_prepare_cpus(setup_max_cpus)` (`0x01baea80`), `workqueue_init()` (`0x01bb2c68`) and `init_mm_internals()` (`0x01bc25bc`).
4. At `0x01baafe8`, the caller invokes exact `do_pre_smp_initcalls` (`0x01bab078`); it then calls `smp_init` (`0x01bba5e4`), `sched_init_smp` (`0x01bb59e0`), `page_alloc_init_late` (`0x01bc0c8c`) and `do_basic_setup` (`0x01bab1b0`). `lockup_detector_init()` is a source call, but the factory config has `CONFIG_SOFTLOCKUP_DETECTOR` unset and the matching header path provides an inline no-op. `page_ext_init()` has no direct call in this binary; factory config has `CONFIG_PAGE_EXTENSION` unset, consistent with the compiled source path.
5. `do_pre_smp_initcalls` walks the exact pre-SMP callback range already recorded in `initcall-descriptor-callbacks-20261201.md`; `do_basic_setup` then dispatches levels 0–7 through the previously audited `do_initcall_level` loop.
6. After `do_basic_setup`, this body calls `ksys_open("/dev/console", O_RDWR, 0)`, duplicates fd 0 twice, defaults `ramdisk_execute_command` to `"/init"` when unset, tests that path, and calls `prepare_namespace()` (`0x01bab9c8`) if `/init` is inaccessible. Current stock cmdline has no `rdinit=`/`init=` and the same boot reaches Android init, supporting the default `/init` route; direct `ksys_access` result remains unobserved.

This statically reconstructs the central pre-userspace order `kthreadd_done → SMP preparation → workqueue/MM → pre-SMP initcalls → SMP scheduler → late page allocator → normal initcalls → console/root selection`. The post-initmem/init selection path is decoded in the following section; per-driver probe/defer closure remains open.

## `kernel_init`: initmem teardown and user-init selection

Exact Image body: `0x011bb708..0x011bb9af`; next KALLSYMS symbol `_cpu_down` begins at `0x011bb9b0`. Raw listing: `kernel-init-stock-image-disassembly-20261201.s`.

- Entry at `0x011bb718` calls `kernel_init_freeable`. After it returns, x0=`-1`, x1=NULL and the call at `0x011bb724` resolves to `async_synchronize_cookie_domain` (VA `0xffffff800825c8ec`), the inlined `async_synchronize_full()` path. The call at `0x011bb728` resolves exactly to `free_initmem` (VA `0xffffff8008222868`). No separate ftrace-initmem or jump-label-initmem call appears in this Image; these source hooks require stock-config/inline explanation.
- The read-only branch uses `rodata_enabled`. With stock `CONFIG_STRICT_KERNEL_RWX=y`, if enabled it calls the RCU barrier implementation then `mark_rodata_ro` (VA `0xffffff8008223820`); otherwise it prints the disabled message. There is no direct `rodata_test` call, consistent with `CONFIG_DEBUG_RODATA_TEST=n` and the inline stub. The matching stock cmdline has no `rodata=` override, so the source default `true` selects the protection arm; dmesg has no false-arm message, but there is no success printk, so runtime completion of page protection is not directly evidenced. See `strict-kernel-rwx-stock-branch-review-20261201.md`.
- The source calls `ftrace_free_init_mem()` and `jump_label_invalidate_initmem()`, but stock `CONFIG_DYNAMIC_FTRACE` is unset and `CONFIG_JUMP_LABEL=n`; both headers provide inline no-op paths. `pti_finalize()` is also an inline no-op because generic `CONFIG_PAGE_TABLE_ISOLATION` is unset, and `numa_default_policy()` is inline with `CONFIG_NUMA=n`. Their missing direct calls are therefore config-reconciled, not unresolved Image gaps.
- The body stores `SYSTEM_RUNNING` (2), then calls `rcu_end_inkernel_boot` (VA `0xffffff80082ba834`). This call order agrees with source after the config-disabled hooks are compiled out.
- At `0x011bb770`, it calls exact KALLSYMS `bootprof_log_boot` (VA `0xffffff8008a3e128`) with x0 pointing to the Image string at offset `0x18aa548`: `"Kernel_init_done"`. Factory config has `CONFIG_MTPROF=y`. The early initcall descriptor at `0x01cb7fb0` runs `init_bootprof_buf` from a CFI stub, allocates the first log buffer, reads bootprof DT fields, and turns logging on before SMP; current stock bootprof `ON` at 5.242 ms corroborates this. The reconstruction now has the call, MediaTek ABI header, focused `bootprof.c` implementation, and MTPROF Kconfig/Makefile wiring. The implementation was recovered from the available BL8000 source candidate and focused control flow/constants were compared with the exact Image; full instruction parity for all profiler entry points and full config integration remain open. Details: `bootprof-log-boot-stock-function-review-20261201.md`, `bootprof-initcall-stock-review-20261201.md`, and their raw listings.
- The function then checks `ramdisk_execute_command` (Image data offset `0x020611e0`) and, when non-null, invokes `run_init_process`. If that fails, it logs the error and continues. Next it checks explicit `execute_command` (data offset `0x020611d8`); failure there panics with `Requested init %s failed`.
- With neither override, exact Image strings/calls implement the source order `/sbin/init`, `/etc/init`, `/bin/init`, `/bin/sh`; each attempt logs `Run %s as init process`, obtains a kernel filename (`getname_kernel`, exact VA `0xffffff800841724c`) and calls `do_execve` (exact VA `0xffffff8008414b54`). Existing-file execution errors are logged; `-ENOENT` advances to the next candidate. If all fail, the terminal `No working init found...` panic path is present. The captured stock command line has no `rdinit=`/`init=`, and Android init markers follow. Static inspection of retained `backups/boot/boot_a.img` confirms its matching ramdisk has executable root `/init` (`0750`, root:root); identity limits are recorded in `stock-boot-ramdisk-init-entry-20261202.md` because this backup is Magisk-modified, not a proven factory-clean image. The actual `ksys_access` result and exact image provenance for the 2026-11-30 boot remain unobserved.

This closes the static scheduler-to-userspace control-flow shape through the final panic/exec paths and resolves the stock `rodata_enabled` branch from config plus cmdline. The retained boot ramdisk supplies concrete support for the default `/init` path, but the exact factory image provenance and runtime syscall result remain unproven. Source reconstruction and whole boot audit remain open: full bootprof subsystem parity, direct runtime completion of page protection, candidate input/branch attribution, and boot-critical driver config/DT/defer closure.

## Runtime context and next checks

The saved ordinary stock LK log passes `initcall_debug=1` in its generated kernel command line. This is a boot-argument fact, not proof of all initcall results. The current static slice reaches `console_init`; exact UART-console registration/output timing is separately audited in `reconstruction-notes.md` and `vendor-kallsyms-console-20261130.txt`.

The bootprof initcall/probe/platform-device callsites are now recovered in the reconstruction and compared with exact Image direct-call sites; the proc writer/show bodies have bounded Image listings. Remaining bootprof work is full callsite/config/source closure and unreviewed trace/module paths. Continue with exact current-stock ramdisk/access branch as retained inputs allow, then boot-critical source/config/DT/defer dependencies and LK→kernel watchdog attribution. Do not build, boot, reboot, or flash as an audit shortcut.
