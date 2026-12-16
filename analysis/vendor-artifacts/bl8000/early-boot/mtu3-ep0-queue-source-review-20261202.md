# MTU3 EP0 request queue helper review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- The setup/GetStatus callsites resolve to Image address `0xffffff8008ca8fbc`
  with arguments `(ep0, &mtu->ep0_req)`, matching static source helper
  `ep0_queue(struct mtu3_ep *, struct mtu3_request *)`.
- Retained bounded listing: `mtu3-ep0-queue-stock-disassembly-20261202.s`,
  `0xffffff8008ca8fbc..0xffffff8008ca9160`.
- Candidate: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_gadget_ep0.c`,
  `ep0_queue()`.

## Source comparison

1. The Image gets `mtu` through `mep+0x60`. A single 64-bit store at
   `mreq+0x50` writes status `-EINPROGRESS` and zeroes the adjacent
   `request.actual`; it then stores the MTU pointer at `mreq+0x78`. This
   matches source initialization order/effects.
2. Valid EP0 states are exactly SETUP/TX/RX (numeric 1..3). Other states
   log the decoded state and return `-EINVAL`. The unsigned range check
   (`state-1 >= 3`) matches the source switch; TX_END and STALL are rejected.
3. With `delayed_status` set (packed flag bit 8 at `mtu+0x5ac`), stock clears
   that flag, writes EP0CSR with `EP0_SETUPPKTRDY | EP0_DATAEND` after
   preserving the W1C mask, and returns zero without inserting or giving back
   the request. This matches the candidate delayed-status branch.
4. Otherwise, a nonempty EP0 request list returns `-EBUSY`. An empty list
   receives the request via `list_add_tail`; Image offsets map the list head
   to `mep+0x88`, its previous pointer to `mep+0x90`, and request list node
   to `mreq+0x60`, consistent with the active structures and source call.
5. Only state TX (numeric 2) immediately calls the EP0 TX handler at
   `0xffffff8008ca86a0`; SETUP and RX leave the queued request pending.
   Successful insertion returns zero. This matches the source.

No semantic mismatch was found in this helper slice. The public
`mtu3_ep0_queue()` wrapper, `ep0_tx_state()`, and `mtu3_req_complete()` now
have separate bounded reviews. Trace registration/compiler parity and the
external gadget callback's runtime behavior remain separate audit items. No
build or device operation was performed.
