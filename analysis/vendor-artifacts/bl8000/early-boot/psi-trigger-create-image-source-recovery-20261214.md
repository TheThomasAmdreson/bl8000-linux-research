# Factory PSI trigger creation recovery

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory symbol/entry: `psi_trigger_create`, `0xffffff8008299bec`  
Factory body: `0xffffff8008299bec..0xffffff8008299e8f`  
Saved raw+pseudocode export SHA-256: `160c5cb3fb7d96affb8b7ed76136ab1f858067d9a661dddfcd2744e5fc2d87ef`  
Saved xrefs SHA-256: `62dc41dc7cd0c278ac86ac308aeb25001c0a6936fe175642425e895c4598a56a`

## Checked factory behavior

The saved Ghidra export contains raw instructions, pseudocode and three
incoming references (two calls and one data reference). The factory first
rejects the PSI-disabled branch with `-EOPNOTSUPP`. It parses `some %u %u` or
`full %u %u`, derives state as resource index times two plus the SOME/FULL
selector, and rejects state values at or above `PSI_NONIDLE`. The instruction
comparisons establish a 500,000–10,000,000 microsecond window and a nonzero
threshold no greater than the window.

The accepted path allocates a 0x78-byte trigger. It stores the group, state,
and threshold/window converted by 1000 to nanoseconds, zeros the event/window
history fields, initializes the wait queue and kref, then takes
`trigger_lock`. If no `poll_kworker` exists, it creates the `psimon` worker,
sets FIFO priority 1, initializes the group's delayed poll work with the
factory callback, and publishes the worker pointer. It then links the trigger,
lowers `poll_min_period` to the minimum trigger-window/10, increments the
state's trigger count, sets the corresponding `poll_states` bit, and unlocks.
Worker-creation failure frees the new trigger and returns the worker error;
parse/range/state failures return `-EINVAL`, and allocation failure returns
`-ENOMEM`.

The Image's allocation flags are the immediate `0x6000c0`; the source maps
that allocator call to `kmalloc(..., GFP_KERNEL)` using the available BL8000
4.19 API. The Image proves allocation size and control flow, while exact
compiler flag reconstruction remains dependent on the original config/compiler.
No runtime claim is made about a trigger being created or a worker starting.

## Source recovery

Restored `psi_trigger_create()` in active
`sources/linux-4.19.191-stock-reconstruction/kernel/sched/psi.c` at lines
546–611. Names and API shape follow the BL8000 4.19 comparison source; the
validation, object initialization, worker-creation branch, list/state updates,
and error paths were checked against the factory pseudocode and instructions.
Active psi.c SHA-256:
`20ee1194247890489ea27ff1a87832fb8457f887bc1b1daf28c0c2993d36cf94`.

The trigger replacement/write/reporting interfaces and final PSI Kbuild/caller
closure remain open. No build, test, config generation, device run, boot or
flash was performed.
