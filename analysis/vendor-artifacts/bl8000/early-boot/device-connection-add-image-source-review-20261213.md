# Factory MTU3/extcon `device_connection_add()` list insertion — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Image function: API-mapped `device_connection_add`, VA `0xffffff8008890868`,
Image offset `0x00810868`, extent `0xffffff8008890868..0xffffff80088908d3`
(0x6c bytes). Exact factory KALLSYMS name was not found for this wrapper.  
Active source: `drivers/base/devcon.c`, `include/linux/list.h`,
`include/linux/device.h`.

## Evidence

The saved raw listing `device-connection-add-stock-disassembly-20261203.s`
has SHA-256 `ab4069070327d37c10af48ec383454762c2913413e4067e8bc2536ddf09fc84f`.
It shows the direct factory MTK extcon probe call at Image offset `0xb27478`.
Only pseudocode and entry references were missing, so one function was
exported from the saved Ghidra 12.2 project with `-readOnly -noanalysis`;
no Image import, reanalysis or project write was requested. The JSON
`device-connection-add-image-evidence-20261213.json`, SHA-256
`f0b68eb1e1c3b4c80cb4f51fe9825e1ffd8ba4a94d569ac1f6b413bd05f24edd`, contains
27 instructions, pseudocode and three recorded entry refs: the extcon probe,
one other call, and one data ref. This helper identity is mapped from its
caller, ABI and body; it is not presented as an exact KALLSYMS symbol.

## Checked branch and source comparison

The wrapper takes the connection descriptor in `x0`. Its first argument to
the lock helper is the global devcon mutex at `0xffffff8009e295d8`; it then
uses the global list head at `0xffffff8009e295f8`. The list node is
`descriptor+0x20`, consistent with the factory extcon probe's observed
descriptor layout (`endpoint[0]`, `endpoint[1]`, `id`, then `list`).

While holding the mutex, Image loads `head->prev` and calls exact factory
KALLSYMS `__list_add_valid` at `0xffffff8008663b9c` with
`(new=descriptor+0x20, prev=head->prev, next=head)`. If the validator's
boolean result is true, it performs the `list_add_tail` writes: `head->prev =
new`, `new->next = head`, `new->prev = old_prev`, `old_prev->next = new`. If
validation fails, it skips all four stores. It unlocks the mutex on both
branches and returns void.

This matches active `drivers/base/devcon.c::device_connection_add()`:
`mutex_lock(&devcon_lock)`, `list_add_tail(&con->list, &devcon_list)`, unlock.
Active `include/linux/list.h` expands that operation through
`__list_add_valid(new, prev, next)` and performs the same branch and pointer
updates. Both the captured stock config and active candidate defconfig select
`CONFIG_DEBUG_LIST=y`; the Image's nontrivial validator call is independently
directly observed. Lock/unlock targets at
`0xffffff800923e594/0xffffff800923e5e0` are identified in the retained
lock-helper evidence as `mutex_lock`/`mutex_unlock`.

At the extcon callsite this registration precedes `usb_role_switch_get()`.
It creates the dynamic descriptor used by the already-reviewed
`device_connection_find_match()` consumer. The static code path therefore
publishes the intended endpoint pair before lookup; it does not prove probe
success or later membership at runtime.

## Result and limits

No source discrepancy was found in the factory list insertion or lock
behavior. This closes only the `device_connection_add()` wrapper and extcon
call ordering at bounded Image/source scope. The helper's exact vendor symbol
name remains unresolved; Ghidra entry refs are recorded database refs, not a
complete indirect-caller inventory. Runtime extcon probe, successful list
insertion, endpoint-name allocation and role-device match are not asserted.
No configuration generation, build, test, device operation, boot or flash was
performed.
