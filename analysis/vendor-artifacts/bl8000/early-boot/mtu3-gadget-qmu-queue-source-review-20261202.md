# MTU3 gadget queue to QMU descriptor publication review

Date: 2026-12-02  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Exact Image entries and ABIs

| Symbol | Image VA / offset | AArch64 inputs |
|---|---|---|
| `mtu3_gadget_queue` | `0xffffff8008caaab8` / `0x00c2aab8` | `x0=usb_ep *`, `x1=usb_request *`, `w2=gfp_flags` |
| `mtu3_qmu_resume` | `0xffffff8008cab28c` / `0x00c2b28c` | `x0=mtu3_ep *` |
| `mtu3_prepare_transfer` | `0xffffff8008cab2e8` / `0x00c2b2e8` | `x0=mtu3_ep *` |
| `mtu3_insert_gpd` | `0xffffff8008cab310` / `0x00c2b310` | `x0=mtu3_ep *`, `x1=mtu3_request *` |

The entries are bounded by the next exact KALLSYMS symbol. Raw instructions are
in `mtu3-gadget-queue-stock-disassembly-20261202.s`,
`mtu3-qmu-resume-stock-disassembly-20261202.s`,
`mtu3-prepare-transfer-stock-disassembly-20261202.s`, and
`mtu3-insert-gpd-stock-disassembly-20261202.s`. Active source files are
`drivers/usb/mtu3/mtu3_gadget.c` and `drivers/usb/mtu3/mtu3_qmu.c`.

## Gadget request queue

`mtu3_gadget_queue()` rejects a null endpoint/request (`-EINVAL`), a missing
request buffer (`-ENODATA`), a request owned by a different endpoint
(`-EINVAL`), lengths greater than 65,532 (`-EOPNOTSUPP`), and a disabled
endpoint (`-ESHUTDOWN`). It clears `actual`, sets `status=-EINPROGRESS`, and
maps the request for DMA using the controller gadget and the endpoint's
direction. A DMA-map error returns directly.

With `mtu->lock` held using irqsave, it checks whether the next ring slot
would equal the dequeue pointer. This reserves one GPD and returns `-EAGAIN`
when the ring is full. Otherwise it appends the request to `mep->req_list`,
calls `mtu3_insert_gpd()`, then `mtu3_qmu_resume()`. The lock is released
before the queue tracepoint and the function returns the saved status. These
checks, call order, lock extent and error codes match the active C source.
The mapped request is not unmapped on the full-ring `-EAGAIN` branch in
either the Image or current source; this is an observed shared behavior, not
a change made in this pass.

`mtu3_prepare_transfer()` advances a temporary enqueue pointer with ring
wraparound and returns whether the next pointer equals dequeue. Thus one
descriptor remains unused to distinguish a full ring from an empty ring.

## Descriptor fields and checksum mismatch

`mtu3_insert_gpd()` branches on `mep->is_in`, preparing TX and RX layouts
inline in the Image. Both paths clear the low descriptor word first, write
the request buffer and next-GPD addresses, encode the request length and
upper DMA-address portions, clear HWO on the next GPD, and set IOC/HWO only
after a data-memory barrier. The stock Image has an additional format branch
on `mtu+0x5ac` bit 9: it selects 16-bit versus 20-bit length and corresponding
high-address encodings. This is a real binary branch, but it is not reachable
through the audited factory initialization path. `ssusb_gadget_init()` obtains
`struct mtu3` from `devm_kzalloc` at `0xffffff8008ca67dc`. More decisively,
the same function reads the hardware version, stores its upper half at
`mtu+0x5b0`, then explicitly clears `mtu+0x5ac` bit 9 with
`and w8,w9,#0xfffffdff` / `strh` at `0xffffff8008ca6944..0x8ca6948`. A
whole-Image `llvm-objdump` scan for `[xN,#0x5ac]` references in the MTU3 Image
range `0xffffff8008ca0000` through `0xffffff8008caffff` shows the GPD branch
only reads bit 9 at `0xffffff8008cab374`, `0xffffff8008cab3cc`,
`0xffffff8008cab474`, and `0xffffff8008cab50c`. Stores in the same range are
read/modify/write updates for other packed flags; none sets bit 9. The probe
and gadget initialization listings likewise contain no write setting it.
Thus the Image's effective format on its normal initialization path is the
legacy layout, which the reconstruction emits. The completion loop also
extracts `request.actual` with the same bit-9-dependent `0xffff` versus
`0xfffff` mask (TX instruction at `0xffffff8008cabeb4`; RX equivalent later
in the same ISR), while the reconstruction reads the 16-bit legacy length.
The alternate format's descriptor and completion behavior is recorded but
its enabling path is not part of reachable factory behavior established so
far. The explicit initialization clear plus the no-set scan establish the
normal factory path more strongly than zero allocation alone; this does not
rule out memory corruption.

The other Image consumer of this bit is the conditional `U3D_QFCR =
0xffffffff` write in `mtu3_link_isr`; the same zero-initialization and no-set
result make that branch unreachable under normal initialization. A donor-tree
cross-check is consistent but is not the basis of the conclusion: donor code
calls the corresponding capability `gen2cp`, derives it from `hw_version`,
then explicitly forces it to zero in its core initialization. The factory
Image's explicit bit-9 clear and observed writes are the controlling evidence.

The checksum byte at GPD `+1` is zeroed with the initial low-word clear. The
following Image stores and masks preserve it as zero; there is no
`qmu_calc_checksum()` call, 16-byte summation loop, or checksum-byte write in
the bounded `mtu3_insert_gpd` body. The Image does emit `dmb ish` immediately
before setting HWO in both TX and RX branches.

This exposed and corrected a source mismatch: active
`mtu3_qmu.c` had imported generic Linux `qmu_calc_checksum()` calls for both
ordinary descriptors, writing a nonzero checksum and placing a barrier
inside the helper. Those calls/helper are removed; each path now uses
`smp_mb()` immediately before setting HWO, matching the observed publication
order while retaining the zero checksum byte produced by descriptor
initialization. This correction is based on the exact Image, not donor code.

## Resume register path and limits

`mtu3_qmu_resume()` selects the TXQCSR (`0x600` base) for IN or RXQCSR
(`0x500` base) for OUT, adds `epnum * 16`, writes `QMU_Q_RESUME`, reads the
same CSR, and writes RESUME a second time if QMU_ACTIVE is still clear. The
Image emits the corresponding store/load barriers; this matches the active
source's two-attempt resume behavior. Direct entry from the queue function
is established at `0xffffff8008caac24`.

No mismatch was found in the request checks, ring-full path, queue locking,
GPD publication ordering or resume sequence after the checksum correction.
Open work includes full register-helper/CFI and ISR compiler parity, all GPD
helper/error paths, whole-controller supplier/config closure, and attributing
the exact endpoint and final DT/runtime path to attempt #103. The bit-9
alternate format is documented as present in the Image but unreachable via
the audited factory initialization path. No build, test, boot, flash, or
device operation was performed.

## Ring-capacity correction (2026-12-04)

The preceding comparison did not check the shared ring-capacity constant.
Exact `mtu3_gpd_ring_alloc` and the inlined completion/next-GPD paths establish
144 entries (`0x900` bytes, 16-byte stride, last index `0x8f`), while active
source then had `MAX_GPD_NUM=64`. This mismatch has since been corrected to 144
in `mtu3_qmu.h`; the evidence and field-level audit are recorded in
`mtu3-gpd-ring-allocation-source-review-20261204.md`. Thus the prior “No
mismatch” sentence applies only to the listed queue checks, locking,
publication, and resume behavior, and is not a claim that ring capacity had
been verified at that time.
