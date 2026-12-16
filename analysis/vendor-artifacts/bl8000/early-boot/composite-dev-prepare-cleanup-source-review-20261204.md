# Composite device prepare/cleanup source comparison

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
VA base: `0xffffff8008080000`  
Source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/gadget/composite.c`

## `composite_dev_prepare`

Image entry `0xffffff8008cd39b4`, ABI
`int composite_dev_prepare(composite=x0, cdev=x1)`, ends at the next exact
KALLSYMS function `composite_os_desc_req_prepare` at
`0xffffff8008cd3ab4`. The Image obtains `cdev->gadget` (`cdev+0`), allocates
an ep0 request from `gadget->ep0` with GFP argument `0x006000c0` (`GFP_KERNEL`),
and stores it at `cdev+8`. A missing request returns `-ENOMEM`. It then
allocates a `0x1000`-byte request buffer with flags `0x006080c0`
(`GFP_KERNEL | __GFP_ZERO`), stores it through `req->buf`, and returns
`-ENOMEM` through the ep-request cleanup if that allocation fails. The
candidate had used `kmalloc(..., GFP_KERNEL)`, which omitted the Image's
zeroing bit; this is now `kzalloc(..., GFP_KERNEL)`.

The Image calls `device_create_file(&gadget->dev, &dev_attr_suspended)`.
On failure, it frees the request buffer and ep request, clears `cdev->req`,
and returns the device-file error. On success it stores the completion
callback, cdev context, sets `gadget->ep0->driver_data = cdev`, stores the
composite driver at `cdev+0x70`, calls `usb_ep_autoconfig_reset(gadget)`,
and returns zero. This order and error propagation match the candidate
`composite_dev_prepare()` at `composite.c:2231`.

The candidate's conditional `usb_gadget_set_selfpowered()` is compiled out
under captured stock `CONFIG_USB_GADGET_VBUS_DRAW=500` (threshold 100 mA);
the Image likewise proceeds directly to endpoint-autoconfiguration reset at
the success tail.

## `composite_os_desc_req_prepare`

Image entry `0xffffff8008cd3ab4` takes `x0=cdev`, `x1=ep0` and ends at
`composite_dev_cleanup` (`0xffffff8008cd3b5c`). It allocates the request using
`usb_ep_alloc_request(ep0, GFP_KERNEL)` and stores it at `cdev+0x10`; a NULL
request returns `-ENOMEM`. After success it emits the INFO printk
`"%s %p\n"` with `__func__` and the request pointer. This vendor diagnostic
was absent from the candidate and has now been restored as
`pr_info("%s %p\n", __func__, cdev->os_desc_req)` immediately after the
successful allocation.

The Image allocates a `0x1000`-byte request buffer with `GFP_KERNEL` and stores
it at `req+0`. If NULL, it frees the request and returns `-ENOMEM`. On success
it stores `cdev` in `req->context` (`+0x38`), stores
`composite_setup_complete` in `req->complete` (`+0x30`), and returns zero.
The active `composite_os_desc_req_prepare()` at `composite.c:2278` already
matches these flags, size, error path and fields; the INFO diagnostic is now
the only source correction found in this bounded function.

### Image-observed stale-request cleanup on buffer-allocation failure

The same listing exposes a failure-path defect that must remain in a
source-faithful reconstruction. If the `0x1000`-byte buffer allocation at
`0xffffff8008cd3b1c` returns NULL, the helper stores NULL into
`os_desc_req->buf`, calls `usb_ep_free_request(ep0, cdev->os_desc_req)` at
`0xffffff8008cd3b50`, and returns `-ENOMEM`. It does not clear
`cdev->os_desc_req` at `cdev+0x10`.

The exact caller `configfs_composite_bind` at `0xffffff8008cd75a0` branches on
the nonzero result to `purge_configs_funcs` at `0xffffff8008cd79dc`, then
calls `composite_dev_cleanup(cdev)` at `0xffffff8008cd75fc`. Cleanup sees the
still-non-NULL `cdev->os_desc_req`, reads its buffer field, and calls
`usb_ep_free_request` again. Thus this Image failure path carries a stale
request pointer into common cleanup, which performs a second request free
(and accesses the freed request object). The active source has the same
ordering and pointer state; do not add a NULL assignment unless the target
Image changes. This establishes the static defect path, not that it occurred
at runtime or that the second free necessarily caused a particular failure.

## `composite_dev_cleanup`

Image entry `0xffffff8008cd3b5c`, ABI `void composite_dev_cleanup(cdev=x0)`,
ends at `composite_suspend` at `0xffffff8008cd3d14`. It first deletes and
frees every string container on `cdev->gstrings`. It then emits an
unconditional INFO-level printk with format
`"%s os_desc_req[%d]=%p cdev->req[%d]=%p\n"` and arguments
`__func__`, `os_desc_pending`, `os_desc_req`, `setup_pending`, and `req`.
The pending flags are the low two bits of the byte at `cdev+0x94`; request
pointers are at `cdev+0x10` (OS descriptor request) and `cdev+8` (ordinary
ep0 request). This diagnostic was missing from the candidate and has now
been restored with `pr_info()` at the same point, after gstring cleanup and
before request teardown.

For the OS descriptor request, the Image conditionally dequeues it when
`os_desc_pending` is set, frees and NULLs its buffer, frees the request, and
NULLs `cdev->os_desc_req`. It repeats the corresponding path for `cdev->req`
under `setup_pending`. It resets `next_string_id`, unconditionally removes
the `suspended` device file, then safely walks `gadget->ep_list` and calls an
endpoint's `dispose` callback only when present. Candidate source at
`composite.c:2302` follows these operations and ordering; the newly added
INFO diagnostic closes the identified source delta.

## Raw evidence

- `composite-dev-prepare-stock-disassembly-20261204.s`, SHA-256
  `8db6262009e4fcb033aacb1e33a8bb09a4dbc3f534233306cee01ccae8f85e90`.
- `composite-dev-cleanup-stock-disassembly-20261204.s`, SHA-256
  `0a11d9110bc5907b3612f59ada464ffcd3508f71f0645c7dae39569b0885083b`.
- `composite-os-desc-prepare-stock-disassembly-20261204.s`, SHA-256
  `a6668e5c08751720f3c4491d52920a6f5ab539d6e1eacac0a723e34bd2d0d159`.
- Exact KALLSYMS decode reports `composite_dev_prepare` at `0x00c539b4`,
  `composite_os_desc_req_prepare` at `0x00c53ab4`,
  `composite_dev_cleanup` at `0x00c53b5c`, and `composite_suspend` at
  `0x00c53d14`.
- Direct call targets in these spans resolve to `usb_ep_alloc_request`,
  `usb_ep_free_request`, `device_create_file`, `device_remove_file`,
  `usb_ep_autoconfig_reset`, and `printk` in the same Image's KALLSYMS.

The listing was produced by disassembling the exact Image through an
AArch64 ELF wrapper with Image offset as address. A Ghidra dossier request for
the helper exceeded the REA MCP client's 450-second deadline; no Ghidra result
is claimed or used here. This static helper comparison does not establish
gadget bind or ACM runtime on the factory boot, nor complete USB/compiler
parity. No build, test, boot, flash, or device operation was performed.
