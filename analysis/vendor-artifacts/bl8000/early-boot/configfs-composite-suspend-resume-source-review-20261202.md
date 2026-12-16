# ConfigFS composite suspend/resume source comparison

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
`configfs_composite_suspend`: `0xffffff8008cd791c..0xffffff8008cd797b`  
`configfs_composite_resume`: `0xffffff8008cd797c..0xffffff8008cd79db`  
Raw listing: `configfs-composite-suspend-resume-stock-disassembly-20261202.s`

Both callbacks receive the gadget in `x0` and read gadget data (`cdev`) at
`gadget+0x128`. A NULL `cdev` returns immediately. Otherwise each derives
`gi->spinlock` at `cdev+0xac`, saves local interrupt state, rechecks gadget
data while locked, and checks `gi->unbind` at `cdev+0xb0`. If data disappeared
or unbind is active it only unlocks and returns. Otherwise it calls the
corresponding composite callback while holding the lock, then restores the
saved interrupt state and returns.

The suspend body calls `composite_suspend(gadget)` at
`0xffffff8008cd3d14`; the resume body calls `composite_resume(gadget)` at
`0xffffff8008cd3e60`. Both lock-helper call targets and the repeated data
check match the active source. The capture enables `CONFIG_USB_CONFIGFS_UEVENT`,
so these remain the suspend/resume entries in the gadget driver template
while Android-specific setup/reset/disconnect handlers are selected for the
other events.

No NULL handling, lock boundary, unbind guard, helper argument, or callback
selection mismatch was found. This closes only these two wrappers, not the
transitive composite callbacks or complete USB/boot source closure.

No build, test, boot, flash, or device operation was performed.
