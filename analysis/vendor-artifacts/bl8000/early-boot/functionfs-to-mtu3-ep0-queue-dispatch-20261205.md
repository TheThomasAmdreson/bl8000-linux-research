# Factory FunctionFS request to MTU3 EP0 queue dispatch — 2026-12-05

## Exact factory Image evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
`usb_ep_queue` is KALLSYMS `0xffffff8008cda778` (Image offset `0xc5a778`);
the bounded raw instructions are in
`usb-ep-queue-stock-disassembly-20261205.s`, SHA-256
`1115dbea34bb440e442f6f9b182cb5d8fcd4f3e5d2c580ac9520c1cc1ea0aed2`.
Its CFI entry and the two MTU3 queue thunks are in
`usb-ep-queue-cfi-thunks-stock-disassembly-20261205.s`, SHA-256
`920e462798b26a05915a9352ae687c62769acd8b15f2a244940e0596808f1b73`.

## Dispatch path and pointer values

The caller ABI at `usb_ep_queue` is `x0=ep`, `x1=req`, `w2=gfp_flags`.
Factory instructions load `ep->ops` from `ep+0x10`, then the queue slot from
`ops+0x28`. They check the pointer against the queue callback's CFI type,
restore `(ep, req, gfp_flags)` into `x0-x2`, and dispatch with `blr x8`.
The routine returns the callback result (or its own endpoint warning/error)
and emits the `usb_ep_queue` tracepoint path.

Exact factory Image KALLSYMS gives the immutable operation-table bases:

| Object / member | Factory address / value | Resolution |
|---|---:|---|
| `mtu3_ep0_ops` | object `0xffffff8009b146f0` | Image data object |
| `mtu3_ep0_ops.queue` | object `+0x28` → `0xffffff8009254fa0` | CFI thunk |
| thunk `0xffffff8009254fa0` | direct branch to `0xffffff8008ca8910` | `mtu3_ep0_queue` |
| `mtu3_ep_ops` | object `0xffffff8009b14820` | non-control endpoint table |
| `mtu3_ep_ops.queue` | object `+0x28` → `0xffffff8009254fa4` | CFI thunk |
| thunk `0xffffff8009254fa4` | direct branch to `0xffffff8008caaab8` | `mtu3_gadget_queue` |

The offsets are independently consistent with active source:
`include/linux/usb/gadget.h::struct usb_ep_ops` lays out `enable`, `disable`,
`dispose`, `alloc_request`, and `free_request` before `queue`, placing it at
`+0x28` for 64-bit pointers. In `mtu3_gadget.c::init_hw_ep()`, `epnum==0`
assigns `mep->ep.ops = &mtu3_ep0_ops` and stores that endpoint in
`mtu->g.ep0`; nonzero endpoints receive `mtu3_ep_ops`. The source table
initializer in `mtu3_gadget_ep0.c` assigns `.queue = mtu3_ep0_queue`.

## Join to FunctionFS EP0 and MTU3 callback reviews

The previously reviewed factory `__ffs_ep0_queue_wait` calls this exact
`usb_ep_queue` symbol with `ep0`, its request, and `GFP_ATOMIC`. Under the
factory MTU3 EP0 operation table, the CFI-checked callback resolves to
`mtu3_ep0_queue`. Its public callback contract and internal EP0 state/request
handling were already reconciled with active source in
`mtu3-ep0-public-queue-source-review-20261202.md` and
`mtu3-ep0-queue-source-review-20261202.md`; the internal EP0 TX path is in
`mtu3-ep0-tx-state-source-review-20261202.md`. This closes the static call
chain:

`FunctionFS read/write → __ffs_ep0_queue_wait → usb_ep_queue → ep->ops->queue → mtu3_ep0_queue`.

The source's `init_hw_ep()` object assignment and exact Image data-table
values establish the endpoint-operation dispatch. The separate exact-Image
role-switch review establishes the MTU3 controller's device/gadget activation
path. This is static source/Image linkage; it does not prove a specific host
control request or FunctionFS userspace response occurred in the saved stock
capture, and it does not establish a ConfigFS link-tree snapshot. No build,
test, boot, device operation, reboot, or flash was performed.

## Active source fingerprints

| Source | SHA-256 |
|---|---|
| `drivers/usb/gadget/udc/core.c` | `b2c6ef16937b949be3d359f4bb113000a93be5938cd56e40c6da9668dc4386e6` |
| `drivers/usb/mtu3/mtu3_gadget.c` | `cd392ebc79ee0d4f323bf6ed8435d16117c6a1db97b18df1211e3aab83708e66` |
| `drivers/usb/mtu3/mtu3_gadget_ep0.c` | `3bcbae6ab1db0c10203419e731b0388ea77ecbf5cf410392ac1895c3505920e6` |
| `include/linux/usb/gadget.h` | `726ddb38929be83298ba8f320cc687d8c5d88ba4e978c591c5a82b0bd49d3805` |
