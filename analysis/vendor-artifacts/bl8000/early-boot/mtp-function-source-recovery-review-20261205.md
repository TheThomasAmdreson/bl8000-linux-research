# Factory MTP/PTP gadget function — source recovery pass

## Evidence identity and method

- Authority: exact factory Image `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`, base `0xffffff8008080000`.
- Symbol addresses: decoded factory KALLSYMS inventory in `mtp-kallsyms-20261205.txt`.
- Decompiler input: saved Ghidra 12.2 project `analysis/vendor-artifacts/bl8000/ghidra-project/bl8000-vendor-4.19-corrected.gpr`, program `vendor-4.19.Image`. Headless processing used `-readOnly -noanalysis`; the saved program was not rewritten. Main pseudocode export: `mtp-bind-lifecycle-pseudocode-20261205.c`; the previously undefined `mtp_ctrlreq_configfs` start was disassembled/defined in the disposable read-only session and exported separately as `mtp-ctrlreq-configfs-pseudocode-20261205.c`. The broader rawbulk/MTP pseudocode export is `usb-function-bind-callbacks-pseudocode-20261205.c`. KALLSYMS and raw Image bytes independently confirm entries and boundaries.
- SHA-256: KALLSYMS extract `d051583e8d6b76534283db57718c545e2c6e64a963f8ee281da0902d3a30c2bf`; lifecycle pseudocode `7bf84e49b44a62a8be413b264bd37db94541ac7f7fd76c50ee27e44b8b09c497`; control-request pseudocode `78cc9ca3e8e6537c2481aaf7d714baf3b342190908d79dccf2077398019658d`.

## Factory callback registration and object observations

`function_alloc_mtp_ptp` at `0xffffff8008cf7ac8` populates a `usb_function`-compatible object. KALLSYMS and the recovered writes identify its strings/descriptors and callbacks: `mtp_function_bind` (`+0x50`), `mtp_function_unbind` (`+0x58`), the no-op `mtp_free` (`+0x60`, one `RET` instruction at `0xffffff8008cf89f8`), `mtp_function_set_alt` (`+0x70`), `mtp_function_disable` (`+0x80`), and `mtp_ctrlreq_configfs` (`+0x88`). The target CFI identities are independently present in `usb-add-function-cfi-bind-targets-20261205.txt`.

The MTP private object offsets established across bind, unbind, set-alt, disable, and completion callbacks are:

| Offset | Observed use |
|---:|---|
| `+0xe8` | composite-device pointer saved during bind and cleared during unbind |
| `+0xf0` | IRQ-safe spinlock used around request-list changes |
| `+0xf8`, `+0x100`, `+0x108` | bulk-IN, bulk-OUT, interrupt endpoints |
| `+0x110` | state word: set to 1 after successful endpoint activation, cleared on disable/unbind, set to 4 on request error; control cancellation transitions 2→3 |
| `+0x120`, `+0x128` | bulk-IN request list head and tail pointer |
| `+0x130`, `+0x138` | interrupt-request list head and tail pointer |
| `+0x140`, `+0x158`, `+0x170` | read, write, and interrupt wait queues |
| `+0x188`..`+0x1a0` | four separately retained bulk-OUT request pointers |

These are object-layout observations; source-level member names and exact types remain to be reconstructed.

## Bind and request lifecycle

`mtp_function_bind` at `0xffffff8008cf7b94` obtains an interface ID, saves the composite-device pointer, and autoconfigures bulk-IN, bulk-OUT, and interrupt endpoints using factory descriptors. Missing endpoint configuration returns `-ENODEV`. It copies the descriptor list into the function's active descriptor pointer with `usb_copy_descriptors()`.

For bulk-IN, bind creates four `mtp_request_new()` requests. It first tries `0xc000`-byte buffers; if that pool cannot be completed, it removes/frees the partial list and retries with `0x4000`-byte buffers. The requests use `mtp_complete_in` and a list rooted at `+0x120`. It then creates four bulk-OUT requests with the selected buffer size, stores them at `+0x188`, `+0x190`, `+0x198`, and `+0x1a0`, and assigns `mtp_complete_out`. Finally it creates five `0x1c`-byte interrupt requests with `mtp_complete_intr` and links them under `+0x130`. Allocation failures unwind requests/descriptors and return the observed negative error. The `mtp_rx_req_len`/`mtp_tx_req_len` globals and descriptor interval values are also updated along the successful paths.

`mtp_request_new` allocates a USB request with `GFP_KERNEL`, allocates its data buffer using the requested size and `GFP_KERNEL`, stores the buffer in the request, and frees the USB request if buffer allocation fails.

`mtp_function_set_alt` applies `config_ep_by_speed_and_alt()` and enables all three endpoints in order. A failure disables previously enabled endpoints. On success it sets state `+0x110` to 1 and wakes the write wait queue. `mtp_function_disable` clears that state, disables all three endpoints, and wakes the same queue.

Completion behavior: bulk-IN completion records an error state when needed, appends the request to the `+0x120` list under `+0xf0`, then wakes the write wait queue at `+0x158`. Bulk-OUT completion sets `rx_done` at `+0x1a8`, records endpoint/error state (setting device state `+0x110` to 4 on error), optionally invokes `mtp_rx_boost`, wakes the read wait queue at `+0x140`, and calls two additional helpers on global synchronization objects; it does not append to either request list. Interrupt completion appends its request to the `+0x130` list under the lock, clears a timeout counter, and wakes the interrupt wait queue at `+0x170`. `mtp_function_unbind` flushes the MTP workqueue, drains the two actual lists (`+0x120` bulk-IN idle and `+0x130` interrupt idle), frees their buffers and endpoint requests, separately frees the four retained bulk-OUT requests, clears state/device pointers, and frees the optional OS-descriptor table at `+0x40` while clearing its count at `+0x48`.

## Factory descriptors and control requests

The bytes at Image offsets `0x1e21750..0x1e217ab` decode as the MTP interface and speed-specific endpoint descriptors. `mtp_interface_desc` at VA `0xffffff8009ea1750` is:

```text
09 04 00 00 03 06 01 01 00
```

It declares interface 0, three endpoints, Still Image class `0x06`, subclass `0x01`, protocol `0x01`, string index 1. The endpoint set is bulk IN (`0x80`, attributes `0x02`), bulk OUT (`0x00`, attributes `0x02`), and interrupt IN (`0x80`, attributes `0x03`). The factory full-speed bulk maxpacket fields are zero before endpoint autoconfiguration; high-speed bulk maxpacket is `0x0200`, SuperSpeed is `0x0400`. Interrupt maxpacket is `0x001c`, interval 6. SuperSpeed companion descriptors are six bytes (`06 30 00 00 00 00` for bulk; interrupt companion carries `wBytesPerInterval=0x001c`). The separate PTP descriptor table points to an interface descriptor with the same observed nine bytes. Exact descriptor-array membership/order is recorded by `mtp-kallsyms-20261205.txt` and the read-only byte ranges; keep the two pointer tables distinct in any reconstructed source.

The 40-byte `mtp_ext_config_desc` at VA `0xffffff8009ea1420` is a Microsoft Extended Compatible ID descriptor: `dwLength=0x28`, `bcdVersion=0x0100`, `wIndex=0x0004`, one function, compatible ID `MTP`, with the remaining reserved/sub-compatible bytes zero. `mtp_ctrlreq_configfs` implements three observed control cases:

1. Standard device IN `GET_DESCRIPTOR`, `wValue=0x03ee`, returns the 18-byte `mtp_os_string`, truncated to host `wLength`.
2. Class request type: `MTP_REQ_CANCEL` (`bRequest=0x64`, `wValue=0`, `wIndex=0`) transitions state 2→3 and wakes read/write wait queues; `MTP_REQ_GET_DEVICE_STATUS` (`bRequest=0x67`) returns four bytes, status `0x2001` or `0x2019` depending on state.
3. Vendor request type: `bRequest=1`, `wIndex` equal to 4 modulo 2, and device-to-host direction returns the 40-byte extended compatible-ID descriptor, truncated to host `wLength`.

Unsupported request combinations return `-EOPNOTSUPP`. Successful replies set the request length/short-packet flag and queue EP0 through `usb_ep_queue()` with the stock atomic-context flags.

## Scope and next work

This closes a substantial Image-level recovery slice for the factory MTP/PTP gadget implementation, but it is not yet a compilable reconstructed driver. Instance/name/free callbacks, misc-device open/release, and read/write/ioctl/event control/data flow have now been recovered at the pseudocode level below. Remaining work includes source reconstruction and parity of those paths, MTP workqueue operations and transitive helpers, exact private member type/layout declarations, and Kconfig/Kbuild dependencies. The retained factory boot is source/state-reconstructed as ADB-only; this does not establish MTP/PTP usage in every stock USB mode. CFI presence alone does not establish runtime installation.

## Active-tree scaffold import — 2026-12-05

The active target now contains `drivers/usb/gadget/function/f_mtp.c`,
`f_mtp.h`, and `f_ptp.c`, plus the matching `drivers/misc/mediatek/usb_boost/usb_boost.h` declaration header. The function Makefile includes the donor's
`CONFIG_USB_CONFIGFS_UEVENT` object wiring, and that option is `y` in the
captured stock config. These files were copied from the local
`sources/bl8000-linux-4.19` tree, whose MTP source is byte-identical to the
Xiaomi ruby comparison file (`f_mtp.c` SHA-256
`50408f318ab44495f71e8b34c45ad1341b330ddbfca77b1e7089fbca09b57867`). This
is an initial source scaffold, not a claim that the donor bodies match the
factory Image. Recovered function bodies and offsets above must drive the
next correction pass. The factory USB boost provider and MT6877 platform
initcall are confirmed in the Image; the exported functions and remaining
source dependencies are tracked in
`usb-boost-source-recovery-review-20261205.md`. The active tree still lacks
that implementation and its CPU-control dependency, so dependency closure is
incomplete. No build, test, boot, flash, or device operation was performed.

## ConfigFS instance lifecycle recovery — 2026-12-05

Read-only Ghidra export `mtp-configfs-instance-pseudocode-20261205.c`
recovers the instance/function allocation callbacks and misc-device open and
release entries. Factory KALLSYMS boundaries identify:

| Factory callback | VA | Observed role |
|---|---:|---|
| `alloc_inst_mtp_ptp` | `0xffffff8008cf76e0` | Allocates a `0x198`-byte instance; installs set-name/free-instance callbacks and initializes OS-descriptor/configfs state. The MTP mode allocates and initializes the shared `0x250`-byte private device, its waitqueues/lists/workqueue and work items, stores the global device pointer, and registers the misc device. |
| `mtp_set_inst_name` | `0xffffff8008cf79f0` | Stores a duplicated instance name at instance `+0xb8`; rejects `strlen(name)+1 >= 0x29` with `-ENAMETOOLONG`; allocation failure returns `-ENOMEM`. |
| `mtp_free_inst` | `0xffffff8008cf7a58` | Frees the instance name and function instance; cleans up the shared MTP device/misc device/workqueue when the device pointer is present. |
| `function_alloc_mtp_ptp` | `0xffffff8008cf7ac8` | Selects MTP or PTP FS/HS/SS descriptor pointer tables from its boolean argument and installs the common bind/unbind/set-alt/disable/setup/free callbacks. |
| `mtp_alloc_inst` | `0xffffff8008cfb98c` | Calls `alloc_inst_mtp_ptp(1)`. |
| `mtp_alloc` | `0xffffff8008cfb9a4` | Builds the MTP function through the common allocator with MTP descriptor selection. |
| `mtp_open` / `mtp_release` | `0xffffff8008cfa140` / `0xffffff8008cfa248` | Enforces single-open state; initializes and schedules a monitor delayed-work item on first/subsequent opens; attaches the shared device to `file->private_data`; if device state is nonzero, normalizes it to 1. Release cancels delayed work, zeros device word `+0x240`, and decrements the open-exclusion atomic. |

The factory pseudocode's embedded offsets correlate with the donor
`struct mtp_instance` / `struct mtp_dev`: callbacks at instance `+0xa8/+0xb0`,
name at `+0xb8`, device pointer at `+0xc0`; the MTP device's state at `+0x110`,
open/ioctl atomics at `+0x114/+0x118`, request lists at `+0x120/+0x130`,
waitqueues at `+0x140/+0x158/+0x170`, workqueue at `+0x1b0`, and two work items
at `+0x1c0/+0x1f0`. These offsets are consistent with the local Xiaomi
`sources/xiaomi-kernel-ruby/.../f_mtp.c` and BL8000 baseline
`sources/bl8000-linux-4.19/.../f_mtp.c`, whose `f_mtp.c` hashes are identical
(`50408f318ab44495f71e8b34c45ad1341b330ddbfca77b1e7089fbca09b57867`). That
identity is useful as a reconstruction scaffold, not proof of Image parity;
the exact factory Image and its recovered callbacks remain authoritative.

The tail fields are now mapped with stronger evidence. The Image stores zero
at private-device `+0x240` during setup and in `mtp_release`. Both local donor
copies do the same for `dev->is_boost` in `__mtp_setup()` and `mtp_release()`;
therefore `is_boost` maps to `+0x240`, and the prior apparent mismatch was a
field-offset uncertainty. Factory setup then writes `0xffffffffffffffff` at
`+0x248`. The captured stock config has `CONFIG_NR_CPUS=8`; `cpumask_setall()`
uses `bitmap_fill()` and this 4.19 tree's single-word small-constant path
writes `~0UL`, which matches that exact 64-bit store. Since the allocated
private object is `0x250` bytes, the single-word `cpu_mask` at `+0x248` also
matches its tail extent. This maps donor `cpu_mask` to `+0x248` using the
factory allocation and initialization plus the exact stock config. Separately,
donor `mtp_open()` resets
every non-OFFLINE state to READY; Image implements this as “if state word is
nonzero, write 1”. This agrees with observed state encoding: zero is offline,
one is online/ready. Preserve the Image-derived offsets when rebuilding source.

This closes the earlier missing instance-allocation/open/release inventory at
the pseudocode level. It does not reconstruct the full MTP char-device
read/write/ioctl data path, all worker helpers, exact C types/layout under the
target compiler, or Kconfig/Kbuild wiring. The factory stock runtime route
reconstructed from init/state evidence is ADB-only; this MTP lifecycle is not
attributed to that captured SET_CONFIGURATION path.

## Misc-device read/write/ioctl pseudocode — 2026-12-05

The saved-project export initially lacked Ghidra function records for three
KALLSYMS-listed entries. A disposable `-readOnly -noanalysis` headless pass
defined their starts from exact Image addresses and exported them; changes were
discarded. Complete function pseudocode is assembled in
`mtp-char-device-pseudocode-complete-20261205.c` from the monitor-read and
event export plus the separately defined write/ioctl/compat entries. All
addresses are KALLSYMS-confirmed; the read/write/ioctl/compat bodies end at
the following KALLSYMS entry, while `mtp_send_event`'s Ghidra body ends at
`0xffffff8008cfa74c`, before the next named entry.

| Factory routine | VA and exclusive end | Main observed behavior |
|---|---|---|
| `monitor_mtp_read` | `0xffffff8008cf89fc..0xffffff8008cf9164` | Rejects user count above `0x4000`; waits for device-online state, then consumes the retained bulk-OUT request pool (`+0x188..+0x1a0`) using `rx_done` at `+0x1a8`, the read waitqueue at `+0x140`, and the bulk-OUT endpoint at `+0x100`; copies received bytes to userspace and handles cancel/error/offline branches. |
| `monitor_mtp_write` | `0xffffff8008cf9164..0xffffff8008cf9820` | Checks online/canceled state under the private spinlock, uses the bulk-IN idle list at `+0x120`, waits on write waitqueue `+0x158`, copies user bytes into USB requests, queues them to the bulk-IN endpoint at `+0xf8`, and returns through state/error handling. Chunks are bounded by the request pool and the observed `0x4000` buffer ceiling. |
| `monitor_mtp_ioctl` | `0xffffff8008cf9820..0xffffff8008cf9dc8` | Serializes on ioctl atomic at `+0x118`; recognizes `MTP_SEND_FILE` `0x40204d00`, `MTP_RECEIVE_FILE` `0x40204d01`, `MTP_SEND_EVENT` `0x40104d03`, and `MTP_SEND_FILE_WITH_HEADER` `0x40204d04`; file transfers populate shared transfer state and dispatch send/receive work through the MTP workqueue. |
| `compat_mtp_ioctl` | `0xffffff8008cf9dc8..0xffffff8008cfa140` | Serializes with the same ioctl atomic and converts compat user arguments before the native ioctl path; exact ABI layouts need the factory UAPI and copy/overflow branches retained with this pseudocode. |
| `mtp_send_event` | `0xffffff8008cfa298..0xffffff8008cfa74c` | Rejects event payloads over `0x1c` bytes or an offline device; obtains an idle interrupt request from list `+0x130`, copies the payload, queues it to the interrupt endpoint, and returns the request to that list through completion/error flow. A global timeout counter gates this path. |

The callback export clarified an earlier list-ownership mistake: only bulk-IN
idle requests live on `+0x120`, and interrupt requests live on `+0x130`.
Bulk-OUT completions do **not** link onto `+0x130`; they set `rx_done` at
`+0x1a8` and wake the read queue. The earlier completion paragraph above is
corrected accordingly. This aligns the observed callback behavior with the
read/write distinction in the pseudocode: bulk OUT is the receive pool, bulk
IN is the transmit idle list, and interrupt IN is the event-request list.

Callback waitqueue cross-check: the factory completion entries at
`0xffffff8008cfb7a8`, `0xffffff8008cfb854`, and `0xffffff8008cfb8d8` are
present in `mtp-bind-lifecycle-pseudocode-20261205.c`. The bulk-IN callback
queues to `+0x158` (identified as `write_wq` by factory setup), while the
bulk-OUT and interrupt callbacks wake `+0x140` (`read_wq`) and `+0x170`
(`intr_wq`). This corrects the earlier sentence that assigned `read_wq` to
bulk-IN. The active donor callback bodies use the same three queues in the
reviewed paths; this is a bounded match, not whole-file parity.

These are Image-derived control/data-flow notes, not source parity closure.
Exact command names are cross-checked against the local donor UAPI header;
exact object member names, compat structure layouts, transitive VFS/workqueue
helpers, and compiler-produced offsets remain unverified. No active source,
build, test, or device operation was changed or performed.
