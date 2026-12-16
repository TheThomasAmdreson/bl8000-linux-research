# Factory MTU3/extcon `device_connection_remove()` list unlink — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Image function: API-mapped `device_connection_remove`, VA
`0xffffff80088908d4`, Image offset `0x008108d4`, extent
`0xffffff80088908d4..0xffffff800889092f` (0x5c bytes). Exact factory KALLSYMS
name was not found for this wrapper.  
Active source: `drivers/base/devcon.c`, `include/linux/list.h`.

## Evidence

The saved factory extcon remove listing
`extcon-lifecycle-remove-shutdown-stock-disassembly-20261205.s` has SHA-256
`0125f4467d9b17b9e45c92463a8ff9033b764c8266abb0d7d24daf91c158cbf5` and
records its call at `0xffffff8008ba7ad0`. Pseudocode/xrefs were missing for
the callee, so one function was exported from saved Ghidra 12.2 project
`bl8000-vendor-4.19-corrected` with `-readOnly -noanalysis`; no Image import,
analysis or project write was requested. Export
`device-connection-remove-image-evidence-20261213.json`, SHA-256
`819cb3bc95c7a86dfa2c9f6bb86ce3d9cb8a97db17fcff312bacc91e054f3ebc`, has 23
instructions, pseudocode and three recorded entry refs: extcon remove, one
other call and one data ref. The wrapper identity is mapped by caller, ABI and
body rather than claimed as exact KALLSYMS.

## Checked branch and source comparison

The wrapper receives `struct device_connection *` in `x0`, locks the same
global mutex used by `device_connection_add()`, and passes `con->list` at
`con+0x20` to exact factory KALLSYMS `__list_del_entry_valid` at
`0xffffff8008663c64`. When validation succeeds, it unlinks the entry by
writing `next->prev = prev` and `prev->next = next`. It then poisons the
removed entry's next and prev fields with `LIST_POISON1`/`LIST_POISON2` values
and unlocks. The poison stores follow the conditional unlink and occur on
either validator result.

Active `device_connection_remove()` locks `devcon_lock`, calls
`list_del(&con->list)`, and unlocks. With active `CONFIG_DEBUG_LIST=y`,
`list_del()` calls `__list_del_entry_valid()`, skips neighbor updates on a
false result, then writes both poison values after the validation helper
returns. This matches the Image's tested branch and unconditional poisoning.
The extcon remove wrapper separately checks `dev_conn.id` before calling this
function; its complete bounded behavior is recorded in
`extcon-notifier-work-lifetime-source-review-20261205.md`.

## Result and limits

No source discrepancy was found in the list unlink, debug validation gate,
poisoning or mutex order. Together with
`device-connection-add-image-source-review-20261213.md`, this closes the
bounded factory add/remove operations for the dynamic extcon-to-MTU3
role-switch descriptor. It does not prove runtime probe/removal, global list
membership, endpoint-name allocation success, matching role-class state,
validator internals, indirect callers, or compiled-object parity. No
configuration generation, build, test, device operation, boot or flash was
performed.
