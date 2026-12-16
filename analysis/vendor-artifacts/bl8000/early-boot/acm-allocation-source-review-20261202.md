# ConfigFS ACM allocation and serial-state callback comparison

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Raw listing: `acm-allocation-stock-disassembly-20261202.s`

## Function-instance allocation

`acm_alloc_instance()` is at `0xffffff8008121a38` (Image offset `0x00a1a38`),
ending before `acm_alloc_func()` at `0xffffff8008121ad8`. The Image allocates
zeroed `0xc0` bytes with `GFP_KERNEL`, writes the `acm_free_instance` callback
at instance offset `+0xb0`, and calls `gserial_alloc_line(&opts->port_num)` at
`opts+0xb8`. A line-allocation error frees the options and returns the encoded
error; allocation failure returns `-ENOMEM`. Success logs the chosen port,
initializes the config group with an empty name and `acm_func_type`, then
returns the instance. This follows the active `f_acm.c` control flow and
`struct f_serial_opts` declaration.

## Function allocation and callback registration

`acm_alloc_func()` is at `0xffffff8008121ad8` (Image offset `0x00a1ad8`),
ending before `acm_connect()` at `0xffffff8008121b98`. It allocates a zeroed
`0x148`-byte `f_acm` with `GFP_KERNEL`, returns `ERR_PTR(-ENOMEM)` on failure,
copies the selected `port_num` from the instance's `+0xb8`, and installs the
same gserial connect/disconnect/send-break handlers plus function name,
strings, bind, set-alt, setup, disable, unbind, and free callbacks as the
active source. The allocation is zeroed; no additional runtime initializer
for the lock/pending state appears in this stock build. This is consistent
with zero initialization and the source's `spin_lock_init()` having no visible
instruction in this build. Callback pointer
storage offsets are visible in the listing, but this note does not infer
unresolved CFI thunk identities from the pointer stores.

## Serial-state callbacks

- `acm_connect()` at `0xffffff8008121b98` sets `serial_state` at `f_acm+0x142`
  bits 0 and 1, then calls `acm_notify_serial_state()` at
  `0xffffff80081224b0`.
- `acm_disconnect()` at `0xffffff8008121bb8` clears those two bits and calls
  the same notification function.
- `acm_send_break()` at `0xffffff8008121bd8` clears bit 2, sets it when the
  duration argument in `w1` is nonzero, stores the state, and notifies. Its
  source return value is passed through.

These effects match the source's `ACM_CTRL_DSR`, `ACM_CTRL_DCD`, and
`ACM_CTRL_BRK` masks and callback bodies. The `0x142` state offset is distinct
from `port_handshake_bits` at `+0x140`, which is written by
`SET_CONTROL_LINE_STATE`.

No allocation size, failure return, port field, callback role, or serial-state
mutation mismatch was found. This is a source-flow comparison; exact
instruction parity for the translation unit and unresolved callback thunk
targets remain outside this note.

No build, test, boot, flash, or device operation was performed.

### Exact stock bind-pointer/CFI thunk resolution (2026-12-05)

The earlier note left CFI thunk identity unresolved. Exact Image instructions
in the existing allocation listing now close it. `acm_alloc_func()` at
`0xffffff8008121ad8` forms thunk address `0xffffff800925b0e8` using
`adrp x10,0xffffff800925b000` at `0xffffff8008121b38` and `add x10,x10,#0xe8`
at `0xffffff8008121b40`, then stores it at `[x0,#0x50]` at
`0xffffff8008121b4c`. The allocation's `x0` is the new `f_acm`; offset
`+0x50` is `usb_function.bind`. That exact thunk is entry 0 of
`usb_add_function()`'s accepted 13-target CFI interval and branches to
`acm_bind` at `0xffffff8008121c04`. Active source line 790 assigns
`acm->port.func.bind = acm_bind`, which the compiler materializes as this
factory CFI thunk. Full CFI table and decoding:
`early-boot/usb-add-function-cfi-bind-targets-20261205.txt`.

This resolves stock pointer installation and generic CFI admission at the
source/object static boundary. #103 independently proves its userspace chose
ordinary ConfigFS ACM and the composite configured at high speed; because the
exact flashed candidate build artifact is not retained, do not claim its
stored callback pointer or byte-identical `f_acm` object from this join. No
build, test, boot, flash or device operation was performed.
