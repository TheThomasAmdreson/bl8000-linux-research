# Factory FunctionFS EP0 queue/wait helper — 2026-12-05

## Artifact and symbol

Target is the exact factory ARM64 Image
`analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved gzip source `build/usb-probe/stock/kernel` decompresses to that same
SHA-256. Function `__ffs_ep0_queue_wait` is at
`0xffffff8008cee6dc..0xffffff8008cee79b` (end exclusive), as bounded by the
adjacent FunctionFS KALLSYMS entries. Raw Image instructions:
`ffs-ep0-queue-wait-stock-disassembly-20261205.s`, SHA-256
`46e15e2bec81d2b99a9935a7629508b370031d26700f470e724093bf92f48c3a`.

Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/gadget/function/f_fs.c`,
`__ffs_ep0_queue_wait(struct ffs_data *ffs, char *data, size_t len)`.
At entry, AArch64 ABI is `x0=ffs`, `x1=data`, `x2=len`; the function returns
the EP0 request result or a negative errno in `w0`.

## Recovered field and control-flow map

| Image evidence | Source meaning |
|---|---|
| `ldr x19,[x0,#0x30]` | `ffs->ep0req` |
| `ldrh w8,[x0,#0x76]`; compare `len`; `cset hi`; `bfi` into request word at `req+0x28`, bit 17 | `req->zero = len < le16_to_cpu(ffs->ev.setup.wLength)` |
| `ffs+0x78` passed to direct call `0xffffff8009242d30` | releases `ffs->ev.waitq.lock` with IRQ restore, per source order and caller contract |
| `str x1,[req]`; `str w2,[req+8]` | assign `req->buf=data`, `req->length=len` |
| if `data==NULL`, stores `0xDEADBABE` to `req->buf` | zero-length poisoned buffer required by UDC API |
| `str wzr,[ffs,#0x38]!` | reset `ep0req_completion.done` before submitting request |
| gadget's EP0 at `[ffs->gadget+0x40]`, request, flags `0x480000` passed to `0xffffff8008cda778` | `usb_ep_queue(ep0, req, GFP_ATOMIC)`; call target is independently named `usb_ep_queue` in retained KALLSYMS |
| negative queue result returns directly | preserve UDC queue error |
| direct call `0xffffff800923e514`; zero continues | interruptible completion wait; zero means completed |
| completion path writes zero to `ffs+0x64`, then returns `req->status` if nonzero, otherwise `req->actual` | set `FFS_NO_SETUP`; return completion status/length |
| interrupted wait calls direct target `0xffffff8008cda90c`; returns `-EINTR` | dequeue the EP0 request, then return `-EINTR` |

The register and memory flow matches the active C body, including request
buffer substitution, completion reset, GFP_ATOMIC submit, interruptible wait,
setup-state clear only after successful completion, and dequeue on signal.
The helper is shared by the `ffs_ep0_read()` OUT-data path and the
`ffs_ep0_write()` IN-response path documented in
`functionfs-ep0-read-state-machine-review-20261205.md` and
`functionfs-descriptor-stream-ingest-review-20261205.md`.

## Evidence boundary

This closes the raw-instruction/source control-flow slice for this helper.
The direct targets `0xffffff8009242d30`, `0xffffff800923e514`, and
`0xffffff8008cda90c` were not independently name-resolved in the bounded
FunctionFS symbol extract; their roles are attributed from the exact active
source and callsite dataflow. It does not show that factory userspace handled
a particular setup request, prove runtime ConfigFS function links, or prove
compiler-byte identity. No kernel build, test, phone operation, boot, reboot,
or flash was performed.
