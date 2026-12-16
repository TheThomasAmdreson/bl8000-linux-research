# Factory USB MTP and rawbulk bind callback recovery — initial static pass

## Artifact identity and boundaries

The disassembly comes from the exact factory Image at SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`, mapped
at `0xffffff8008080000`. Function starts and adjacent KALLSYMS boundaries:

| Function | Start | Following symbol / exclusive boundary | Bytes |
|---|---:|---:|---:|
| `rawbulk_function_bind` | `0xffffff8008ba950c` | `rawbulk_auto_reconnect` at `0xffffff8008ba96a8` | `0x19c` |
| `mtp_function_bind$58af90fc0c3594fa313504a44e53f55e` | `0xffffff8008cf7b94` | `mtp_function_unbind$58af90fc0c3594fa313504a44e53f55e` at `0xffffff8008cf835c` | `0x7c8` |

Bounded raw listings are retained in `rawbulk-function-bind-stock-20261205.s`
and `mtp-function-bind-stock-20261205.s`. The `usb_add_function()` CFI
allowlist target map is `usb-add-function-cfi-bind-targets-20261205.txt`.

## `rawbulk_function_bind`: observed structure and calls

ABI follows the composite callback: `x0=config`, `x1=function`. The function
reads a global rawbulk configuration/index and rejects values `>= 3` through
the logging/error path. It calls `usb_interface_id(config,function)` and
returns that error if negative. It then obtains two endpoint objects through
the factory `usb_ep_autoconfig` CFI thunk, records endpoint references in the
private function object, and calls `usb_assign_descriptors()` with a descriptor
table. If endpoint selection fails it returns `-ENOMEM`; descriptor copying
failure reaches cleanup. It allocates endpoint requests using the function's
endpoint context and `GFP_KERNEL`, links request/context objects, then calls
`rawbulk_bind_function()` at `0xffffff8008bac970` to finish binding. The
callback returns the observed helper result or the corresponding negative
error, and frees the first request if allocating the second one fails.

Directly resolved helpers include `usb_interface_id`, `usb_ep_autoconfig`,
`usb_copy_descriptors`, `usb_ep_alloc_request`, `usb_ep_free_request`,
`rawbulk_bind_function`, and `printk`. The exact private object type, descriptor
contents, endpoint direction/transfer attributes, and `rawbulk_bind_function`
side effects still need their own bounded Image/source analysis. No source
implementation for this USB gadget callback was found in the inspected local
trees. CCCI `rawbulk_push_upstream_buffer()` is unrelated.

Follow-up on `rawbulk_bind_function()` at `0xffffff8008bac970` (bounded to
`rawbulk_unbind_function` at `0xffffff8008baca44`) provides a concrete object
map. Its five arguments are consumed as `index`, `private`, `endpoint A`,
`endpoint B`, and `context`. It rejects an index above 7 with `-ENODEV`,
validates required pointers with `-EINVAL`, addresses a global table with
`0x238`-byte entries, and stores the endpoint/private/context pointers at
entry offsets `+0x40`, `+0x70`, `+0x90`, and `+0x50`. It also links a global
object-list field and returns 0 after registration. This is direct instruction
evidence; exact C types, table ownership, and synchronization are still open.
Raw bounded listing: `rawbulk-bind-function-stock-20261205.s`.

Follow-up read-only Ghidra export recovered `rawbulk_unbind_function` at
`0xffffff8008baca44` and its `rawbulk_stop_transactions` helper at
`0xffffff8008bac124`; pseudocode is retained in
`rawbulk-unbind-pseudocode-20261205.c` and
`rawbulk-unbind-helper-pseudocode-20261205.c`. Unbind validates an index
below 8 and a populated 0x238-byte table slot, calls the stop helper, then
clears the slot's `+0x40` function pointer. It clears the global table's
`+0x8` pointer only when all eight slots' `+0x40` entries are empty.

The stop helper rejects invalid indices and returns early if the per-slot
state word at `+0x38` is already nonzero. Otherwise it locks the slot, sets
state bits 0 and 1, unlocks, stops the USB function at slot `+0x30`, flushes
work at `+0xe8`, cancels two delayed-work objects at `+0x170` and `+0x1e0`,
and wakes waiters at `+0x208`. It walks the upstream list rooted at `+0x60`,
stopping active transactions with `usb_ep_dequeue()` and clearing their
state; then does likewise for the list rooted at `+0x80`. It synchronizes
and moves residual nodes between list heads at `+0xa0` and `+0x88`, clears
state at `+0xd8` under its lock, and calls two final cleanup helpers.
Exact member types, the two list meanings, helper names/source, and whether
all these fields belong to the same enclosing allocation remain open. This
extends teardown coverage; it does not establish that rawbulk is used by the
factory ACM boot route.

## `mtp_function_unbind`: teardown layout evidence

The immediately following factory symbol `mtp_function_unbind` is bounded
`0xffffff8008cf835c..0xffffff8008cf8568` and its listing is retained in
`mtp-function-unbind-stock-20261205.s`. The callback takes the function object
in `x1`, repeatedly locks around two embedded list heads at `function+0x120`
and `function+0x130`, removes each linked node, then frees the associated
request/context using `kfree` and `usb_ep_free_request`. It also frees
request/context members reached through `function+0x188`, `+0x190`, `+0x198`,
and `+0x1a0`; clears state at `+0x110` and `+0xe8`; frees the allocation at
`+0x40`; and zeros the size/state word at `+0x48`. These repeated teardown
operations corroborate that the bind callback builds dynamic list-backed
request state rather than a single flat descriptor object. The cancellation
helper called at the beginning and the exact meanings/types of these fields
remain to be resolved.

## `mtp_function_bind`: observed structure and calls

The function likewise receives `(config,function)`, stores a parent pointer in
the private object, allocates a USB interface ID, and follows a large error-
unwind routine. It obtains strings and multiple endpoint descriptors through
string-ID and endpoint-autoconfiguration helpers; allocates/copies descriptor
arrays; and repeatedly creates MTP requests with `mtp_request_new()` for
several endpoint/direction roles. It uses spinlock helpers while linking list
entries and frees allocated buffers, requests, or endpoint state on failure.
The success path calls `usb_copy_descriptors()` and configures the MTP
function's private descriptor state. Exact roles and descriptor layouts are
not inferred from these first-pass observations alone; confirm them from the
instruction blocks, data references, strings, and sibling `mtp_function_unbind`
before writing source.

Directly resolved helpers include `usb_interface_id`, `usb_string_id`,
`kmem_cache_alloc_trace`, the `usb_ep_autoconfig` CFI thunk,
`mtp_request_new`, `_raw_spin_lock_irqsave`, `_raw_spin_unlock_irqrestore`,
`__list_add_valid`, `__list_del_entry_valid`, `kfree`, `usb_ep_free_request`,
`usb_copy_descriptors`, and logging. The active reconstruction has no
matching `f_mtp` source or `mtp_function_bind` symbol.

## Confidence and remaining work

Function entry addresses, boundaries, and direct call destinations are derived
from exact Image bytes and the decoded factory KALLSYMS table. The prose above
is an initial control/data-flow reading, superseded in scope by the
read-only-Ghidra follow-up `mtp-function-source-recovery-review-20261205.md`,
which recovers the MTP/PTP lifecycle and descriptors in detail. It remains a
function-level recovery, not a complete compilable source reconstruction.
For rawbulk, recover endpoint descriptors, teardown, table ownership, and
Kconfig/Kbuild/runtime selection. For MTP/PTP, continue through workqueue and
char/misc-device paths, exact types, configfs setup, and source/build wiring.
For both functions, determine factory Android-route reachability before
deciding minimal ACM-path scope.

No source implementation was added. No build, test, boot, flash, or device
operation was performed.
