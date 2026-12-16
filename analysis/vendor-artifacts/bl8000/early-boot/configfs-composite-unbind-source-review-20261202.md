# ConfigFS composite unbind source comparison

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Function: `configfs_composite_unbind`, VA `0xffffff8008cd7638`, Image offset `0x00c57638`  
Next KALLSYMS function: configfs Android `android_setup`, VA `0xffffff8008cd76e4`  
Raw listing: `configfs-composite-unbind-stock-disassembly-20261202.s`

## Object fields and ordering

The callback receives the gadget in `x0`. It obtains `cdev` from gadget data,
then derives `gadget_info` as `cdev - 0x458`. The stock `gi->spinlock` is at
`gi+0x504` (`cdev+0xac`), and `gi->unbind` is at `gi+0x508` (`cdev+0xb0`).
Under the spinlock, it stores `unbind=1` and releases the lock before any
teardown call. This matches the active source's `spin_lock_irqsave`, flag
store, and `spin_unlock_irqrestore` sequence.

The remainder is ordered as follows:

1. Free global `otg_desc[0]`, then set that pointer to NULL.
2. Call `purge_configs_funcs(gi)`.
3. Call `composite_dev_cleanup(cdev)`.
4. Call `usb_ep_autoconfig_reset(cdev->gadget)`.
5. Reacquire `gi->spinlock`, set `cdev->gadget=NULL`, clear gadget data with
   `set_gadget_data(gadget, NULL)`, then release the lock.

The raw stores and call order agree with
`drivers/usb/gadget/configfs.c::configfs_composite_unbind()`. The `unbind`
flag is set before releasing functions, so setup/reset work can observe the
transition during teardown. `configfs_composite_unbind`'s factory CFI entry
is `0xffffff8009260d00` per exact KALLSYMS; it points to this implementation
through the function-pointer ABI.

Observed direct helper addresses: `0xffffff8009242ba8` and
`0xffffff8009242cec` (spinlock/irq-restore pair by call order),
`0xffffff80083eee54` (free operation), `0xffffff8008cd79dc`
(`purge_configs_funcs`), `0xffffff8008cd3b5c` (`composite_dev_cleanup`), and
`0xffffff8008cd01c0` (`usb_ep_autoconfig_reset`). The latter three identities
are confirmed by the exact KALLSYMS/source call relationships. The gadget
data clear is inlined as pointer stores.

No unbind flag, field offset, teardown ordering, lock boundary, or final
pointer-clear mismatch was found. This closes only the bounded composite
unbind callback; composite bind and broader configfs lifecycle parity remain
open.

No build, test, boot, flash, or device operation was performed.
