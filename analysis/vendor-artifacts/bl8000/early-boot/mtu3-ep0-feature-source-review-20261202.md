# MTU3 EP0 feature-request source review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Image `ep0_handle_feature` entry resolved by the EP0 setup callsite: `0xffffff8008ca8b14`.
- Retained Image listing for the bounded feature-dispatch/test-mode region:
  `mtu3-ep0-feature-stock-disassembly-20261202.s` (`0xffffff8008ca8b14..0xffffff8008ca8fbc`).
- Candidate source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_gadget_ep0.c`,
  `ep0_handle_feature()`, `ep0_handle_feature_dev()`, `handle_test_mode()`.

## Recovered branches and source comparison

- The helper dispatches on `bRequestType & USB_RECIP_MASK`. Interface
  `FUNCTION_SUSPEND` (`wValue=0`) delegates only at SuperSpeed or faster;
  other interface features return `-EINVAL`. Non-device/non-interface/
  non-endpoint recipients delegate with return 0. This matches the source.
- Endpoint CLEAR/SET_FEATURE accepts only nonzero endpoint numbers,
  `USB_ENDPOINT_HALT` (`wValue=0`), an endpoint below `num_eps`, and an
  enabled descriptor. Direction selects `in_eps` versus `out_eps`; the Image
  arrays are at `mtu+0x68/+0x70`, with `struct mtu3_ep` stride `0xd8`,
  descriptor at `mep+0xc8`, and `wedged` byte at `mep+0xd4`. A wedged endpoint
  returns handled without changing its halt state. Otherwise the Image calls
  `mtu3_ep_stall_set(mep, set)` at `0xffffff8008ca5668`. This matches the
  candidate checks and call contract.
- Device `REMOTE_WAKEUP` (`wValue=1`) updates the packed wakeup state from
  the `set` argument and returns handled. Device `TEST_MODE` (`wValue=2`)
  requires SET_FEATURE, exact HIGH speed, and a zero low byte of `wIndex`;
  the high byte must select one of TEST_J, TEST_K, TEST_SE0_NAK, or
  TEST_PACKET. The recovered mode values are 2, 4, 1, and 8 respectively.
  Invalid combinations return `-EINVAL`. Source conditions and mode table
  match the Image.
- The TEST_PACKET branch emits the 53-byte test packet to FIFO0. Valid test
  mode writes the EP0 status-stage bits, polls until DATAEND clears using the
  source's atomic polling helper, writes the selected mode to MAC
  `+0x2414`, sets EP0 state to SETUP, and returns handled. The retained
  instructions show the FIFO writes, CSR transition, polling loop, test-mode
  register write, and state update in this order.
- U1_ENABLE (`0x30`) and U2_ENABLE (`0x31`) are accepted only at SuperSpeed
  or faster while the gadget is CONFIGURED. The Image updates LINK_POWER_CONTROL
  at MAC `+0x1610` bit 1 for U1 and bit 0 for U2, then updates the matching
  packed state flags at `mtu+0x5ac` (U1 bit 6, U2 bit 5). Set and clear paths
  match the source. Other device feature selectors return `-EINVAL`.

No semantic mismatch was found in this bounded feature-handler review. Exact
compiler parity, dynamic-debug/trace string expansion, and the complete
TX_END-to-callback route remain open. The internal queue helper and generic
request completion are separately reviewed in `mtu3-ep0-queue-source-review-20261202.md`
and `mtu3-ep0-rx-state-source-review-20261202.md`. This review does not
establish which requests ran in attempt #103. No build or device operation
was performed.
