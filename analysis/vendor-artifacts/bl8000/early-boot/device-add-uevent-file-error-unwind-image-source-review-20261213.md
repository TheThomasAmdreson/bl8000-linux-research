# Factory `device_add()` initial uevent-file creation failure unwind

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory `device_add()` VA `0xffffff800887fad0`; active source
`drivers/base/core.c`, SHA-256
`eb1ee88663ebe01a35ca9b14ba7ce3220a912e948e86aed64c683658eb822f71`.

## Retained facets

Reused `device-add-image-evidence-20261213.json` (651 instructions,
pseudocode and recorded entry references; SHA-256
`32e5f5f74686c830da2f2c0ec81be204866242a9b0eace90a1465d23b787ba25`) and
`device-add-stock-disassembly-20261201.s` (SHA-256
`0e0660dac4f3978d29053a1689690c053a35b3c2bdb70e27202dc800634dbe6c`). The
saved Ghidra export already contains raw instructions, pseudocode and direct
call/reference information. The selected edge requires no separate data-table
export; `dev_attr_uevent` identity and the `device_add()` call are mapped in
`device-add-platform-notify-and-uevent-image-source-review-20261213.md`.
No Ghidra query was needed.

## Factory branch

After the successful `kobject_add()` path, factory `device_add()` calls
`sysfs_create_file_ns()` at `0xffffff800887fd3c` (`x0=dev kobject`,
`x1=dev_attr_uevent`, `x2=NULL`). It saves the return in `w22`; the
`cbnz w0` at `0xffffff800887fd44` branches on failure to
`0xffffff8008880018`. That block passes action `KOBJ_REMOVE` (`1`) and the
device kobject to the factory CFI entry at `0xffffff80092516fc`, then reaches
`kobject_del()` at `0xffffff800922ce54` from `0xffffff800888002c` and the
common device-add cleanup/return path. This initial failure edge skips the
later class symlink and device-group registration. It also skips the
`device_remove_file(dev, &dev_attr_uevent)` call used only when a later
operation fails after the uevent file was created.

## Active-source comparison

Active `core.c:2577–2579` stores the `device_create_file()` error and jumps to
`attrError` on nonzero return. The `attrError` label at lines 2648–2650 emits
`kobject_uevent(..., KOBJ_REMOVE)`, obtains the glue directory, and calls
`kobject_del()`, before `Error`/`parent_error`/`name_error` release glue,
parent and private state while returning the original error. The preceding
`SymlinkError` label's `device_remove_file(...uevent...)` is bypassed on this
first-file failure. This matches the inspected Image call/branch and cleanup;
no source discrepancy or patch was found.

The established MTU3 OF platform path reaches generic device registration,
but no runtime sysfs allocation failure is inferred. This closes only the
initial-uevent-file error branch of `device_add()`; later registration errors
and lower sysfs/kernfs runtime outcomes remain separate scope. Static only;
no build, test, config generation, device action, boot, or flash.
