# MTU3 gadget endpoint enable and configuration review

## Image entries and ABIs

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `mtu3_gadget_ep_enable`: `0xffffff8008caa3d4` (`0x00c2a3d4`), bounded by
  `mtu3_gadget_ep_disable` at `0xffffff8008caa834`; ABI
  `x0=usb_ep *`, `x1=usb_endpoint_descriptor *`.
- Inlined `mtu3_ep_enable`: begins after input validation in the same body.
- `mtu3_config_ep`: `0xffffff8008ca6030` (`0x00c26030`), next
  `mtu3_deconfig_ep` at `0xffffff8008ca6518`; ABI
  `x0=mtu3 *`, `x1=mtu3_ep *`, `w2=interval`, `w3=burst`, `w4=mult`.
- `mtu3_deconfig_ep`: `0xffffff8008ca6518` (`0x00c26518`), inlined into
  endpoint setup unwind and called by endpoint disable.
- `mtu3_gadget_ep_disable`: `0xffffff8008caa834` (`0x00c2a834`), bounded by
  `mtu3_gadget_queue` at `0xffffff8008caaab8`.
- Raw listings: `mtu3-gadget-ep-enable-stock-disassembly-20261202.s`,
  `mtu3-config-ep-stock-disassembly-20261202.s`, and
  `mtu3-deconfig-ep-stock-disassembly-20261202.s`.
- Candidate source: `drivers/usb/mtu3/mtu3_gadget.c` and `mtu3_core.c`.

## Validation and endpoint state

The Image rejects NULL endpoint/descriptor, non-ENDPOINT descriptors, zero
`wMaxPacketSize`, endpoint-number mismatch, and descriptor direction mismatch
with `-EINVAL`. An already-enabled endpoint logs a one-time warning and
returns success without reconfiguration. Under `mtu->lock` with IRQ save it
stores `desc` and `ep->comp_desc`, configures the endpoint, and on success
clears `busy`/`wedged`, sets `MTU3_EP_ENABLED`, and increments `active_ep`.
All post-lock exits release the lock, emit the endpoint-enable trace, and
return the configuration result. This matches the active
`mtu3_gadget_ep_enable()` control flow.

The inlined setup derives endpoint type, the low 11 bits of max packet,
interval, burst, mult, and slot from speed and descriptor fields. For
SuperSpeed/SuperSpeedPlus it clamps periodic `bInterval` to 1..16 and stores
interval minus one; isochronous endpoints derive mult from the companion
descriptor, and all types take burst from that descriptor. For High Speed,
periodic endpoints derive burst from `wMaxPacketSize[12:11]`. Other speeds
leave interval/burst/mult zero. Interrupt endpoints use slot zero; others use
the controller slot. These values and assignments match the candidate C
source.

## FIFO and register programming

`mtu3_config_ep()` first asks `ep_fifo_alloc()` to reserve a segment for
`mep->maxp`. Image calls `bitmap_find_next_zero_area_off` at
`0xffffff8008650d30` and `__bitmap_set` at `0xffffff8008650c24`; it records
the FIFO segment size, total size, and address in the endpoint object. Failure
logs and returns `-ENOMEM` before programming endpoint registers. On success,
the segment size is converted to a log2 encoding.

TX and RX use separate CSR construction paths. Both set max packet and
DMA-request enable in CSR0; set burst, slot, packet-count and multiplier in
CSR1; encode FIFO address and segment size in CSR2; and add transfer type,
plus interval for isochronous/interrupt endpoints. The corresponding QMU done
interrupt bit is enabled in QIESR0, then CSR0/1/2 are written to the direction
and endpoint-indexed register bank. The Image's packed `mtu+0x5ac` bit-9
branch selects alternate packet-count/multiplier encodings, but the separate
initialization review proves `ssusb_gadget_init()` clears bit 9 and no later
MTU3 write sets it in the normal factory path. Therefore the fixed legacy
macros in the reconstruction match the reachable format. Debug reads are
diagnostic only and do not change the programmed values.

After configuration succeeds, the Image allocates the GPD ring. If ring
allocation fails it calls `mtu3_deconfig_ep()` to zero the endpoint CSRs,
disable the matching QMU done interrupt, reset the endpoint, and release the
FIFO bitmap allocation, then returns the original error. On success it calls
`mtu3_qmu_start()`, clears `busy` and `wedged`, marks the endpoint enabled and
increments the active count. This matches the candidate's resource rollback
and enable sequence.

The adjacent disable path also matches the candidate. It emits the trace
before checking `MTU3_EP_ENABLED`; an already-disabled endpoint warns and
returns zero. Otherwise it takes the IRQ-safe lock, calls the inlined
`mtu3_ep_disable()`, clears the enabled flag, decrements `active_ep`, and
unlocks. The helper stops QMU, drains queued requests with `-ESHUTDOWN`,
deconfigures endpoint CSRs and its done interrupt, resets the hardware
endpoint, releases the FIFO bitmap, frees the GPD ring, and clears descriptor,
type, and endpoint-flag fields. The nuke helper sets `busy=1`; when its request
list is empty it returns without flushing, while a nonempty non-control
endpoint is flushed before givebacks. The Image ordering, arguments, and
state updates match `mtu3_ep_disable()` and `mtu3_gadget_ep_disable()`.

## Limits

This closes the bounded endpoint enable/configuration/disable paths against
the candidate source. It does not establish which endpoint descriptors ACM
used on attempt #103, the live FIFO capability values, or exact CFI/compiler
parity for every register helper. No build, test, boot, flash, or device
operation was performed.

## Correction — factory custom endpoint masks (2026-12-13)

The earlier bounded comparison missed the final custom-register branch in
`mtu3_config_ep()`. Factory Image writes per-endpoint masks at MAC `+0x828`
and `+0x860` after TX/RX CSR setup; active source omitted them. The exact
conditions and minimal source correction are recorded in
`mtu3-config-ep-custom-register-image-source-review-20261213.md`. This
supersedes the prior statement that endpoint register programming fully
matched. The factory `mtu3_deconfig_ep()` body was also re-exported and
compared: it toggles `U3D_EP_RST` at MAC `+0x804` with the same direction mask
as active `mtu3_ep_reset()`, and does not clear `+0x828/+0x860`; the active
teardown therefore retains those masks exactly like the Image. See
`mtu3-deconfig-ep-reset-image-source-review-20261213.md`. All other slices in
that earlier review retain their original scope.

## Factory Image `saving` / endpoint-slot correction (2026-12-11)

The earlier statement above that non-interrupt slot simply comes from the
controller slot was incomplete. Exact Image instructions at
`mtu3-gadget-ep-enable-stock-disassembly-20261202.s:132-141` show the initial
slot assignment followed by a conditional override: if slot is nonzero and
the speed value is unsigned >= 4, load `mtu+0x5b8`; value 1 forces slot 0,
value 2 forces slot 4, otherwise preserve the initial slot. In the Linux
4.19 speed enum this condition is `g.speed > USB_SPEED_HIGH` (it also admits
the enum's otherwise unused WIRELESS value 4). The offset is independently
confirmed as the `saving` sysfs field by
`ssusb-dr-sysfs-callbacks-image-export-20261211.txt`.

The active reconstruction now has `ep_slot_mode` after the gadget-ready flag
and applies this override in `mtu3_ep_enable()`. This corrects the earlier
omission; the remainder of the bounded endpoint setup, register, rollback,
and teardown analysis above is unchanged. No compile or test was run.
