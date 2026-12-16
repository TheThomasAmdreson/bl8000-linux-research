# ConfigFS ACM `acm_setup()` source comparison

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Function start: `acm_setup`, VA `0xffffff8008122018`, Image offset `0x00a2018`  
Bounded body: `0xffffff8008122018..0xffffff8008122293` (next symbol `acm_disable` starts at `0xffffff8008122294`)  
Raw listing: `acm-setup-stock-disassembly-20261201.s`

This is the standard ConfigFS ACM control-request callback, the ACM function
used by the #103 candidate. Comparison target is
`sources/linux-4.19.191-stock-reconstruction/drivers/usb/gadget/function/f_acm.c`.

## ABI and object accesses

The callback ABI is `int acm_setup(struct usb_function *f,
const struct usb_ctrlrequest *ctrl)`: `f` is in `x0`, `ctrl` in `x1`.
The Image reads `wIndex`, `wValue`, and `wLength` from control-request offsets
`+4`, `+2`, and `+6`. It follows `f->config->cdev`, obtains the composite
request from `cdev+8`, and reads `ctrl_id` at `f_acm+0x120`. Line coding is at
`f_acm+0x138`; control-line handshake state is stored at `f_acm+0x140`.
These agree with the active `struct f_acm` layout and source accessors.

## Request and response flow

- The initial return value is `-EOPNOTSUPP`. The ratelimited request notice
  uses `acm_setup.ratelimit` at `0xffffff8009da2390` and the skip counter at
  `0xffffff800a0e0c04`; when the limiter allows a message it logs the prior
  skip count and resets it, otherwise it increments the counter.
- `SET_LINE_CODING` (`0x2120`) is accepted only when `wLength == 7` and
  `wIndex == ctrl_id`. The Image sets ep0 `driver_data` to the ACM object,
  installs the completion callback through a CFI entry, and queues a 7-byte
  OUT response buffer. This matches `acm_setup()` and
  `acm_complete_set_line_coding()` in the active source.
- `GET_LINE_CODING` (`0xa121`) requires `wIndex == ctrl_id`, copies
  `min(wLength, 7)` bytes from the saved line coding to the composite request,
  and emits the second rate-limited diagnostic using
  `acm_setup.ratelimit.24` at `0xffffff8009da23b8` and skip counter
  `0xffffff800a0e0c08`. The five line-coding fields are read at offsets
  `+0x138`, `+0x13c`, `+0x13d`, `+0x13e` (with the rate occupying four bytes).
- `SET_CONTROL_LINE_STATE` (`0x2122`) requires `wIndex == ctrl_id`, stores
  `wValue` at `f_acm+0x140`, and responds with a zero-length status stage.
  There is no `wLength` check in the Image, matching the current source.
- Unknown requests and invalid interface/length combinations retain
  `-EOPNOTSUPP`; they do not queue ep0. This matches the source's `invalid:`
  path. The function does not return `-EINVAL` for these cases.
- For nonnegative response lengths, the Image clears `req->zero`, stores the
  length, and queues the request on ep0 with `GFP_ATOMIC`. A negative queue
  result is returned and logged; nonnegative queue status is returned as-is.
  Source flow and branch order match.

The Image also contains the dynamic-debug invalid-request and valid-response
messages in the corresponding enabled branches. The optional diagnostics do
not alter the request return or queue decisions. Direct callees at
`0xffffff80092315ac`, `0xffffff800808c280`, `0xffffff8008cda778`,
`0xffffff8008882708`, and `0xffffff800867405c` are retained as exact call
addresses here; their KALLSYMS/API identities were not needed to establish
this callback's source-flow match and are not guessed in this report. The
completion callback's function body has its own symbol at
`0xffffff8008122360`; the request stores its CFI entry, rather than a raw
body pointer.

No request-code, parameter, offset, error, completion-registration, ep0 queue,
or return-flow mismatch was found. This closes the bounded `acm_setup()`
comparison only. It does not close `f_acm.c` as a whole or the complete boot
audit.

No build, test, boot, flash, or device operation was performed.
