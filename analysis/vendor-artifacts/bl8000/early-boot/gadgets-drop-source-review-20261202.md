# ConfigFS `gadgets_drop()` source comparison

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Body VA `0xffffff8008cd56b4..0xffffff8008cd56f7`  
Raw listing: `gadgets-drop-stock-disassembly-20261202.s`

The callback receives `group` in `x0` and `item` in `x1`. It first calls
`config_item_put(item)` at `0xffffff80084b8474`, then removes
`dev_attr_state` from the global `android_device` with
`device_remove_file()` at `0xffffff800887f8c4`, and finally calls
`device_destroy(android_device->class, android_device->devt)` at
`0xffffff8008881828`. The direct Image attribute vector is
`{ &dev_attr_state, NULL }`, so this is the one-iteration expansion of the
active `android_device_destroy()` loop. Order and helper arguments match the
source; no additional guard or error branch appears.

This closes the bounded `gadgets_drop()` body only. It does not establish
runtime existence of `android_device` for a particular boot or the
transitive lifetime behavior of configfs references.

No build, test, boot, flash, or device operation was performed.
