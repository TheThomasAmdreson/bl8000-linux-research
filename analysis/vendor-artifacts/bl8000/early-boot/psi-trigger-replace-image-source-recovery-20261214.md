# Factory PSI trigger replacement recovery

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory KALLSYMS symbol/entry: `psi_trigger_replace`, `0xffffff800829a130`  
Body: `0xffffff800829a130..0xffffff800829a17f` (20 instructions)  
Saved read-only Ghidra export SHA-256: `4640ca5c837121709629e8e5c9130ab1e31a605ba7cb2e5c2f9f5ae847e8d200`

## Checked factory behavior

Ghidra found an existing Function object and exported raw instructions,
pseudocode and three incoming references from the saved read-only project.
The function reads the previous trigger pointer, then tests the PSI-disabled
state. If disabled, it returns without publishing the replacement. Otherwise
it stores the new pointer with release semantics. If an old trigger existed,
it increments/drops the old trigger's kref through the factory callback at
`0xffffff800829a180` (`psi_trigger_destroy`).

This establishes the branch and pointer/refcount order from the factory Image;
it does not establish that a replacement was called at runtime.

## Source recovery

Restored `psi_trigger_replace(void **trigger_ptr, struct psi_trigger *new)` in
active `sources/linux-4.19.191-stock-reconstruction/kernel/sched/psi.c`. The
source preserves the pre-gate old-pointer read, disabled early return, RCU
publication, and conditional kref release into the already restored destroy
callback. Active psi.c SHA-256:
`e0edd353b95df1dbd43e3ab4c7bac3979ec4959d5a88ba50d16ef33503c7e8bd`.

PSI report/file-operation and scheduler/cgroup/Kbuild source closure remain
open; row 942 and the broader boot audit remain Partial. No build, test, config
generation, device run, boot or flash was performed.
