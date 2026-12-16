# Factory `device_add()` kobject-add failure unwind — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory function: `device_add`, VA `0xffffff800887fad0`, Image offset `0x7ffad0`.  
Call target: `kobject_add`, VA `0xffffff800922c60c`; caller VA `0xffffff800887fcb0`.  
Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/base/core.c`.
Active `core.c` SHA-256: `eb1ee88663ebe01a35ca9b14ba7ce3220a912e948e86aed64c683658eb822f71`.

## Retained evidence

No new Ghidra export was needed. The saved Ghidra JSON
`device-add-image-evidence-20261213.json` (SHA-256
`32e5f5f74686c830da2f2c0ec81be204866242a9b0eace90a1465d23b787ba25`)
already contains the complete raw body, pseudocode, body ranges, and 62
recorded incoming references for `device_add`. The matching text listing is
`device-add-stock-disassembly-20261201.s` (SHA-256
`0e0660dac4f3978d29053a1689690c053a35b3c2bdb70e27202dc800634dbe6c`). The
factory Image identity is the hash above. KALLSYMS resolution of the wrapper
and existing `kobject_add()` review are recorded in
`kobject-add-image-source-review-20261212.md`.

## Checked branch

At `device_add+0x7e0` (`0xffffff800887fca0..0xffffff800887fcb4`), the Image
passes `(dev->kobj, dev->kobj.parent, NULL)` to `kobject_add()`. The call's
return is tested at `0xffffff800887fcb4`: zero continues to post-registration
work; a nonzero error is saved and goes to the pre-registration cleanup path.
That path skips `KOBJ_REMOVE` and `kobject_del()` because the kobject was never
successfully added. It releases any applicable glue-directory reference,
then drops the parent device reference, frees and clears `dev->p`, drops the
original device reference, and returns the original `kobject_add()` errno.
The saved listing shows the conditional glue path at
`0xffffff8008880030..0xffffff800888007c`; the no-glue path joins the common
cleanup at `0xffffff800887fc40`.

This maps to active `device_add()` at `core.c:2563–2574` and its `Error`,
`parent_error`, and `name_error` labels at `core.c:2659–2667`. The active code
obtains `get_glue_dir(dev)` and jumps directly to `Error` on kobject-add
failure, so it does not call `kobject_del()`; `cleanup_glue_dir()` is guarded
by `live_in_glue_dir()`, then parent/private state is released and the errno
is returned. This agrees with the Image control-flow and ownership order.
The factory `get_device_parent()` review establishes that the MTU3 OF device
uses the classless platform-bus parent path; the class glue cleanup therefore
does not apply to that device's normal parent selection.

## Finding and limits

No Image/source discrepancy was found and no source patch was indicated. This
closes the kobject-add caller failure edge only. It does not establish that
`kobject_add()` fails at runtime, prove all nested sysfs/kernfs error paths,
or establish compiled-object parity. Recorded incoming references are the
Ghidra project's references, not proof against computed call targets. Static
audit only; no build, test, config generation, device operation, boot, or
flash was performed.
