# Factory `device_add()` `get_device_parent()` error unwind — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory function: `device_add`, VA `0xffffff800887fad0`; helper `get_device_parent`, VA `0xffffff8008880528`.  
Active source: `drivers/base/core.c`, SHA-256 `eb1ee88663ebe01a35ca9b14ba7ce3220a912e948e86aed64c683658eb822f71`.

## Retained evidence

No Ghidra export was needed. The saved read-only function export
`device-add-image-evidence-20261213.json` (SHA-256
`32e5f5f74686c830da2f2c0ec81be204866242a9b0eace90a1465d23b787ba25`) contains the full raw body,
pseudocode and entry references. The accompanying full Image listing
`device-add-stock-disassembly-20261201.s` has SHA-256
`0e0660dac4f3978d29053a1689690c053a35b3c2bdb70e27202dc800634dbe6c`. The selected call/return and
cleanup instructions are at Image offsets `0x7ffc30..0x7ffc5c` (runtime VAs
`0xffffff800887fc30..0xffffff800887fc5c`). The helper's identity and its
normal classless branch are reviewed in
`get-device-parent-image-source-review-20261212.md`.

## Checked branch

At `0xffffff800887fc30`, the Image calls `get_device_parent(dev, parent)` and
keeps the result. The subsequent `cmn x0, #0xfff` / conditional branch at
`0xffffff800887fc38` distinguishes the `ERR_PTR` range. A non-error result
continues to parent assignment (when non-NULL), NUMA inheritance and
`kobject_add()`. An error pointer bypasses `kobject_add()` and enters the common
error exit: the Image extracts/returns the encoded errno, drops the acquired
parent-device reference when one exists, frees `dev->p`, clears that pointer,
and drops the original device reference. No `KOBJ_REMOVE` or `kobject_del()`
is issued because registration has not started.

This maps directly to active `device_add()` in `drivers/base/core.c:2552–2559`
and labels `parent_error` / `name_error` at `2663–2668`: `IS_ERR(kobj)` saves
`PTR_ERR(kobj)` then jumps to `parent_error`; that path puts `parent`, falls
through to freeing and clearing `dev->p`, then returns through `done` after
releasing the `device_add()` reference. The branch order and errno/ownership
cleanup match at bounded caller-control-flow scope. No source discrepancy or
patch was found.

## Limits

This closes the caller's `ERR_PTR` handling only. It does not re-audit every
failure origin inside `get_device_parent()`/`class_dir_create_and_add()`, and
it does not claim that the factory MTU3 classless platform-parent route can
produce this error: the separate helper/FDT construction review places that
route on its classless branch. It also does not establish a runtime failure,
compiled-object parity, or computed-reference completeness. No #103 evidence
was used. Static only; no build, test, config generation, device access, boot,
or flash.
