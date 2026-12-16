# Android wakeup reason source recovery

Restored kernel/power/wakeup_reason.c and include/linux/wakeup_reason.h using the existing Xiaomi Ruby Android 4.19 comparator. Factory presence established by log_threaded_irq_wakeup_reason at VA 0xffffff80082a65d4, clear_wakeup_reasons at 0xffffff80082a68e0, last_resume_reason_show at 0xffffff80082a6b10, and wakeup_reason_init at 0xffffff8009c36998. Bounded raw assembly confirms capture_reasons fast-exit before lock, abnormal/abort filter, second capture check in threaded logging, and slab-based clearing of both IRQ lists under lock. Full routine-by-routine parity is not established.

Kbuild uses CONFIG_SUSPEND, as Android comparator does; there is no separate factory CONFIG_SUSPEND_WAKEUP_REASON. Existing BL8000 defconfig already has CONFIG_SUSPEND=y, so no synthetic configuration was added. Removed temporary conditional around MT6358 nested IRQ accounting; header supplies standard !CONFIG_SUSPEND no-op declarations.

Generic wakeup-source and suspend abort call sites outside the scope of this change still need restoration where absent. No builds, config generation or device operations.

## Generic PM call sites

Restored suspend clear/abort and device callback abort logging plus wakeup IRQ logging and pending wakeup source text. Image-wide aligned BL scan found log_irq_wakeup_reason in pm_system_irq_wakeup (file 0x81e1fc), and abort logger calls in dpm_prepare (0x81ae38), __device_suspend_noirq (0x81bb9c), __device_suspend_late (0x81c314), __device_suspend (0x81c844), pm_wakeup_pending (0x81e0b0). Suspend abort calls appear at 0x22432c, 0x2247b8, 0x224824, 0x224c38 and pm_suspend 0x225924; clear call at 0x2246ac. Raw decoding of pm_system_irq_wakeup confirms logging occurs in the first wakeup-IRQ branch before publishing IRQ number and requesting wakeup. Comparator provides source placement and strings for the remaining hooks; scan alone does not establish exact full instruction parity. No hook added to process.c: no direct logger caller was found there; freeze failure is recorded in suspend preparation.

The active wakeup source list uses SRCU, so the restored active-name helper uses its existing SRCU lock rather than comparator's RCU lock, and initializes an empty output. Logging passes user-visible source names through a literal %s format. These are explicit integration choices. syscore_suspend logger call at file 0x807764 remains outside the assigned generic PM file scope.

## Syscore completion

Restored syscore_suspend err_out logging in drivers/base/syscore.c. Raw factory at VA 0xffffff8008887754 loads ops->suspend into x1, materializes format address 0xffffff800983622d, and calls log_suspend_abort_reason at 0xffffff8008887764 before the existing printk and unwind. Added the active-name helper declaration to wakeup_reason.h. Includes for IRQ descriptor dereferences and exported symbol macros were made explicit in wakeup_reason.c. No compilation.
