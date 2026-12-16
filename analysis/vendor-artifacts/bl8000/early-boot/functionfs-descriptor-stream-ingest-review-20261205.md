# Factory FunctionFS descriptor stream ingestion — 2026-12-05

## Exact target

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
`ffs_ep0_write` begins at `0xffffff8008cece3c`; the next KALLSYMS function
starts at `0xffffff8008cee40c`, so the function span is `0x15d0` bytes. The
compiler inlines `__ffs_data_got_descs`, `ffs_do_descs`,
`ffs_do_single_desc`, `ffs_do_os_descs`, and `ffs_do_single_os_desc` into this
function. It does not expose a standalone `__ffs_data_got_descs` symbol in
this Image's KALLSYMS. Exact listing:
`ffs-ep0-write-stock-disassembly-20261205.s`.
Listing SHA-256:
`c74dea5dc9a3c27c001314a97b2f23148b38ce79eabe50acae57c90541c69b36`.

Source authority for this comparison is active
`sources/linux-4.19.191-stock-reconstruction/drivers/usb/gadget/function/f_fs.c`.
The callback bodies are separately bounded in
`functionfs-user-descriptor-entity-callback-review-20261205.md` and
`functionfs-os-desc-entity-source-review-20261205.md`.

## Entry and stream header

`ffs_ep0_write(file, user_buf, len, ppos)` enters in `x0..x3`. The body first
checks canceled setup state, obtains `ffs->mutex` (respecting `O_NONBLOCK`),
and switches on `ffs->state`. In `FFS_READ_DESCRIPTORS` and
`FFS_READ_STRINGS`, it rejects `len < 16`, copies with `ffs_prepare_buffer`,
and returns copy/mutex errors through the common unwind. The descriptor path
then requires the stream's 32-bit `total_length` at offset 4 to equal `len`.

- `FUNCTIONFS_DESCRIPTORS_MAGIC` selects the legacy format and implies FS+HS
  descriptor sets.
- `FUNCTIONFS_DESCRIPTORS_MAGIC_V2` reads flags at offset 8, stores them in
  `ffs->user_flags`, and rejects bits outside the source allow-mask:
  FS, HS, SS, MS OS descriptors, virtual endpoint addresses, eventfd,
  all-control-recipient requests, and config-zero setup.
- V2's EVENTFD flag requires a complete 32-bit fd word and calls
  `eventfd_ctx_fdget`; on error the pointer is cleared and the error is
  returned. Present-speed descriptor counts and optional OS-descriptor count
  are each 32-bit words. Missing speed flags produce a zero count.

These high-level source branches are localized in the inlined Image body near
`0xffffff8008ced014..0xffffff8008ced510`; the remainder of this span includes
VLA preparation and descriptor traversal, so these are landmarks rather than
independent function boundaries.

## Descriptor callbacks and OS descriptor traversal

The Image's ordinary descriptor traversal calls the exact CFI thunk for
`__ffs_data_do_entity` at `0xffffff80092554a4`; observed callsites include
`0xffffff8008ced59c`, `0xffffff8008ced610`, `0xffffff8008ced640`,
`0xffffff8008ced688`, `0xffffff8008ced6c4`, and the corresponding later
unrolled speed-set paths. The callback ABI at these callsites is
`w0=entity_type`, `x1=valuep`, `x2=descriptor`, `x3=desc_helper`. The machine
body visibly walks descriptor bytes, advances by returned byte consumption,
dispatches by descriptor type, and propagates negative callback/validation
results. The ordinary per-speed walker and its full cleanup/error CFG still
need a more detailed instruction-by-instruction closure.

For MS OS descriptors the exact Image has a separate inlined traversal around
`0xffffff8008cedf00..0xffffff8008cee014`:

- A zero OS-descriptor count skips the traversal. Otherwise each feature header
  requires at least 11 remaining bytes; its unaligned `dwLength` must not
  exceed remaining bytes.
- Header fields are read at packed offsets: `bcdVersion +5` must be 1,
  `wIndex +7` must be 4 (compat) or 5 (extended property), `wCount +9`, and
  `Reserved +10`. Compat additionally requires count <=255 and Reserved=0.
- The payload begins at `header +11`. The Image calls the CFI thunk for
  `__ffs_data_do_os_desc` at `0xffffff8009258a34` from
  `0xffffff8008cedfcc`, with `w0=type`, `x1=header`, `x2=payload`,
  `w3=remaining_payload_bytes`, and `x4=ffs`. Negative callback results exit
  through descriptor-buffer cleanup; success subtracts the returned byte
  count and advances the payload pointer, repeating for `wCount` entries.
- After all feature headers, the source requires exact stream exhaustion
  (`raw_descs == data` or nonzero remainder is invalid). On success it commits
  raw descriptor ownership/pointers/length and FS/HS/SS/OS counts to `ffs`.
  On parser failure it frees the staged `_data`; no descriptor set is
  published.

The callback targets and register arguments match the active source's callback
types and call sites. This review does not yet claim full parity for all
malformed-stream cleanup edges; those remain open. The ordinary USB descriptor
switch is now mapped from its three Image jump tables:

| USB `bDescriptorType` | Image case handler (first / second / third speed copy) | Source behavior |
|---|---|---|
| `0x04` INTERFACE | `0xffffff8008ced5e8` / `0xffffff8008ced898` / `0xffffff8008cedca0` | Require length 9; report interface number and nonzero `iInterface` string index |
| `0x05` ENDPOINT | `0xffffff8008ced64c` / `0xffffff8008ced8fc` / `0xffffff8008cedd04` | Require length 7 or 9; endpoint number (`address & 0x0f`) must be nonzero; report endpoint |
| `0x09` OTG | `0xffffff8008ced6d0` / `0xffffff8008ced980` / `0xffffff8008cedd88` | Require length 3 |
| `0x0b` INTERFACE_ASSOCIATION | `0xffffff8008ced694` / `0xffffff8008ced944` / `0xffffff8008cedd4c` | Require length 8; report nonzero `iFunction` string index |
| `0x21` HID | `0xffffff8008ced6dc` / `0xffffff8008ced98c` / `0xffffff8008cedd94` | Require length 9 |
| `0x30` SS_ENDPOINT_COMP | `0xffffff8008ced564` / `0xffffff8008ced814` / `0xffffff8008cedc20` | Require length 6 |
| Other types | common invalid path in each copy | Reserved gadget descriptors, TODO descriptors, and unknown types return `-EINVAL` |

All three copies first require at least two bytes, require remaining bytes to
cover `bLength`, then dispatch by `bDescriptorType`. The three tables are at
`0xffffff8009b165d3`, `0xffffff8009b16600`, and `0xffffff8009b1662d`; decoding
their byte entries as 4-byte-scaled offsets from the corresponding code bases
reproduces the handlers above. Each stream pass also reports entity 0
(`FFS_DESCRIPTOR`) before validating the descriptor, then calls the same
Image CFI thunk `0xffffff80092554a4` for its discovered interface/string/
endpoint entities. This matches the active `ffs_do_single_desc()` switch and
the callback macro semantics.

The same bounded `ffs_ep0_write` body also contains the subsequent strings
write and activation transaction, now reconciled at the following landmarks:

## Strings write and FunctionFS activation

- The non-descriptor state branch (`FFS_READ_STRINGS`, state value 1 at
  `ffs+0x60`) checks strings magic 2, total length, `str_count` and
  `lang_count`; it rejects exactly-one-zero counts and fewer strings than the
  high-water `ffs->strings_count` (`ffs+0x134`). This is the source's
  `__ffs_data_got_strings()` gate.
- When strings are needed, Image allocates the source VLA as one zeroed
  `kmalloc` with GFP_KERNEL `0x006000c0`, builds `stringtabs`, language
  `usb_gadget_strings`, and `usb_string` arrays, then loops over languages.
  The loop requires at least a 16-bit language ID plus a NUL-terminated string;
  it calls `strnlen` (`0xffffff800808cb0c`), rejects a missing NUL, retains
  only the needed strings while consuming every declared string, installs
  per-language terminators, and rejects trailing bytes. These conditions
  agree with `__ffs_data_got_strings()` in active `f_fs.c`. If no strings are
  needed, the copied input is freed and parsing returns success without
  allocating the VLA.
- The endpoint-file creation path is inlined as well. It allocates
  `ffs->eps_count * 0x58` zeroed bytes, initializes each endpoint-file mutex,
  constructs numeric or virtual-address names according to
  `FUNCTIONFS_VIRTUAL_ADDR`, and creates the sysfs/superblock dentries. The
  Image call targets at `0xffffff800842aea0` (`d_alloc_name`),
  `0xffffff800842ed30` (`new_inode`), `0xffffff8008430698` (`current_time`),
  `0xffffff800842eb4c` (`get_next_ino`), and `0xffffff800842cac0` (`d_add`)
  support that source mapping. Failure unwinds created epfiles and returns
  `-ENOMEM`; success publishes the array at `ffs+0x1b0`.
- Success stores `FFS_ACTIVE` (2) at `ffs+0x60`, unlocks the FFS mutex, then
  runs the inlined `ffs_ready()` sequence: lock the FFS device registry, require
  a private device and `desc_ready == false`, publish `desc_ready` and the
  `ffs_data` pointer, call the optional `ffs_ready_callback`, and set the
  closed-callback flag on callback success. A failure moves to
  `FFS_CLOSING` (4) and returns the callback error. This corresponds to the
  active source's `ffs_ready()` and surrounding `ffs_ep0_write()` branches.

This closes the happy-path semantic chain from the two FunctionFS userspace
writes through endpoint-file creation and ready callback at source level,
using the exact listing and Image call targets. It does not prove which
FunctionFS instance/configuration the factory userspace activates at runtime,
nor does it close every rare error/unwind instruction or the downstream
ConfigFS bind/USB enumeration chain. No compilation, test, flash, boot,
reboot, or device operation was performed.

## Descriptor transaction failure/unwind closure (2026-12-05)

The remaining descriptor-input error transaction was followed through the
exact `ffs_ep0_write` Image span and compared with
`__ffs_data_got_descs()` / `ffs_prepare_buffer()` in the active reconstruction:

* Before parser entry, `ffs_prepare_buffer()` returns `-ENOMEM` for allocation
  failure and `-EFAULT` after freeing a buffer whose user copy failed. The
  `len < 16`, wrong magic/length, malformed/truncated count words, and
  invalid descriptor structure return `-EINVAL`; unsupported V2 flag bits
  return `-ENOSYS`; `eventfd_ctx_fdget()` errors propagate their own errno.
  In the Image these branches converge on the copied-input cleanup around
  `0xffffff8008ced7d4..0xffffff8008ced810`; the staged input is freed on
  parser failure, while successful descriptor parsing retains that buffer as
  `raw_descs_data`.
* Per-speed descriptor callback errors and OS-descriptor callback errors
  propagate to the same parser failure path. The parser's final exact-stream
  exhaustion check rejects both no-descriptor input (`raw_descs == data`) and
  trailing bytes. The OS loop separately rejects a short (<11-byte) header,
  declared length beyond remaining input, unsupported version/index,
  invalid compat count/reserved byte, callback error, or leftover bytes.
* The wrapper changes `ffs->state` from `FFS_READ_DESCRIPTORS` to
  `FFS_READ_STRINGS` only after a nonnegative parser result. Thus a parser
  error frees the copied buffer, unlocks the FFS mutex and returns the error
  while leaving the state at `FFS_READ_DESCRIPTORS`. The raw-descriptor
  publication fields are written only after all descriptor/OS traversal and
  exact exhaustion succeed.
* There are parser side effects before that final publication: V2 flags are
  stored at `ffs+0x110`; when EVENTFD is present, the acquired context is
  stored at `ffs+0x168`; descriptor entity callbacks/high-water bookkeeping
  can modify endpoint/interface and OS-property counters. The common parser
  error label frees only `_data` and returns `ret`; it does not roll these
  fields back. This is visible in both the active source and Image; record it
  as observed retry/error semantics, not as evidence of a separate Image/source
  mismatch. `ffs_data_clear()` later owns final eventfd/resource cleanup.
* For string ingestion, the source's `error_free` path releases its temporary
  VLA and copied input. If `ffs_epfiles_create()` fails after creating some
  dentries, `ffs_epfiles_destroy()` removes only the completed entries and
  frees the endpoint-file array; the wrapper sets `FFS_CLOSING`. If
  `ffs_ready()` fails, the wrapper likewise sets `FFS_CLOSING` and returns
  that callback error after dropping the mutex. Exact Image code has the same
  common VLA/input frees, partial dentry teardown, state writes and callback
  failure return. The relevant cleanup tails are at
  `0xffffff8008cedb48..0xffffff8008cedbb0` (strings allocation/create failure),
  `0xffffff8008cedf00..0xffffff8008cee0c4` (OS-descriptor validation/callback),
  and `0xffffff8008cee164..0xffffff8008cee408` (descriptor callback/error
  diagnostics and shared exits); see the complete raw listing above.

This closes the listed parser error classes and ownership/state unwind at
semantic control-flow level. It does not claim compiler-byte identity, test
every adversarial input at runtime, or prove what invalid input Android sends.
FunctionFS active ConfigFS composition and the rest of the boot audit remain
open. Static only; no build/test/device/flash/boot/reboot.

## Active control-IN response path

The same `ffs_ep0_write` Image body covers EP0 response writes after the
function reaches `FFS_ACTIVE` (state 2). The active branch begins around
`0xffffff8008cecf00`: acquire the event waitqueue lock, classify setup state,
return `-EIDRM` for canceled setup or `-ESRCH` when no setup is pending, and
require an IN-direction setup request. A non-IN request is stalled using the
same `can_stall` handling as the active source. For an IN request, cap the
userspace payload to setup `wLength`, unlock while `ffs_prepare_buffer()`
copies it, retake the lock and recheck cancellation, then call the same
`__ffs_ep0_queue_wait` target at `0xffffff8008cee6dc`. The response is copied
back to userspace only when the EP0 completion result is positive; the
temporary buffer is freed and the FFS mutex released on all ordinary exits.

This pairs with `ffs_ep0_read()`'s OUT-data path in
`functionfs-ep0-read-state-machine-review-20261205.md`: user EP0 read services
host-to-device data stages; user EP0 write supplies device-to-host data.
Exact factory userspace request/response behavior is not available in the
retained capture.
