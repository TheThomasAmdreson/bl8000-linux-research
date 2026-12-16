# Stock ACM callbacks and FASTMETA wrapper reconstruction

Factory Image: `vendor-4.19.Image`, SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; VA base `0xffffff8008080000`.

## Exact Image symbols and callbacks

The complete decoded KALLSYMS selection is `android-acm-symbols-stock-20261201.txt`. Relevant exact symbol starts:

| Symbol | VA / Image offset | Finding |
|---|---|---|
| `acm_alloc_instance` | `0xffffff8008121a38` / `0x00a1a38` | Allocates `0xc0` bytes, allocates a gserial line, logs the selected port and initializes the configfs item. |
| `acm_alloc_func` | `0xffffff8008121ad8` / `0x00a1ad8` | Allocates `0x148` bytes and wires ACM callbacks, including `acm_bind`, `acm_set_alt`, `acm_setup`, `acm_disable`, and unbind/free hooks. |
| `acm_bind` | `0xffffff8008121c04` / `0x00a1c04` | Allocates interfaces/endpoints, request state and descriptors; exact Image logs the port and endpoint names, with an additional dynamic-debug callsite. |
| `acm_set_alt` | `0xffffff8008121ec0` / `0x00a1ec0` | Activates control/data interfaces; allocates endpoints when needed, configures bulk endpoints, and connects the gserial port. |
| `acm_setup` | `0xffffff8008122018` / `0x00a2018` | CDC control callback; exact raw instructions are in `acm-setup-stock-disassembly-20261201.s`. |
| `acm_disable` | `0xffffff8008122294` / `0x00a2294` | Logs deactivation, disconnects gserial and disables notification endpoint. |
| `acm_function_init` (FASTMETA wrapper) | `0xffffff8008cd8c98` / `0x00c58c98` | Allocates wrapper config of `0x68` bytes and acquires four ACM function instances/functions, with rollback on partial failure. |
| `acm_function_cleanup` (FASTMETA wrapper) | `0xffffff8008cd8e50` / `0x00c58e50` | Releases all four acquired functions/instances, frees wrapper config and clears its pointer. |
| `acm_function_bind_config` (FASTMETA wrapper) | `0xffffff8008cd8ebc` / `0x00c58ebc` | Conditionally adds up to four ACM functions based on port-index fields and `quick_vcom_num`; updates `instances_on`, clears the mode bitmap, and removes already-added functions on error. |
| `acm_function_unbind_config` (FASTMETA wrapper) | `0xffffff8008cd90e0` / `0x00c590e0` | Exact 3-instruction body stores zero at `config + 4`, i.e. clears `instances_on`, then returns. |

In `acm_setup`, `ctrl->wIndex`, `wValue`, and `wLength` are decoded; the exact Image dispatches `GET_LINE_CODING (0xa121)`, `SET_CONTROL_LINE_STATE (0x2122)`, and `SET_LINE_CODING (0x2120)`. Line coding length must be 7 and interface index must equal `ctrl_id`; valid responses are queued on ep0. It also stores the host's line coding on completion and control-line state in the ACM object. Stock has two rate-limited diagnostic paths: every setup request logs the request and accumulated skip count; GET_LINE_CODING also logs the stored baud/format fields. The exact setup body was not a Ghidra-defined function, so the bounded raw Listing range is used instead of asserting a recovered function boundary.

The core `acm_bind()`, `acm_set_alt()`, `acm_setup()`, `acm_disable()`,
`acm_unbind()`, and `acm_free_func()` callbacks have now
been bounded and compared against active `function/f_acm.c`: interface/string
IDs, endpoint allocation order, descriptor wiring, notification callback
pointer, control/data activation, speed configuration, CDC request dispatch,
ep0 completion/queue flow, teardown order, error unwind, and return values
match. See
`acm-bind-source-review-20261202.md`,
`acm-bind-stock-disassembly-20261202.s`,
`acm-set-alt-source-review-20261202.md`, and
`acm-set-alt-stock-disassembly-20261202.s`,
`acm-setup-source-review-20261202.md`, and
`acm-setup-stock-disassembly-20261201.s`,
`acm-disable-unbind-source-review-20261202.md`, and
`acm-disable-unbind-stock-disassembly-20261202.s`. The allocator and serial
state callback paths have also been bounded in
`acm-allocation-source-review-20261202.md` and
`acm-allocation-stock-disassembly-20261202.s`. The notification and
line-coding completion paths are compared in
`acm-notification-source-review-20261202.md` and
`acm-notification-stock-disassembly-20261202.s`. The #103 candidate runtime
used ordinary ConfigFS ACM+RNDIS, but these remain Image-based stock
reconstruction findings.

## FASTMETA mode-to-ACM selection

Exact Image pseudocode for `enable_meta_vcom` (`0xffffff8008cd7f7c`) is in `fastmeta-vcom-stock-20261201.c`. It first disables the Android gadget, then configures these branches before re-enabling it:

- Mode 1: VID:PID `0e8d:2007`, device class `0x02`, `quick_vcom_num = 1` (slot 0), and enabled-function text `acm` (length 3).
- Mode 2: VID:PID `0e8d:202d`, `quick_vcom_num = 9` (slots 0 and 3), and enabled-function text `mass_storage,acm` (length 16).

`functions_store` at `0xffffff8008cd8420` parses comma-separated names, resolves them against the supported-function table, and updates the enabled-function list. Unknown names are logged and skipped; ordinary parsing returns the input size. It returns `-EBUSY` when the gadget is already enabled. This statically connects mode 1 to one ACM port and mode 2 to two selected ACM ports plus mass storage in the FASTMETA Android composite. The factory FASTMETA mode is not established by #103 evidence.

## Source reconciliation

The level-6 `acmmod_init` registration of the standard configfs ACM function is documented in `acmmod-init-stock-function-review-20261201.md`. This is distinct from the FASTMETA Android composite route: level-7 `meta_usb_init` runs only when `meta_dt_get_mboot_params()` returns mode 1 or 2, then uses the Android function table containing `acm` and mass storage. Attempt #103 is independently attributed to the candidate's ordinary configfs ACM+RNDIS route, not this FASTMETA wrapper; see `usb103-runtime-acm-path-20261201.md`. The factory FASTMETA boot mode is not established by #103 evidence.

The level-7 FASTMETA entry itself is now bounded-source-compared against its
raw Image listing: `meta_usb_init()` preserves the mode gate, class/device
creation and unwind order, starts the delayed state monitor at 750 jiffies
(3000 ms with the factory `HZ=250`), registers the composite gadget, swaps the
setup callback, and invokes `enable_meta_vcom(mode)` only after successful
probe. See `meta-usb-init-source-review-20261202.md`. This closes that init
function's reviewed control flow; it does not establish the mode or ACM route
used in attempt #103.

The active reconstruction's `function/f_acm.c` now includes the vendor diagnostic changes present in the BL8000 source candidate. A focused diff against that donor shows only formatting/blank-line differences; the exact Image instructions confirm the ratelimit/skip counter in `acm_setup`, the setup request fields/dispatch, and the bind/disable/allocation diagnostics. The FASTMETA ACM wrapper in active `meta.c` is also structurally consistent with the exact Image's four-instance allocation and conditional bind/rollback logic. Whole-object `meta.c` parity and the wrapper's remaining error/indirect-call edges are still open.

### FASTMETA ACM wrapper field/control-flow comparison (2026-12-02)

Compared the active `acm_function_bind_config()` and its `struct
acm_function_config` fields against the saved exact Image pseudocode for
`0xffffff8008cd8ebc`. The Image field offsets match the C layout:
`instances/+0x00`, `instances_on/+0x04`, `f_acm[4]/+0x08..+0x20`,
`f_acm_inst[4]/+0x28..+0x40`, `port_index[4]/+0x48..+0x54`, and
`port_index_on[4]/+0x58..+0x64` (total allocation `0x68`).

The stock branch sequence tests each `port_index[i]` or matching bit in
`quick_vcom_num`, adds the corresponding `f_acm[i]`, clears the selected port
index, marks `port_index_on[i]`, and clears `instances`. It clears
`quick_vcom_num` before applying the sequential `instances` count and stores
that count in `instances_on`. The error label uses the attempted index to
remove previously added functions in reverse order. These are the same
conditions, state updates, and rollback order as the current C loop. The
unassignable global bits at `0xffffff800a60ced8` line up with the source's
four-bit `quick_vcom_num`; mode selection sets bitmasks 1 and 9 in
`enable_meta_vcom()`.

No control-flow or field-offset mismatch was found in this bind callback. This
does not complete `meta.c` object parity: exact init/cleanup ABI, indirect
function callbacks, function-instance lifetime, ACM core callbacks, and the
factory FASTMETA mode/port remain separate audit items. Attempt #103's
candidate route is separately attributed to configfs ACM+RNDIS.

### FASTMETA ACM wrapper init/cleanup comparison (2026-12-02)

The exact Image bodies at `acm_function_init` (`0xffffff8008cd8c98`) and
`acm_function_cleanup` (`0xffffff8008cd8e50`) were compared with the active
`meta.c`. Both have the source callback ABI: init receives
`(struct android_usb_function *f, struct usb_composite_dev *cdev)`; the Image
uses `f` in `x0` and does not consume `cdev` (`x1`). Cleanup receives `f` in
`x0`, reads `f->config` at `+8`, then clears that same pointer after freeing.

Init allocates a zeroed `0x68`-byte config and stores it at `f+8`. Four times,
in ascending slot order, it obtains an ACM function instance and then obtains
the function from that instance. The resulting pointers occupy
`f_acm_inst[]` at config offsets `+0x28,+0x30,+0x38,+0x40` and `f_acm[]` at
`+0x08,+0x10,+0x18,+0x20`. Image error branches distinguish the failing
instance/function operation, log the slot, release completed pairs in reverse
order, and return the original error pointer value. These branches match the
source labels and `IS_ERR`/`PTR_ERR` handling.

Cleanup releases each function then its paired instance in ascending slot
order, frees the config, and writes NULL to `f->config`; this matches the C
body. The four acquisition/release call targets are CFI jump-table entries
(`0xffffff8008cd4740`, `0xffffff8008cd4880`, `0xffffff8008cd4910`,
`0xffffff8008cd49b0`), so their API identities here are assigned from the
call order, argument data, and matching source callbacks rather than from
standalone symbol names. Exact indirect dispatch targets remain an ABI-level
parity item.

Cross-check: the same four thunk addresses occur in the Image's FASTMETA
`mass_storage_function_init/cleanup`, used with the same instance/function
acquire and release pattern. This independently supports the API mapping; it
still does not reveal the final CFI target addresses.

This closes the wrapper's bounded init/cleanup control-flow comparison. It
does not establish full `meta.c` instruction parity, the FASTMETA runtime
lifetime in #103, or the FASTMETA mode/host-visible port selected in a factory
boot. Attempt #103's candidate route was ordinary configfs ACM+RNDIS, as
documented in `usb103-runtime-acm-path-20261201.md`.

### FASTMETA CFI callback entry map (2026-12-02)

The stock KALLSYMS table names the CFI jump-table entries used by this callback
family. Their addresses are valid indirect-call entry points, distinct from
the implementation bodies:

| Callback implementation | CFI entry VA | Image offset |
|---|---:|---:|
| `acm_function_init` | `0xffffff800925c844` | `0x011dc844` |
| `acm_function_cleanup` | `0xffffff80092578ac` | `0x011d78ac` |
| `acm_function_bind_config` | `0xffffff800925c908` | `0x011dc908` |
| `acm_function_unbind_config` | `0xffffff80092555bc` | `0x011d55bc` |
| FASTMETA `android_setup` | `0xffffff80092614bc` | `0x011e14bc` |

The composite init path installs the FASTMETA `android_setup` CFI entry; its
saved fallback callback remains separately stored in `composite_setup_func`.
The Image `android_bind()` guard compares indirect init callbacks against the
`int (android_usb_function *, usb_composite_dev *)` CFI class, while bind and
unbind dispatches use their own callback type classes. CFI names establish the
entry identities available in the Image; which function-object field held a
particular entry at runtime still depends on the active `functions` table and
is not inferred solely from the existence of a thunk.

Evidence files:

- `acm-function-stock-20261201.c` — exact Image pseudocode for available ACM functions and wrappers.
- `acm-function-stock-disassembly-20261201.s` — exact raw Listing ranges for bind, disable, and instance allocation.
- `acm-setup-stock-disassembly-20261201.s` — exact raw Listing for the full `acm_setup` symbol span.
- `fastmeta-vcom-stock-20261201.c` — exact Image pseudocode for FASTMETA mode selection and function-list parsing.
- `android-acm-symbols-stock-20261201.txt` — decoded stock KALLSYMS with the 168,096-symbol count and Image digest.

No build, test, flash, or device operation was performed.
