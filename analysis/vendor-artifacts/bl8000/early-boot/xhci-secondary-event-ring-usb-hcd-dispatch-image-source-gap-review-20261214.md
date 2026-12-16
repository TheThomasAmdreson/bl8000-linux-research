# Factory xHCI secondary event-ring USB-core dispatch

Date: 2026-12-14  
Scope: static Image-to-source review of the public USB-core dispatch path for
the factory xHCI secondary event-ring callbacks. No runtime, build, or device
claim is made.

## Artifact identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved `bl8000-vendor-4.19-corrected` Ghidra project was queried read-only
with analysis disabled. The focused five-function batch is retained in
`usb-hcd-sec-event-callbacks-readonly-export-20261214.log`; split raw listings,
pseudocode and incoming/outgoing references are alongside it. The API entry
`usb_sec_event_ring_setup` was exported in a second focused read-only pass.
KALLSYMS resolution is retained in
`usb-hcd-sec-event-ring-kallsyms-20261214.txt`.

Active-source hashes checked:

| File | SHA-256 |
|---|---|
| `drivers/usb/core/hcd.c` | `5cf60a306ed125ef10a2b0735266a3bf33749f0fa0838e422e9d919bf1633a07` |
| `include/linux/usb/hcd.h` | `49e6e9d0c59e2c24eb760fdf0b938dca07b0b4358d7ee87391b19c9b9b0f25b1` |
| `drivers/usb/host/xhci.c` | `4312e211dafc4c4566f029576243261e7e69d4467b35d2b7c499a17874c3dbb8` |

## Factory dispatch recovered

KALLSYMS identifies these factory functions:

| Symbol | Address | Behavior seen in the checked body |
|---|---:|---|
| `usb_sec_event_ring_setup` | `0xffffff8008c7de64` | If the 32-bit field at argument `+0x18` is nonzero, calls `usb_hcd_sec_event_ring_setup`; otherwise returns zero. |
| `usb_sec_event_ring_cleanup` | `0xffffff8008c7de8c` | Calls `usb_hcd_sec_event_ring_cleanup`. |
| `usb_get_sec_event_ring_phys_addr` | `0xffffff8008c7dea0` | If argument `+0x18` is nonzero, calls `usb_hcd_get_sec_event_ring_phys_addr`; otherwise returns zero. |
| `usb_hcd_sec_event_ring_setup` | `0xffffff8008c89c98` | Reads the helper state/driver fields, loads callback slot `+0x168`, performs the Image's indirect-call/CFI check, and forwards two arguments. |
| `usb_hcd_sec_event_ring_cleanup` | `0xffffff8008c89d1c` | Same wrapper pattern, loading callback slot `+0x170` and forwarding two arguments. |
| `usb_hcd_get_sec_event_ring_phys_addr` | `0xffffff8008c89da0` | Same wrapper pattern, loading callback slot `+0x178` and forwarding three arguments. |

The Image's `xhci_hc_driver` object is at `0xffffff8009b149b0`. The CFI
function pointer for `xhci_sec_event_ring_setup` is referenced at
`0xffffff8009b14b18`, exactly `+0x168` from that object; the pointer table
and CFI entry were independently recorded in
`xhci-secondary-event-table-references-20261214.txt`. The active
`include/linux/usb/hcd.h` ends `struct hc_driver` with `port_power` at line
408 and declares none of these three appended callbacks. Active `hcd.c` and
`xhci.c` contain none of the six factory API/helper names. This establishes a
missing USB-core API/callback slice in the reconstruction. It does not by
itself prove a runtime call, the full enclosing source types, or whether an
external module consumes the exported API.

The API symbols `usb_sec_event_ring_setup`,
`usb_sec_event_ring_cleanup`, and `usb_get_sec_event_ring_phys_addr` have
factory `__ksymtab` entries. The saved xrefs show setup/cleanup/phys-address
wrappers reaching the corresponding `usb_hcd_*` helpers; the helper bodies
dispatch through the three consecutive driver callback slots. The checked
Image reference database records no ordinary code caller to the exported
setup API, so caller/module use remains open. This is consistent with an API
export, not proof of any particular module or execution.

## Source comparison and limits

Before the correction below, the active files had no matching function
declarations or implementations; `rg` over the bounded HCD core/header/xHCI
paths returned no occurrence of these factory names. This established a
confirmed source gap. At that point the helper argument and HCD-field mapping,
exported-API caller flow, and secondary-ring ownership/unwind were still open.
Do not infer that a second ring was active on a particular boot.

## Image-backed generic USB-core restoration

After the comparison source suggested the type names, the checked Image
branches were mapped back to the active 4.19 declarations: the `+0x18` test on
the public API argument is `usb_device.state == USB_STATE_NOTATTACHED`; the
HCD wrapper's pointer load at device `+0x48` follows `udev->bus`, and its
`+0x160` bit-5 check is `HCD_RH_RUNNING(hcd)`. The subsequent HCD driver pointer
and three callback loads match `hcd->driver` and the slots below. These are
source-layout mappings supported by Image instructions and source composition;
no compiled-object ABI claim is made.

Restored the six generic API/helper bodies, their declarations, and the three
tail callback members in active `usb.c`, `hcd.c`, `usb.h`, and `hcd.h`. The
three consecutive slots are confirmed directly from the factory object:
`xhci_hc_driver +0x168` → setup CFI target, `+0x170` → cleanup CFI target, and
`+0x178` → physical-address CFI target. Exact bytes and names are in
`xhci-hc-driver-secondary-event-callback-bytes-20261214.txt`. The source edits
match the checked state gates, callback order, arguments, and returns.

Post-edit hashes:

| File | SHA-256 |
|---|---|
| `drivers/usb/core/hcd.c` | `73d9b2c30dc2aced148e05c72fddcea27b3e0bfaf9abeacb127d69beebf66c61` |
| `drivers/usb/core/usb.c` | `a0f1634d71a0f771fa159080ac21f1bcbcd41d9548001cf9409db9bf8f0ac6d2` |
| `include/linux/usb/hcd.h` | `e1c35010631e5d83dac5dba29ec804b1668612007717f4743f3bda29db308247` |
| `include/linux/usb.h` | `5f78e68a9fe9fd7f1ebe3388a029f892efce86fa69ecfc6949c44d7612cac705` |
| `drivers/usb/host/xhci.c` | `4312e211dafc4c4566f029576243261e7e69d4467b35d2b7c499a17874c3dbb8` |

This closes only the generic USB-core API/callback declaration slice. The
active `xhci.c` still does not install these three callbacks, and active
`xhci-mem.c`/`xhci.h` still lack their secondary-ring implementation and
fields. Those Image-backed gaps keep this branch open. No build or test was
run.

Next: recover `xhci_get_sec_event_ring_phys_addr` from its factory body, then
compare the three xHCI callback implementations and event-ring owner/unwind
against active source. Separately identify any external-module consumer of the
exported setup API only if a module image exists; the factory kernel Image
contains no ordinary code caller in the recorded xrefs. Final LK FDT and #103
runtime state are not required to establish the source gap. No build, test,
config generation, device access, boot, or flash was performed.

## Correction — active source restoration verified (2026-12-14)

The reconstruction-gap statements above describe the source snapshot at the time of this review and are superseded by the later factory-backed restoration in `xhci-secondary-event-ring-image-source-recovery-20261214.md`. The active tree now contains `xhci_get_sec_event_ring_phys_addr()` and the `xhci_hc_driver` callback assignment, plus secondary-ring storage, setup, handler, init and cleanup. Current active source hashes match the restoration report exactly: `xhci.c` `f6550aa168f4c17d780be6e64ed3b8cde41cc6d046272c755855627eb4687d49`; `xhci-mem.c` `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`; `xhci.h` `296851de6cfcc4bc81fc7e54ddf014840553786df226647732eb51701db10bbf`. Factory Image SHA-256 remains `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

The checked slice now has source implementations for the factory getter at `0xffffff8008cb4c28`, setup `0xffffff8008cbb100`, cleanup `0xffffff8008cba594`, handler `0xffffff8008cba3dc`, event-ring init `0xffffff8008cbb214`, event-ring cleanup `0xffffff8008cba874`, and common setup `0xffffff8008cbaee0`. Factory's getter strict `intr_num > max_interrupters` comparison is intentionally preserved despite setup/cleanup using `>=`; that Image boundary inconsistency is documented, not corrected. Callback-table slots `+0x168/+0x170/+0x178` are supported by factory bytes/CFI evidence.

This closes the previously reported *source absence* for this bounded secondary-ring implementation; it does not establish an in-image normal indirect caller, runtime index, or secondary-ring use on a given boot. Checklist row 66 remains Partial for broader MTU3/xHCI startup and provider branches. No source changes were made while writing this correction. Static only.
