# MTU3 EP0 setup request routing review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Function: `mtu3_ep0_isr`, Image VA `0xffffff8008ca790c..0xffffff8008ca8900`.
- Listing: `mtu3-ep0-isr-stock-disassembly-20261202.s`.
- Candidate source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_gadget_ep0.c`.

## Setup packet ABI and routing evidence

The SETUP path is reached only after EP0 state `SETUP`, `EP0_SETUPPKTRDY`,
and `RXCOUNT0 == 8`. The stack `usb_ctrlrequest` begins at `sp+8`; Image
loads its byte fields at `+0` (`bRequestType`) and `+1` (`bRequest`), and its
little-endian halfword fields at `+2` (`wValue`) and `+6` (`wLength`). These
offsets agree with the 8-byte USB control request layout consumed by
`ep0_read_setup()` and `ep0_handle_setup()`.

At Image `0xffffff8008ca7fa4..0x8ca8014`, the code tests
`bRequestType & 0x60` to distinguish standard requests, reads `bRequest`,
and performs a bounded switch/jump-table dispatch for request values through
`0x31`; out-of-range values take the unhandled/delegate path. This is the
compiled `USB_TYPE_STANDARD` / `handle_standard_request()` split. The
candidate source routes standard requests through `handle_standard_request`
and delegates class/vendor requests directly to `forward_to_driver`.

The switch table is a byte-offset table at Image VA `0xffffff8009b146b6`;
the dispatch base is `0xffffff8008ca7fb0` and offsets are multiplied by 4.
Direct table-byte decoding gives these non-default entries:

| `bRequest` | Image target | Candidate case |
|---:|---:|---|
| `0x00` | `0xffffff8008ca8018` | GET_STATUS |
| `0x01` | `0xffffff8008ca8208` | CLEAR_FEATURE |
| `0x03` | `0xffffff8008ca8218` | SET_FEATURE |
| `0x05` | `0xffffff8008ca8230` | SET_ADDRESS |
| `0x09` | `0xffffff8008ca8284` | SET_CONFIGURATION |
| `0x30` | `0xffffff8008ca8298` | SET_SEL |
| `0x31` | `0xffffff8008ca7fb4` | SET_ISOCH_DELAY |

The `0x31` target is an interior instruction in the shared continuation. The
dispatch sets `w20=1` at `0xffffff8008ca8010` before the indirect branch, so
entry at `0xffffff8008ca7fb4` preserves the locally-handled result while
skipping the `w20=0` initialization used by the separate class/vendor fallback
path at `0xffffff8008ca7fb0`. This resolves the apparent discrepancy: the
Image and candidate both handle SET_ISOCH_DELAY locally.

## Decoded standard-request case details

- `0x01` and `0x03` (CLEAR_FEATURE / SET_FEATURE) converge on
  `ep0_handle_feature` at `0xffffff8008ca8b14` with `(x0=mtu, x1=setup,
  x2=0/1)`. KALLSYMS resolves the exact target. This matches the candidate's
  `handle_standard_request()` calls and boolean `set` argument. The helper's
  device/interface/endpoint recipient branches are implemented in active
  source; their complete inlined call graph was not audited here.
- `0x05` (SET_ADDRESS) stores `wValue & 0x7f` at `mtu+0x5ae`, updates the
  device configuration register through `mac_base+0x800`, then calls exact
  KALLSYMS symbol `usb_gadget_set_state` at `0xffffff8008cdca54` with state 6
  for nonzero address or state 5 for address zero. This agrees with
  `handle_standard_request()`'s address/state updates.
- `0x09` (SET_CONFIGURATION) examines `g.state` at `mtu+0x100`: state 6
  (ADDRESS) transitions to 7 (CONFIGURED); state 7 transitions to 6 only if
  `wValue==0`. The route then sets the handled result to zero, delegating the
  request to the installed gadget setup callback as the candidate specifies.
- `0x30` (SET_SEL) checks `wLength==6`, sets the embedded EP0 request length
  to 6, points its buffer to `mtu+0x5a0`, and installs the completion callback
  through the CFI-checked target set at table base `0xffffff8009261fbc` before
  queueing. This is consistent with `ep0_set_sel()` / `ep0_set_sel_complete()`;
  the internal queue helper's valid-state, list, delayed-status and return
  behavior is separately reviewed in `mtu3-ep0-queue-source-review-20261202.md`.

These are Image observations correlated with the active 4.19.191 source. They
do not establish which exact request sequence occurred in attempt #103.

## GET_STATUS case: bounded source-to-instruction comparison

The `USB_REQ_GET_STATUS` branch was checked more narrowly against the
inlined Image range `0xffffff8008ca8018..0x8ca8398` in
`mtu3-ep0-isr-stock-disassembly-20261202.s`:

- The request recipient is `bRequestType & 0x1f`. Device (`0`) builds the
  two-byte result from the packed self-powered/remote-wakeup/U1/U2 state;
  U1/U2 bits are included only when `g.speed > USB_SPEED_HIGH`. Interface
  (`1`) queues a zero result. This matches `ep0_get_status()`'s device and
  interface cases.
- Endpoint (`2`) extracts direction from `wIndex & USB_DIR_IN`, endpoint
  number from `wIndex & USB_ENDPOINT_NUMBER_MASK`, rejects `epnum >= num_eps`
  with `-EINVAL`, returns a zero status for EP0, selects `in_eps` or `out_eps`
  for nonzero endpoints, rejects a missing descriptor, and copies the
  endpoint halt flag into result bit 0. The Image field accesses and stride
  agree with the candidate endpoint arrays and `struct mtu3_ep` fields.
- For the recognized recipient paths, the Image copies the two result bytes
  to `setup_buf`, initializes the embedded EP0 request (`length=2`, buffer,
  EP0 endpoint, and dummy completion callback), then calls the queue path with
  `(ep0, &ep0_req)`. It returns a negative queue result unchanged or `1` for
  nonnegative queue results, matching the source's handled/error contract.
- Unsupported recipients delegate rather than queueing. The stock trace/log
  branches are instrumentation around the same result construction and do
  not change its decision paths.

This closes the GET_STATUS decision and request-setup slice at control-flow
and field-effect level. It does not establish instruction/compiler parity for
the queue helper, all logging/trace expansions, or the rest of the EP0 and
composite setup call graph. No build or device operation was performed.

## SETUP packet read and next-stage selection

The SETUP state path is now bounded through `ep0_read_setup()` effects in the
same full ISR listing. The state dispatch reaches Image `0xffffff8008ca7ad0`;
it requires `EP0_SETUPPKTRDY`, reads RXCOUNT0 and rejects any length other
than 8 before touching the setup buffer. On the accepted path, Image rereads
RXCOUNT0 (matching the helper call), reads two FIFO0 words into the stack
`usb_ctrlrequest` at `sp+8`, and logs the byte/halfword fields at the ABI
offsets already documented above.

Before setting up the next stage, the Image completes any previous EP0
request from `ep0+0x88` through `mtu3_req_complete(ep0, req, 0)` at
`0xffffff8008ca91b4`. It then inspects `wLength` at setup `+6`: zero length
does not change the data-stage state; nonzero IN sets SETUPPKTRDY|DPHTX and
state TX (2); nonzero OUT sets SETUPPKTRDY, clears DPHTX, and sets state RX
(3). These register/state effects match `ep0_read_setup()` in the candidate.
The next action is the existing `mtu3_handle_setup` trace followed by the
standard/class/vendor setup handling path.

This closes the setup-buffer read and data-stage preparation slice, not every
standard-request case's exact instruction parity or the composite/configfs
callback's runtime behavior. No build or device operation was performed.

The source's important standard-request outcomes are:

| Request | MTU3 result | Next control owner |
|---|---|---|
| SET_ADDRESS | Writes address and gadget state; handled | MTU3 completes status stage |
| SET_CONFIGURATION | Updates USB device state, returns 0 | Installed gadget setup callback |
| CLEAR_FEATURE / SET_FEATURE | `ep0_handle_feature()` result | MTU3 if recognized; callback otherwise |
| GET_STATUS | Queues the two-byte result; handled/error | MTU3 |
| SET_SEL | Queues six-byte data stage; handled/error | MTU3 |
| SET_ISOCH_DELAY | Handled | MTU3 |
| Other standard requests | Returns 0 | Installed gadget setup callback |
| Class/vendor requests | Skips standard handler | Installed gadget setup callback |

At `0xffffff8008ca8094..0x8ca80dc`, the Image checks `mtu+0x508` for the
installed gadget driver, unlocks the MTU lock, reads the setup function at
`driver+0x20`, validates it against the three-entry CFI set, and invokes it
with `(gadget=mtu+0xa0, setup=sp+8)`. It then reacquires the lock and evaluates
the callback return. A missing driver returns `-EOPNOTSUPP` (the `-95`
constant) into the stall route. The three CFI targets are the two Android
setup wrappers (ConfigFS and FASTMETA) and `composite_setup`; see the adjacent
EP0 ISR review and FASTMETA review for exact symbols and addresses.

The available setup-handler audits establish both Android wrappers and the
composite handler are compiled and CFI-allowed. They do not establish which
callback or USB request sequence was active in attempt #103. The former
per-case parity gap is superseded by
`mtu3-ep0-standard-request-cases-source-review-20261203.md`, which compares
all non-default standard-request cases in the Image jump table to the
candidate. This remains semantic/control-flow correspondence, not full
compiler-byte parity for the EP0 function or its transitive callbacks.

No build, test, boot, flash, or device operation was performed.
