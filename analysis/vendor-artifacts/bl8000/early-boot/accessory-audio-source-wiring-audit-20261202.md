# Accessory and audio-source gadget wiring audit

Date: 2026-12-02  
Factory Image: `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Factory evidence

The exact Image initcall inventory contains these level-6 descriptors:

| Descriptor | Callback symbol | CFI entry |
|---:|---|---:|
| `0x01cb9458` | `gadget_cfs_init` | `0xffffff8009271ddc` |
| `0x01cb9460` | `acmmod_init` | `0xffffff8009271dfc` |
| `0x01cb94a8` | `accessorymod_init` | `0xffffff80092718b0` |
| `0x01cb94b0` | `audio_sourcemod_init` | `0xffffff8009271ff8` |

The target reconstruction defconfig explicitly requests
`USB_CONFIGFS_F_ACC=y` and `USB_CONFIGFS_F_AUDIO_SRC=y`; the source files and
all four Kconfig definitions (`USB_CONFIGFS_F_ACC`, `USB_CONFIGFS_F_AUDIO_SRC`,
`USB_F_ACC`, `USB_F_AUDIO_SRC`) were missing from the active tree. The two
functions therefore were not wired into the reconstruction despite their
factory initcall presence.

## Image registration-wrapper decode

The CFI init entries resolve to short wrappers in the exact Image:

* `accessorymod_init` entry `0x011f18b0` branches to body `0x01bfb5e0`;
  the body passes `x0=0xffffff8009e20c38` to
  `usb_function_register` at `0xffffff8008cd4a10` and returns its result.
* `audio_sourcemod_init` entry `0x011f1ff8` branches to body `0x01bfb5fc`;
  the body passes `x0=0xffffff8009e211c0` to the same registration function
  and returns its result.

Image data at those pointers has the stock `usb_function_driver` shape from
`include/linux/usb/composite.h`: name pointer at `+0`, NULL module at `+8`,
zero list links at `+0x10/+0x18`, `alloc_inst` at `+0x20`, and `alloc_func` at
`+0x28`. The names dereference to `accessory` and `audio_source`. The observed
callback values are respectively `0xffffff80092560e8` / `0xffffff800926349c`
and `0xffffff80092560f8` / `0xffffff80092634c0`. This confirms the candidate
files' `DECLARE_USB_FUNCTION_INIT(accessory, acc_alloc_inst, acc_alloc)` and
`DECLARE_USB_FUNCTION_INIT(audio_source, audio_source_alloc_inst,
audio_source_alloc)` registration shape and names; it does not yet verify the
callback bodies or error behavior. Direct CFI stub branches map those four
callback entries to Image offsets `0x00c7430c`, `0x00c744f8`, `0x00c76f24`,
and `0x00c77038`, respectively. A focused raw export of the registration and
allocator entries is retained in
`accessory-audio-allocator-callback-disassembly-20261202.s`; complete body
boundaries and source parity still require review.

## Audio-source allocator bounded review

The `audio_source_alloc` Image body at `0x00c77038` returns the address
`0xffffff8009e20f50`, matching the candidate's `&_audio_dev.func` (the first
member of `_audio_dev`). `audio_source_alloc_inst` at `0x00c76f24` was reviewed
through its return/error paths against the copied candidate:

* allocate zeroed `audio_source_instance` (`0xd0`) and its config (`0x868`);
  set `card` and `device` to `-1`;
* initialize the function-instance config group with an empty name and the
  audio-source item type;
* call `create_function_device("f_audio_source")`, test `IS_ERR`, and retain
  the returned device;
* create the single `pcm` device attribute; on failure destroy the device,
  free config/instance and return `-EINVAL`;
* on success attach drvdata, publish the config to `_audio_dev.config`, and
  return the instance; allocation and device-creation failures preserve
  `-ENOMEM` or the device error pointer while unwinding the correct allocations.

The bounded branch and cleanup sequence agrees with
`audio_source_alloc_inst()` and `audio_source_alloc()` in the candidate. This
is not full audio-source function parity; audio data/endpoint, PCM callbacks,
descriptor and bind paths remain open. Evidence is in
`accessory-audio-allocator-callback-disassembly-20261202.s` plus the exact
Image callback object/pointer data described above. Static only.

## Accessory allocator first-pass body review

The exact `acc_alloc_inst` body begins at Image offset `0xc7430c`. It first
zero-allocates `0xc0` bytes, stores the two function-instance callbacks at
`+0xa8/+0xb0`, then checks the singleton reference count. A nonzero existing
reference count takes the `-EBUSY` cleanup path. Otherwise it zero-allocates
`0x868` bytes for the accessory device and initializes its lock, wait queues,
open counter, TX/HID lists and delayed/HID work before publication. It
publishes the device pointer with a compare-exchange, registers the misc
device, initializes the singleton kref, and initializes the configfs group.
The exact error edges are now mapped: instance/device allocation failure
returns `-ENOMEM`; singleton contention or a failed publication race frees
the temporary allocations and returns `-EBUSY`; misc registration failure
clears the published pointer, frees the device, and preserves the misc error.
The successful order and all these unwind edges match candidate
`acc_alloc_inst()` plus `acc_setup()`. This does not prove configfs instance
creation in a boot, nor close HID/descriptor/data-path parity. Evidence is the
bounded region `0xc7430c..0xc744f4` in
`accessory-audio-allocator-callback-disassembly-20261202.s` and source at
`f_accessory.c:1264..1320`.

## Accessory function allocator (`acc_alloc`) field-write match

Extracted the complete Image body at `0xc744f8..0xc74594` into
`accessory-alloc-function-stock-disassembly-20261202.s`. It obtains the live
singleton device from the accessory reference object, then writes its embedded
`usb_function` fields at these offsets:

| `usb_function` offset | Image value/role | Candidate field |
|---:|---|---|
| `+0x00` | string pointer to `accessory` (`Image+0x17be9d6`) | `name` |
| `+0x10` | pointer `Image+0x1e20d50` | `strings` |
| `+0x18` | pointer `Image+0x1e20d60` | `fs_descriptors` |
| `+0x20` | pointer `Image+0x1e20d80` | `hs_descriptors` |
| `+0x50/+0x58` | callback pointers `Image+0x11db104`, `Image+0x11dfcf0` | `bind`, `unbind` |
| `+0x60` | callback pointer `Image+0x11dffd0` | `free_func` |
| `+0x70` | callback pointer `Image+0x11dc710` | `set_alt` |
| `+0x80/+0x88` | callback pointers `Image+0x11dfff0`, `Image+0x11e7324` | `disable`, `setup` |

This matches all assignments in the candidate `acc_alloc()` and the restored
`usb_function` member offsets, including `intf_id` at `+0x08` (left zero by
the existing zero-initialized singleton). No store to `ssp_descriptors`,
`get_alt`, `req_match`, suspend/resume or status callbacks appears in this
bounded body, consistent with those candidate members remaining unset. This
closes `acc_alloc()`'s structure-field wiring at the observed instruction
level; it does not establish callback body/descriptor contents parity or
behavior when the singleton reference cannot be acquired. The latter branch
selects NULL for the target object before the stores, so the intended
precondition from `acc_alloc_inst()` must be verified in the full lifecycle.

## Source-tree restoration

Restored `USB_F_ACC` and `USB_F_AUDIO_SRC` hidden tristates, the two configfs
bool options and their dependencies/selects, and function Makefile entries.
Copied candidate `f_accessory.c` and `f_audio_source.c` from the local
`sources/bl8000-linux-4.19` reference tree into the primary reconstruction.
The copies are byte-identical to that donor (SHA-256 respectively
`3447e5b3e42aab9949b9f5154a7f5106a60d2967e97a2a39b79f32b412cddb47` and
`be965c5193a3300ced5f0718efc7905cf3efa4462eea922275b412775f1d9ca8`). Also
restored the required kernel and UAPI `linux/usb/f_accessory.h` headers from
that donor (SHA-256 `85da19c82c85e7e340bed9bbce1d8ac34e6a19e0f4a3cc0df20dfa6a16b12434`
and `4de892e9b2d60e0cec72c4a0978e0b3988fb8d9858a1081adca4fe2b36e4793c`). The
Image initcall names prove the factory contains these registered code paths;
they do not prove that donor function bodies, descriptors, or error paths
match the Image instruction-for-instruction.

The descriptor ordering places accessory/audio-source registration after
`gadget_cfs_init` and `acmmod_init` within level 6. It proves registration
order in the initcall table, not successful callback execution in any boot.
The defconfig dependencies are present (`HID=y`, `SND=y`, `USB_CONFIGFS=y`). A
read-only symbol sweep now finds a Kconfig declaration for every one of the
158 active defconfig assignments. This is a text-level declaration check only,
not Kconfig resolution or a build.

## Remaining audit

The added C files and headers are donor-derived candidates. Review their
Image init wrappers, `DECLARE_USB_FUNCTION_INIT` expansion, exported
callback/function symbols, USB request state machines, attributes, cleanup
and registration error paths against exact Image disassembly before claiming
parity. Do not
infer that #103 used either function: the saved #103 config/runtime evidence
identifies ordinary ACM configfs and lacks these selections. Source-only; no
build/test/device/flash performed.

## Accessory bind callback first-pass offsets

The pointer assigned to `usb_function.bind` (`Image+0x11db104`) is a CFI
branch stub to body `Image+0xc75554`. Its bounded listing is retained in
`accessory-bind-configfs-stock-disassembly-20261202.s`. Initial instruction
mapping establishes:

- The callback arguments are configuration `x0` and function `x1`; it loads
  `c->cdev` from `c+0x30` and stores that pointer at `f+0xe8`, consistent with
  `struct acc_dev` embedding `usb_function` followed by `cdev`.
- It clears `dev+0x71c` before allocating the interface ID. Given the
  candidate field order and Image `usb_function` offsets, this is
  `acc_dev.start_requested`.
- It calls exact Image symbol `usb_string_id` at VA
  `0xffffff8008cd147c`, then stores the returned ID in the accessory interface
  string fields when the global ID is not already allocated.
- Before interface allocation it calls `__hid_register_driver` at VA
  `0xffffff8008e60258` with `x0=Image+0x1e20e00` (the static
  `acc_hid_driver` object), `x1=NULL` (`THIS_MODULE` for built-in code), and
  `x2=Image+0x189162c`, whose string is `usb_f_accessory`. The call result
  gates continuation. This exactly matches the candidate macro
  `hid_register_driver(&acc_hid_driver)` in the built-in configuration; the
  apparent extra call was a macro expansion and is not a source discrepancy.
- It then calls exact Image symbol `usb_interface_id` at VA
  `0xffffff8008cd0a64` with `(configuration,function)`; the return value is
  stored in the accessory interface descriptor's number byte. This matches
  candidate `usb_interface_id(c, f)`.
- It invokes the `usb_ep_autoconfig` CFI entry at `Image+0x11cfd44` twice,
  passing the gadget and the accessory IN/OUT endpoint descriptors. On each
  success it stores the endpoint's `driver_data=dev` and the endpoint pointer
  at `dev+0x100` (IN) / `dev+0x108` (OUT). These writes match the candidate
  `create_bulk_endpoints()` path and confirm the `acc_dev` endpoint pointer
  offsets.

The callback continues through endpoint autoconfiguration, request/list setup
and additional error paths; these have not yet been source-mapped. This is a
first pass, not a complete bind review. The symbol identities above come from
the validated 168,096-symbol KALLSYMS decode in
`analysis/scripts/extract_bl8000_kallsyms.py` against the exact factory Image.

### Request-pool allocation mapping

The bind body calls exact `usb_ep_alloc_request` (`0xffffff8008cda494`) six
times: four for `ep_in`, then two for `ep_out`. Each returned request gets a
`0x4000` (16 KiB) buffer via exact `kmalloc_order_trace`
(`0xffffff80083c352c`) with `GFP_KERNEL` (`0x006000c0`) and order `2`. The
Image writes the request buffer at `req+0`, completion callback at `req+0x30`,
and uses the request list node at `req+0x40`, consistent with the restored
`usb_request` member offsets.

The four TX completion pointers are `Image+0x11e1f78` (CFI entry), which
branches to body `0xc75ed0`; exact KALLSYMS names that body
`acc_complete_in$5c9fe5f83515b5b04c6a979170519cbc`. The two RX completion
pointers are `Image+0x11e1f88`, branching to `0xc76010`, named
`acc_complete_out$5c9fe5f83515b5b04c6a979170519cbc`. TX requests are linked
into `dev+0x728`; RX request pointers are stored at `dev+0x768` and
`dev+0x770`. These counts, sizes, callback identities and slots match
candidate `TX_REQ_MAX=4`, `RX_REQ_MAX=2`, `BULK_BUFFER_SIZE=16384`,
`acc_complete_in/out`, `tx_idle`, and `rx_req[]`. Completion callback bodies
and request-allocation failure cleanup were reviewed separately below.

### Completion callback body review

The four TX CFI pointers lead to Image body `acc_complete_in` at
`0xc75ed0`; the two RX CFI pointers lead to `acc_complete_out` at `0xc76010`.
Separate exact listings are retained as
`accessory-complete-in-stock-disassembly-20261202.s` and
`accessory-complete-out-stock-disassembly-20261202.s`. Both bodies first
acquire the global accessory reference and return immediately if it is
unavailable. The IN callback tests `req.status` at `+0x50` against
`-ESHUTDOWN`, sets `dev.disconnected` at `+0x114` on shutdown, relinks
`req.list` at `+0x40` to `dev.tx_idle` at `+0x728` under the device lock,
wakes `write_wq` at `+0x750`, and drops the reference. The OUT callback sets
`dev.rx_done` at `+0x778`, performs the same shutdown/disconnected check,
wakes `read_wq` at `+0x738`, and drops the reference. These operations and
offsets match candidate `acc_complete_in()`/`acc_complete_out()` and their
helper sequence (`get_acc_dev`, `req_put`, `wake_up`, `put_acc_dev`). The
bounded callback bodies are source-matched; caller lifecycle and whole
accessory state-machine parity remain open.

### Accessory endpoint activation and disable callbacks

The `usb_function.set_alt` CFI target (`Image+0x11dc710`) resolves to body
`0xc75ccc..0xc75db4`, retained in
`accessory-set-alt-stock-disassembly-20261202.s`. It obtains the composite
device through `f->config->cdev` (`f+0x38`, config `+0x30`), then configures
and enables `dev->ep_in` (`dev+0x100`) followed by `dev->ep_out`
(`dev+0x108`). An IN configuration/enable error returns immediately. An OUT
configuration error returns without enabling OUT; an OUT enable error first
disables IN. On success the Image writes the 64-bit value `1` at `dev+0x110`,
which sets the adjacent 32-bit `online=1` and `disconnected=0` fields, then
wakes `read_wq` at `dev+0x738`. This matches candidate
`acc_function_set_alt()` including its state transition and error ordering.

The `disable` CFI target (`Image+0x11dfff0`) resolves to
`0xc75db4..0xc75e30`, in `accessory-disable-stock-disassembly-20261202.s`.
It writes `0x0000000100000000` at `dev+0x110`, setting adjacent fields to
`online=0`, `disconnected=1`, then disables both endpoints and wakes
`read_wq`. This is equivalent to the candidate's `acc_set_disconnected(dev)`
followed by `dev->online=0`, endpoint disable and wakeup. With debug logging
enabled, both callbacks take a logging branch and rejoin the same functional
path; the listing retains those branches.

The call targets used for endpoint configuration/enable/disable and wakeup
are shown in the exact listings by Image offset (`0xc502e8`, `0xc5a17c`,
`0xc5a318`, `0x20bc68`). This bounded review establishes their argument flow
and callback behavior; this note does not independently re-identify these
four callees by KALLSYMS. Accessory bind-failure cleanup, setup/HID request
handling, descriptor bytes, and read/write state-machine parity remain open.
Static analysis only.

### Accessory unbind cleanup

The exact `acc_function_unbind` KALLSYMS entry is VA
`0xffffff8008cf5b78` (Image offset `0xc75b78`); its bounded body through
`0xc75ccc` is saved in `accessory-unbind-stock-disassembly-20261202.s`. The
callback clears `online` at `dev+0x110`, wakes both `read_wq` (`+0x738`) and
`write_wq` (`+0x750`), then drains the TX idle list under `dev->lock`
(`+0xf0`). For each queued TX request it unlinks/reinitializes the list node
(`req+0x40`), frees its buffer and returns the request to `ep_in` (`dev+0x100`);
it then frees the two RX request buffers/requests from `rx_req[]`
(`dev+0x768/+0x770`) against `ep_out` (`dev+0x108`). Finally, the Image passes
the static `acc_hid_driver` object to HID unregister and calls the helper
matching `kill_all_hid_devices(dev)`. These offsets and cleanup ordering agree
with candidate `acc_function_unbind()`, `acc_request_free()` and
`acc_hid_unbind()`.

This closes the bounded unbind cleanup sequence, not the correctness of
concurrent gadget callback teardown or HID work completion. Accessory control
request decoding, descriptor bytes and the end-to-end read/write protocol
remain under audit. Static analysis only.

### Accessory function free and final reference release

The `acc_free` callback body is Image `0xc75e30..0xc75ea0`, saved in
`accessory-free-stock-disassembly-20261202.s`. It checks that the singleton
reference points back to the function's device, drops the kref, and on the
last reference synchronously cancels delayed start work and HID work, clears
the published device pointer, then frees the device allocation. This matches
candidate `acc_free()` plus its `put_acc_dev()` / `__put_acc_dev()` finalizer.
The function-instance free path separately deregisters the misc device and
drops the setup-held kref, as covered by the allocator review; this callback
does not own that instance cleanup. Static teardown order is mapped, but no
runtime proof exists for outstanding users or worker races.

### Accessory control-request dispatcher

The exact KALLSYMS body `acc_ctrlrequest` is at Image offset `0xc73930` and
runs to `0xc73ea4`; its full bounded disassembly is
`accessory-control-request-stock-disassembly-20261202.s`. It obtains the
singleton device reference first and returns `-ENODEV` if no instance is
available. The dispatcher reads `bRequestType`, `bRequest`, `wValue`,
`wIndex`, and `wLength` from the eight-byte setup packet. Factory branches
accept host-to-device vendor requests (`0x40`) with request values in the
`0x34..0x3a` range and device-to-host vendor `GET_PROTOCOL` (`0xc0/0x33`),
matching the candidate AOA request constants.

The instruction-level field map confirms `string_index@dev+0x718`,
`start_requested@+0x71c`, and `audio_mode@+0x720`, immediately after the six
256-byte Android strings beginning at `dev+0x118`. `SEND_STRING` attaches the
string completion callback to ep0; `START` sets the pending-start flag and
schedules delayed work; `SET_AUDIO_MODE` records `wValue` only for zero
`wIndex`/zero `wLength`. `GET_PROTOCOL` returns protocol version 2, resets the
six strings/start/audio state, and seeds manufacturer/model with `Android`.
HID register/unregister dispatch to their helper paths. Report-descriptor
transfer looks up the pending HID entry, requires the received offset to equal
its current offset, and checks the requested end against descriptor length;
HID event transfer looks up the active HID entry. Both install their matching
ep0 completion callback/context. Unsupported requests retain `-EOPNOTSUPP`.
Successful nonnegative requests set ep0 response length/zero policy and queue
the response with `GFP_ATOMIC`; queue errors are logged before releasing the
singleton reference. These branches and field offsets agree with
`acc_ctrlrequest()` in the candidate.

This establishes the top-level dispatcher and its setup-packet protocol, not
the complete HID registration/completion helper parity or host runtime path.
The `acc_ctrlrequest_configfs` wrapper separately verifies `f->config` and
`cdev`, returns `-EPERM` when absent, and otherwise calls this dispatcher;
its body is `0xc74298..0xc742c8`, as identified by KALLSYMS. HID helper bodies,
the host's exact request sequence and the end-to-end AOA transition remain
open. Static only.

### Accessory control-request completion callbacks

The exact callback slice `0xc73ea4..0xc74074` is retained in
`accessory-control-completions-stock-disassembly-20261202.s`. The no-op
completion is a single `ret`. `acc_complete_set_string` checks `req.status`,
uses `dev.string_index` to select one of the six string buffers (`dev+0x118`
through `+0x618`), caps `req.actual` at 255, copies under `dev->lock`, writes a
terminating NUL, then unlocks. Its field offsets and switch match the
candidate callback.

`acc_complete_set_hid_report_desc` checks status, copies actual bytes to
`hid->report_desc + report_desc_offset`, advances the offset, and schedules
`dev->hid_work` when the accumulated length reaches `report_desc_len`.
`acc_complete_send_hid_event` checks status then calls the exact HID raw-event
path with the associated `hid_device`, report type zero (input report), the
request buffer, actual length, and interrupt flag one. These bodies match
their candidate functions and confirm the request context/offset assumptions.
They do not prove HID worker execution, report validity handling outside
these callbacks, or any host-side traffic. Static only.

### Accessory HID deferred work

The exact `acc_hid_work` body is Image `0xc751d8..0xc754fc`, in
`accessory-hid-work-stock-disassembly-20261202.s`. It acquires the accessory
singleton reference; under `dev->lock`, it moves only `new_hid_list` entries
whose received descriptor offset equals descriptor length onto a local ready
list, and splices all `dead_hid_list` entries to a local dead list. After
unlocking, it initializes each ready HID; success moves it to `hid_list` under
the lock, while failure logs and frees its report descriptor/object. It then
removes each dead entry, destroys an initialized `hid_device` if present,
frees the descriptor/object, and releases the accessory reference. The local
list, lock boundaries, ready predicate, failure cleanup and final reference
release match candidate `acc_hid_work()`.

This closes the worker's list-transition/ownership logic at the observed
source-flow level. Its inlined `acc_hid_init()` path calls exact KALLSYMS
`hid_allocate_device` (`0xffffff8008e600e0`), assigns the candidate's
`acc_hid_ll_driver`, USB bus, wildcard vendor/product and `driver_data`, then
calls `hid_add_device` (`0xffffff8008e5fd44`). On add failure it calls exact
`hid_destroy_device` (`0xffffff8008e601fc`) before freeing the descriptor and
wrapper; success stores the created `hid_device` in the accessory HID object.
These arguments and cleanup order match candidate `acc_hid_init()` and
`acc_hid_delete()`. Actual scheduling/race behavior and HID core runtime
success remain unverified; static only. Symbol lookup evidence is
`accessory-hid-worker-symbols-20261202.txt`.

### Accessory bind request-allocation failure unwind

Re-reading all failure labels in the exact bind body resolves the outstanding
request-pool unwind. If `usb_ep_alloc_request` fails, the Image enters the
shared allocation-error path, removes and frees every TX request already on
`tx_idle`, frees each non-NULL RX request already stored in `rx_req[]`, and
returns `-1`. If a request object was allocated but its 16 KiB buffer
allocation failed, the Image frees that request object before entering the
same pool unwind. IN/OUT `usb_ep_autoconfig` failures return `-ENODEV` before
request-pool allocation; HID registration and interface-ID errors also return
their original errors before endpoint/request setup. This matches
`acc_request_new()`, `acc_request_free()` and the `create_bulk_endpoints()`
failure path in the candidate, including the historical `-1` pool-allocation
return. Source-visible cleanup order is confirmed; concurrent endpoint
ownership/release after a later configfs teardown remains outside this slice.
Evidence is the exact branch region `0xc75968..0xc75a74` and pool setup in
`accessory-bind-configfs-stock-disassembly-20261202.s`.

### Accessory bulk read/write syscall paths

The exact `acc_read` and `acc_write` bodies are retained in
`accessory-read-stock-disassembly-20261202.s` (`0xc74700..0xc74a64`) and
`accessory-write-stock-disassembly-20261202.s` (`0xc74a64..0xc74e90`). Both
use `file->private_data` as `acc_dev` and the reconstructed offsets
(`online@+0x110`, `disconnected@+0x114`, endpoint/request/wait/list fields).

`acc_read` returns `-ENODEV` when disconnected, caps a read at 16 KiB, waits
interruptibly for `online`, and computes the queued RX length by rounding the
requested byte count up to the endpoint maxpacket. It reuses `rx_req[0]` when
`rx_done` already records a completion (including a failed dequeue retained
after an interrupted wait); otherwise it clears the flag, queues the request
with `GFP_KERNEL`, and waits for completion. Queue failure maps to `-EIO`; an
interrupted wait attempts `usb_ep_dequeue`; dequeue failure leaves data for
the next read. After completion it clears `rx_done`, returns `-EIO` if offline,
requeues zero-length packets, and copies `min(req.actual,count)` to userspace,
returning `-EFAULT` on copy failure. This matches candidate `acc_read()`.

`acc_write` first rejects offline/disconnected devices with `-ENODEV`. It
waits interruptibly for a TX idle request or offline state; after waking,
offline/disconnected becomes `-EIO`, while an absent request returns the wait
error. Writes split into at most 16 KiB chunks. Intermediate chunks suppress
ZLP; the final chunk requests ZLP exactly when its length is a multiple of
IN maxpacket. A user-copy failure returns `-EFAULT`; queue failure maps to
`-EIO`; any request not successfully queued is returned to `tx_idle`. Successful
chunks advance the user buffer/count and a fully completed syscall returns the
original count. The exact Image calls at `0xc5a778`/`0xc5a90c` resolve to
`usb_ep_queue`/`usb_ep_dequeue` in
`accessory-io-helper-symbols-20261202.txt`. The bounds, return mapping, ZLP
policy and idle-list cleanup match candidate `acc_write()`.

This closes static source-flow parity for the two syscall functions and
their state/request offsets. It does not validate host data, process signal,
copy faults, endpoint completion timing, or concurrent unbind behavior at
runtime. Static only.

### Accessory misc-device open/release/ioctl

The combined file-operation disassembly is
`accessory-file-operations-stock-disassembly-20261202.s`: `acc_ioctl`
`0xc74e90..0xc74fe4`, `acc_open` `0xc74fe4..0xc750b0`, and `acc_release`
`0xc750b0..0xc75174`. `open` acquires the singleton ref, atomically claims
`open_excl@dev+0x724`, returns `-EBUSY` and drops the ref if already claimed;
on success it clears `disconnected@+0x114` and stores the device in
`file.private_data`. `release` returns `-ENOENT` for a NULL private pointer;
otherwise it marks disconnected without clearing `online`, clears the file
pointer, atomically releases `open_excl` (WARNs if it was not held), drops the
ref and returns zero. These match candidate `acc_open()`/`acc_release()`.

`ioctl` dispatches the six string getters to the corresponding 256-byte
buffers at `dev+0x118, +0x218, +0x318, +0x418, +0x518, +0x618`; it returns
`strlen(string)+1` after copying that many bytes to the supplied userspace
pointer, or `-EFAULT` on copy failure. Unknown commands return `-EINVAL`.
The two scalar commands return `start_requested@+0x71c` and
`audio_mode@+0x720` directly. The command values and branch mapping match the
candidate UAPI constants and `acc_ioctl()` switch. This closes static
file-operation source-flow parity; it does not establish that userspace
opened `/dev/usb_accessory` or issued these ioctls in a particular boot.

### Accessory descriptor and string data bytes

Read the exact factory Image data at offsets `0x1e20d50..0x1e20d98` and
`0x1e20da0..0x1e20dfb` and compared it with the active initializers. The
string-table pointer array at `0x1e20d50` targets gadget string table
`0x1e20da0`; the language is `0x0409`, and its sole string pointer resolves
to Image offset `0x1797fcf`, containing the NUL-terminated ASCII text
`Android Accessory Interface`. This matches `acc_string_table`,
`acc_string_defs[0]`, and `acc_strings[]`.

The descriptor array at `0x1e20d60` points to the interface descriptor at
`0x1e20dd0`, FS IN at `0x1e20dd9`, FS OUT at `0x1e20de2`, then NULL. The HS
array at `0x1e20d80` points to the same interface, HS IN at `0x1e20deb`, HS
OUT at `0x1e20df4`, then NULL. Raw initial bytes:

| Image offset | Bytes | Meaning |
|---:|---|---|
| `0x1e20dd0` | `09 04 00 00 02 ff ff 00 00` | Interface, two endpoints, vendor class/subclass/protocol 0 |
| `0x1e20dd9` | `07 05 80 02 00 00 00` | FS bulk IN, maxpacket left for autoconfiguration |
| `0x1e20de2` | `07 05 00 02 00 00 00` | FS bulk OUT, maxpacket left for autoconfiguration |
| `0x1e20deb` | `07 05 80 02 00 02 00` | HS bulk IN, 512-byte maxpacket |
| `0x1e20df4` | `07 05 00 02 00 02 00` | HS bulk OUT, 512-byte maxpacket |

These bytes match the candidate interface and endpoint initializers; bind's
autoconfiguration writes endpoint addresses and FS packet size, while the
dual-speed path copies assigned addresses to HS descriptors. The exact pointer
arrays and string bytes match the candidate tables. This is static data
parity; no claim about negotiated speed, endpoint assignment at runtime, or
host enumeration is made.

### Accessory HID registration control path and low-level driver

The HID branches are inline in `acc_ctrlrequest` (`0xc73930..0xc73ea4`). For
`ACCESSORY_REGISTER_HID` the Image rejects nonpositive descriptor length,
locks `dev->lock`, searches active then pending HID lists by ID, moves an old
same-ID entry to the dead list, and allocates a zeroed `acc_hid_dev` plus its
report buffer with atomic allocation semantics. The Image field offsets match
the candidate layout: list `+0`, hid pointer `+0x10`, owning device `+0x18`,
ID `+0x20`, descriptor pointer `+0x28`, descriptor length `+0x30`, received
offset `+0x34`. On allocation failure it unlocks and returns `-ENOMEM`; on
success it inserts the new entry in `new_hid_list`, unlocks, schedules
`hid_work`, and returns zero. `ACCESSORY_UNREGISTER_HID` searches active then
pending lists under the same lock, returns `-EINVAL` if absent, or moves the
match to `dead_hid_list`, unlocks, schedules work and returns zero. This
matches candidate `acc_register_hid()`, `acc_unregister_hid()`, `acc_hid_get()`
and `acc_hid_new()` control flow.

The low-level driver callbacks are bounded in
`accessory-hid-lowlevel-callbacks-stock-disassembly-20261202.s`. Start/open
and stop/close are the expected zero-return/no-op callbacks. Parse reads
`hid_device.driver_data`, passes the stored report descriptor and length to
exact KALLSYMS `hid_parse_report` (`0xffffff8008e5d04c`), then returns zero;
raw_request returns zero. The probe body in
`accessory-hid-probe-stock-disassembly-20261202.s` calls exact
`hid_open_report`, propagates its error, then calls `hid_hw_start` with
`HID_CONNECT_DEFAULT` (`0x2d`). These arguments match candidate
`acc_hid_parse`, `acc_hid_probe` and the `acc_hid_ll_driver` table.

This closes the accessory HID request/list/driver source-flow slice against
the Image. It does not prove host interoperability, HID core registration
success, report acceptance or worker timing at runtime.

### Accessory configfs instance naming/free and START uevent

`acc_set_inst_name` (`0xc74598..0xc74600`) and `acc_free_inst`
(`0xc74600..0xc74700`) are both in
`accessory-instance-configfs-stock-disassembly-20261202.s`. The name callback
computes `strlen(name)+1`, rejects lengths above `0x28` with
`-ENAMETOOLONG`, duplicates that exact NUL-inclusive length with
`GFP_KERNEL`, returns `-ENOMEM` on failure, and stores the result at the
instance name slot (`fi+0xb8`). This matches `acc_set_inst_name()` and the
40-byte limit.

The instance free callback frees the saved name, obtains the live accessory
reference, deregisters the `usb_accessory` misc device, and drops both the
temporary reference and the setup-held reference through the same final kref
cleanup. This matches `acc_free_inst()`/`acc_cleanup()` and balances the
`kref_init` in `acc_setup`.

The exact delayed `acc_start_work` body (`0xc75174..0xc751d8`) is retained in
`accessory-start-work-stock-disassembly-20261202.s`. It creates the two-entry
environment vector `{"ACCESSORY=START", NULL}` and calls
`kobject_uevent_env` on the accessory device's kobject with `KOBJ_CHANGE`.
This matches candidate `acc_start_work()`; the `ACCESSORY=START` event's
userspace delivery is not established by static evidence.

### Exported composite control-request wrapper: restored source gap

Exact KALLSYMS names `acc_ctrlrequest_composite` at Image
`0xc74074`/VA `0xffffff8008cf4074`, and the Image has
`__ksymtab_acc_ctrlrequest_composite` at offset `0x1b362f8`; thus this is a
factory GPL-exported API, not just an unreferenced local code fragment. Its
body is `accessory-composite-control-wrapper-stock-disassembly-20261202.s`.
It reads `ctrl->wLength`; values up to and including 4096 pass unchanged. If
larger, an IN request (`bRequestType & USB_DIR_IN`) is capped in-place to
4096, while an OUT request returns `-EINVAL`. It then delegates to
`acc_ctrlrequest(cdev, ctrl)`. The active reconstruction lacked this wrapper
and declaration; restored the source implementation and public prototype in
`drivers/usb/gadget/function/f_accessory.c` and
`include/linux/usb/f_accessory.h`, using endian conversions around
`wLength`. The current configfs function's `.setup` points to the separate
`acc_ctrlrequest_configfs` callback, so this wrapper establishes API parity
for the composite caller path without proving which external caller uses it.
No compile or runtime check was performed.

### Configfs disconnect hook

The factory GPL-exported `acc_disconnect` body at Image
`0xc740b0..0xc74144` is saved in
`accessory-disconnect-stock-disassembly-20261202.s`. It acquires the accessory
singleton reference, returns if no instance exists, calls the HID cleanup
helper (`kill_all_hid_devices`), then drops the reference. This matches the
active `acc_disconnect()` implementation. The selected
`drivers/usb/gadget/configfs.c:android_disconnect()` calls `acc_disconnect()`
under `CONFIG_USB_CONFIGFS_F_ACC` before clearing gadget connected state,
scheduling configfs work and calling `composite_disconnect()`. Thus the
source-level disconnect hook is connected to the active configfs gadget
teardown path; runtime invocation in the factory boot is not proven.

### Audio-source ALSA registration and PCM callbacks

The exact Image slices for `audio_source_bind_config` and the PCM operations
are retained in `audio-source-card-setup-stock-disassembly-20261202.s`.
KALLSYMS resolves `audio_source_bind_config` at Image `0xc760f8`,
`snd_card_setup` at `0xc76150`, and the PCM callbacks at
`audio_pcm_open/close/hw_params/hw_free/prepare/playback_trigger/pointer` =
`0xc76ce8/0xc76d70/0xc76dc0/0xc76e08/0xc76e1c/0xc76e7c/0xc76f00`.

The bind wrapper sets config card/device to `-1`, calls `snd_card_setup`,
returns its error directly, then calls `usb_add_function`; on add failure it
calls `snd_card_free(_audio_dev.card)` and returns that error. This agrees
with `audio_source_bind_config()` in the active candidate. The internal
`snd_card_setup` body is the exact `0xc76150..0xc762d4` range and is reviewed
below; `audio_bind` begins at `0xc762d4`.

The reviewed PCM bodies match the candidate operations: `open` attaches the
audio state to runtime, copies the fixed hardware capabilities, limits rates,
stores the substream, and adds a zero-latency CPU DMA QoS request; `close`
removes that request under the audio spinlock and clears the substream.
`hw_params` rejects any channel count other than 2 or rate other than 44100,
then calls exact Image symbol `_snd_pcm_lib_alloc_vmalloc_buffer` with
`params_buffer_bytes(params)`. `hw_free` calls
`snd_pcm_lib_free_vmalloc_buffer`. `prepare` records period and DMA-buffer
start/end/current pointers and zeros the period offset. `pointer` converts
the current byte offset to frames. `playback_trigger` dispatches START and
RESUME to the start helper, STOP and SUSPEND to the stop helper, and returns
`-EINVAL` for other commands. These are exact static control-flow matches,
not proof that Android configfs selected audio_source or that ALSA PCM
traffic ran during the factory boot.

### Audio-source USB bind callback

The exact `audio_bind` body at Image `0xc762d4..0xc76624` is retained in
`audio-source-bind-stock-disassembly-20261202.s`; exact KALLSYMS identifies
the next body as `audio_unbind` at `0xc76624`. The active candidate's
`audio_bind()` flow matches the bounded Image slice:

- With `CONFIG_USB_CONFIGFS`, recover the config from the function instance
  and call `snd_card_setup`; return its error immediately.
- Build the descriptors, allocate two interface IDs, assign the AC/AS
  interface numbers, and call `usb_ep_autoconfig` for the isochronous IN
  endpoint. A missing endpoint returns `-ENODEV`.
- Store the endpoint and `driver_data`, copy its address into the HS endpoint
  descriptor for dual-speed gadgets, and publish FS/HS descriptor arrays.
- Allocate four requests with 256-byte buffers, set `context` and
  `audio_data_complete`, and add them to the idle list. Allocation failure
  returns `-ENOMEM`; cleanup of already queued requests is deferred to the
  configuration rollback/unbind path, not performed in this callback.

The Image callsites resolve `usb_interface_id` at VA `0xffffff8008cd0a64`,
`usb_ep_autoconfig.cfi_jt` at `0xffffff800924fd44`,
`usb_ep_alloc_request` at `0xffffff8008cda494`, and
`usb_ep_free_request.cfi_jt` at `0xffffff8009261f64`. The function boundary,
call order, endpoint/request setup, and error values match the candidate.
This establishes source-level USB bind parity for audio_source, not that
factory userspace instantiated it or that an isochronous host stream ran.

### Audio-source request completion and playback pump

Exact KALLSYMS resolves `audio_data_complete` at Image `0xc76980`,
`audio_send` at `0xc76a68`, and the no-op `audio_control_complete` at
`0xc76ce4`. Their instruction listings are in
`audio-source-stream-stock-disassembly-20261202.s`; `audio-source-stream-kallsyms-20261202.txt`
records the helper and CFI identities.

`audio_data_complete` reads the audio object from `req->context`, returns the
request to the idle list under the spinlock, and stops if the PCM buffer is
not active or the request completed with an error. Otherwise it adds
`req->actual` to the period offset; on reaching the configured period it calls
`snd_pcm_period_elapsed` and resets the offset, then calls `audio_send`.
`audio_control_complete` is exactly a `ret` body, matching its empty source
callback.

`audio_send` exits when there is no substream or buffer position. It derives
the target frame count from elapsed ktime at 44.1 kHz, drops excess backlog
when more than 441 frames behind by resetting the accounting to one 44-frame
millisecond, and sends at least 44 frames to keep the isochronous pipeline
moving. It drains idle requests, caps each packet at 256 bytes, copies across
the PCM ring-buffer wrap when needed, updates `buffer_pos`, and queues on the
IN endpoint with `GFP_ATOMIC`. A queue error logs, returns the request to the
idle list, and stops this pump iteration. Successful queueing advances
`frames_sent` by the frames represented by that request. This matches the
candidate's `audio_send()` and completion callback control flow. The
buffer-position/period interactions have not been runtime-stress-tested, and
no evidence shows the factory gadget configured an audio stream.

### Audio-source teardown, alternate setting and class controls

The lifecycle/control listing is `audio-source-control-lifecycle-stock-disassembly-20261202.s`.
KALLSYMS bounds `audio_unbind` (`0xc76624..0xc76714`),
`audio_free_func` (`0xc76714..0xc76718`), `audio_set_alt`
(`0xc76718..0xc76790`), `audio_disable` (`0xc76790..0xc767d8`) and
`audio_setup` (`0xc767d8..0xc76980`). These bodies match the candidate:

- `audio_unbind` drains the idle request list, frees each request buffer and
  endpoint request, calls `snd_card_free_when_closed`, clears the audio card,
  PCM, substream and endpoint pointers, and resets configfs card/device to
  `-1` when configfs support is enabled.
- `audio_free_func` is a one-instruction return. `audio_set_alt` obtains
  endpoint parameters with `config_ep_by_speed`, returns that error if any,
  then calls `usb_ep_enable` but discards its return and returns the earlier
  `config_ep_by_speed` status (zero on the success path). `audio_disable`
  unconditionally disables the IN endpoint.
- `audio_setup` handles only class endpoint OUT (`0x22`) and IN (`0xa2`)
  requests. OUT accepts UAC SET_CUR/MIN/MAX/RES and reports `wLength`, else
  stalls with `-EOPNOTSUPP`. IN accepts sample-rate control selector `0x0100`
  with UAC GET_CUR/MIN/MAX/RES, writes 44100 as three little-endian bytes and
  returns length 3; other requests return `-EOPNOTSUPP`. Successful responses
  set the ep0 request length/callback and queue it with `GFP_ATOMIC`; a queue
  error is returned and logged. The completion callback itself is a no-op.

These are exact Image/source control-flow correspondences. They close the
audio function's config control and teardown source slices; they do not prove
the host issued these requests or that the audio gadget was bound at runtime.
