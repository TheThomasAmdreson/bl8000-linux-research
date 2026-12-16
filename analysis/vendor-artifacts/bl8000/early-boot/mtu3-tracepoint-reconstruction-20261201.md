# MTU3 tracepoints and call-site reconstruction — 2026-12-01

## Evidence scope

Authority: factory Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35` and its KALLSYMS map `vendor-kallsyms-usb-20261130.txt`. Address-selected pseudocode for the reviewed callers is in `mtu3-trace-callsites-stock-20261201.c`; role callback/call path context is in `ssusb-role-switch-state-machine-20261201.md`. KALLSYMS event symbols prove the tracepoint family is present in this exact Image; pseudocode's static-key loads and callback loops prove selected call sites.

## Trace event ABI map

The vendor `mtu3_trace.h` defines these interfaces. The active reconstruction restores all of them and `mtu3_trace.c` emits the variadic log event.

| Event | Arguments | Exact Image anchor | Active call-site status |
|---|---|---:|---|
| `mtu3_log` | `struct device *dev`, `struct va_format *vaf` | `__tracepoint_mtu3_log=0x1ee22c0`; `mtu3_dbg_trace=0xc2496c`; raw event `0xc238d4` | Existing variadic wrapper; already represented in the reconstructed mailbox/role paths |
| `mtu3_u3_ltssm_isr` | `u32 intr` | tracepoint `0x1ee22e8`; raw event `0xc23b80` | Restored after U3 LTSSM status clear and debug log |
| `mtu3_u2_common_isr` | `u32 intr` | tracepoint `0x1ee2310`; raw event `0xc23ce8` | Restored after U2 common interrupt status clear and debug log |
| `mtu3_qmu_isr` | `u32 done_intr, u32 exp_intr` | tracepoint `0x1ee2338`; raw event `0xc23e50`; caller `mtu3_qmu_isr=0xc2bbc8` | Restored after status read/ack and debug log |
| `mtu3_handle_setup` | `struct usb_ctrlrequest *setup` | tracepoint `0x1ee2360`; raw event `0xc23fc8`; caller `mtu3_ep0_isr=0xc2790c` | Restored immediately after setup packet read |
| `mtu3_alloc_request` / `mtu3_free_request` | `struct mtu3_request *mreq` | tracepoints `0x1ee2388` / `0x1ee23b0`; raw events `0xc24178` / `0xc24178` class | Restored around request allocation/free; Ghidra static-key paths identify both events |
| `mtu3_gadget_queue` / `mtu3_gadget_dequeue` | `struct mtu3_request *mreq` | tracepoints `0x1ee23d8` / `0x1ee2400`; callers `0xc2aab8` / `0xc2ad8c` | Restored in queue completion label and dequeue entry |
| `mtu3_req_complete` | `struct mtu3_request *mreq` | tracepoint `0x1ee2428`; caller `0xc291b4` | Restored after marking endpoint busy, before unlocking |
| `mtu3_prepare_gpd`, `mtu3_complete_gpd`, `mtu3_zlp_exp_gpd` | `struct mtu3_ep *mep, struct qmu_gpd *gpd` | tracepoints `0x1ee2450`, `0x1ee2478`, `0x1ee24a0` | Restored at TX/RX descriptor preparation, completion, and ZLP bypass |
| `mtu3_gadget_ep_enable`, `mtu3_gadget_ep_disable`, `mtu3_gadget_ep_set_halt` | `struct mtu3_ep *mep` | tracepoints `0x1ee24c8`, `0x1ee24f0`, `0x1ee2518`; enable caller `0xc2a3d4` | Restored at corresponding entry/return points from BL8000 source candidate |

Tracepoint globals and event names are also present in the factory KALLSYMS at `0x1b14820..0x1b14898` (`__tracepoint_ptr_*`), `0x1cb3a50..0x1cb3ac8` (`__event_*`), and `0x1ee22c0..0x1ee2518` (`__tracepoint_*`). The associated raw-output, perf, BPF, define-fields, event-type, and CFI jump-table families are indexed in the KALLSYMS map.

## Exact caller confirmations and source correction

- `mtu3_req_complete` Image offset `0xc291b4` (VA `0xffffff8008ca91b4`) uses AArch64 ABI `x0=mep`, `x1=req`, `w2=status`. The decompiler-visible structure offsets are `mep->busy=+0xd5`, `req.status=+0x50`, `req.actual=+0x54`, `req.length=+0x08`, and `mreq->mtu=+0x78`; `trace_mtu3_req_complete` receives the container `mreq`, while `usb_gadget_giveback_request` receives `(mep->ep, &mreq->request)`.
- `mtu3_ep0_isr` pseudocode (`0xc2790c`) contains the setup-event static-key/callback dispatch after setup bytes are read and before the request is handled; source now calls `trace_mtu3_handle_setup(&setup)` at that point.
- `mtu3_req_complete` pseudocode (`0xc291b4`) checks the event static key at `0x9f62430` and dispatches callbacks with the request pointer. The exact Image sequence is: mark `mep->busy`, emit the request event, conditionally unmap the request, emit the completion debug message, unlock `mtu->lock`, give the request back, reacquire the lock, and restore `busy`. The active reconstruction had moved the unlock ahead of unmap/debug; that lock-order mismatch is now corrected to the BL8000 source and Image order.
- `mtu3_alloc_request` pseudocode (`0xc2959c`) checks the `0x9f62390` key and dispatches the allocated request. `mtu3_free_request` pseudocode (`0xc296e8`) checks the `0x9f623b8` key, then takes the endpoint lock, removes the request from `req_list` if present, frees it, and unlocks. The active reconstruction had only `kfree(to_mtu3_request(req))`; it now restores the full list/lock path plus trace calls.
- `mtu3_gadget_ep_enable` pseudocode (`0xc2a3d4`) uses the event key at `0x9f624d0` after the active-endpoint update/unlock. The corresponding event call is restored there. Disable/dequeue/set-halt call positions follow the BL8000 candidate and their exact event/caller/CFI symbols exist in the Image; their whole-function CFG review remains separate.
- `mtu3_qmu_isr` pseudocode (`0xc2bbc8`) checks key `0x9f62340` and dispatches `(qmu_done_status, qmu_status)` to the QMU trace event before processing completion/exception branches; source now has this call.

The reconstructed GPD is byte-oriented (`flag`, `chksum`, `data_buf_len/tx_ext_addr`, `next_gpd`, `buffer`, `buf_len`, `ext_len/rx_ext_addr`, `ext_flag`), unlike the donor's four `__le32` aliases. The trace event still reports the same four 32-bit words: `dw0` is composed from the first four bytes, `dw1`/`dw2` are the two little-endian addresses, and `dw3` is composed from the last four bytes. This preserves the Image's 16-byte descriptor trace without referring to absent `dw0_info`/`dw3_info` fields.

## Limits

Bounded follow-up (2026-12-05): exact full Image bodies for
`mtu3_gadget_dequeue` and `mtu3_gadget_ep_set_halt` were compared against the
active source. Corrected the misplaced set-halt event, moved the dequeue event
before its debug log, and moved `mep->mtu` loads after argument validation to
match Image access order. The set-halt event follows its NULL guard and
`mep->mtu` load. Details and raw instructions:
`mtu3-dequeue-set-halt-trace-source-review-20261205.md` and
`mtu3-dequeue-set-halt-stock-disassembly-20261205.s`.

Adjacent `mtu3_gadget_ep_set_wedge` was also checked at
`0xffffff8008cab1d8..0xffffff8008cab200`: NULL returns `-EINVAL`; otherwise it
sets `mep->wedged=1`, calls `usb_ep_set_halt(ep)`, and propagates the result.
This matches active C and the generic helper's `(ep, 1)` set-halt dispatch.
Function map/listing: `mtu3-gadget-wedge-source-review-20261205.md` and
`mtu3-gadget-wedge-stock-disassembly-20261205.s`. This closes the adjacent
wedge callback only.

The event definitions and listed candidate calls now exist in the active reconstruction. This closes source presence for the trace-event families and the specifically pseudodecompiled call sites. It does not prove object-level tracepoint registration/format parity or every MTU3 trace caller's source-to-instruction equivalence; compiler CFG, remaining event caller sites, trace configuration, and full USB/probe/DT closure remain open. No build or test was run.

Bounded endpoint-dispatch follow-up (2026-12-05): compared non-control
`mtu3_ep_ops` (factory VA `0xffffff8009b14820`, offset `0x1a94820`) and
`init_hw_ep` registration to active source. All eight non-NULL callback slots
resolve to matching CFI jump-table symbols; `.dispose`, `.fifo_status`,
`.fifo_flush`, and `.gsi_ep_op` are NULL in both Image and source. EP0/nonzero
selection also matches. Pointer map and hashes:
`mtu3-ep-ops-table-source-review-20261205.md` and
`mtu3-ep-ops-registration-stock-disassembly-20261205.s`. This closes the
dispatch-table wiring only; full MTU3/USB/boot audit remains open.

EP0 dispatch follow-up (2026-12-05): factory `mtu3_ep0_ops` at VA
`0xffffff8009b146f0` / Image offset `0x1a946f0` has five NULL slots and seven
populated slots: EP0-specific enable/disable/queue/dequeue/halt plus shared
request alloc/free. All pointer identities match factory KALLSYMS and the
active `mtu3_gadget_ep0.c` initializer. EP0 registration from `init_hw_ep`
selects this object; `.set_wedge` is NULL. Exact map and byte hash:
`mtu3-ep0-ops-table-source-review-20261205.md`. This closes the EP0 dispatch
table only; runtime enumeration and full callback/boot parity remain open.

## Trace configuration and Kbuild closure (2026-12-11)

Factory `stock-config-exact-autoconf-20261205.h` defines both
`CONFIG_TRACING` and `CONFIG_TRACEPOINTS`. Its captured config also has
`PERF_EVENTS`, `KPROBES`, `KRETPROBES`, `UPROBES`, `KPROBE_EVENTS`, and
`UPROBE_EVENTS` enabled. Exact Kconfig shows `KPROBE_EVENTS` and
`UPROBE_EVENTS` select `TRACING`; their dependencies are also selected in the
reconstruction defconfig. The active `drivers/usb/mtu3/Makefile` includes
`mtu3_trace.o` when `CONFIG_TRACING` is nonempty, and `mtu3.h` provides a
no-op inline stub for `mtu3_dbg_trace()` when `CONFIG_TRACING` is disabled.
The exact Image exports `mtu3_dbg_trace` at `0xffffff8008ca496c`, and its
mailbox/role callers are present in the retained Image exports.

The active `bl8000_initramfs_defconfig` had only `FTRACE=y` among these
relevant options. Restored the factory selections `PERF_EVENTS=y`,
`KPROBES=y`, `KRETPROBES=y`, `UPROBES=y`, `TRACEPOINTS=y`,
`KPROBE_EVENTS=y`, and `UPROBE_EVENTS=y`; `FTRACE=y` was already present.
Defconfig SHA-256 after this correction:
`c22ab9e0a1abbb6a2e9a6f0643a7d2935ff066750bf8c7c00bede21ecbcca522`.

This closes the source/Kconfig/Kbuild route for the factory MTU3 trace family
at static scope. `TRACING` is selected through Kconfig, not written directly
into defconfig. No post-edit `.config` was generated, so the resulting
resolved options and object list remain unverified until the loading audit
closes. No build or test was run.
