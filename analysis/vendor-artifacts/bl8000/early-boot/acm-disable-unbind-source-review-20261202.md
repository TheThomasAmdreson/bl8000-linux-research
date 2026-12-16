# ConfigFS ACM disable and teardown comparison

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Raw listing: `acm-disable-unbind-stock-disassembly-20261202.s`

## `acm_disable()`

Function VA `0xffffff8008122294`, Image offset `0x00a2294`; next symbol
`acm_unbind` is at `0xffffff8008122310`. The ABI is
`void acm_disable(struct usb_function *f)` with `f` in `x0`. The Image reads
`port_num` at `f_acm+0x122`, follows `f->config->cdev` to the gadget device,
and emits the stock deactivation notice. The dynamic-debug branch is guarded
by its descriptor flag and rejoins the same teardown path. It then calls
`gserial_disconnect(f_acm port)` and `usb_ep_disable(f_acm->notify)` in that
order. The active `f_acm.c` body has the same logging, arguments, call order,
and return type. Exact helper KALLSYMS: `_dev_info` at
`0xffffff800887e1d8`, `gserial_disconnect` at `0xffffff8008cdf03c`, and
`usb_ep_disable` at `0xffffff8008cda318`.

## `acm_unbind()`

Function VA `0xffffff8008122310`, Image offset `0x00a2310`; next symbol
`acm_free_func` is at `0xffffff800812234c`. The Image clears the first ACM
string ID byte at `0xffffff8009da2350`, calls
`usb_free_all_descriptors(f)` (`0xffffff8008ccfef0`), then checks the
notification request at `f_acm+0x130`. If non-NULL, it frees it with
`gs_free_req(notify, req)` (`0xffffff8008cde694`). This matches the source's
`acm_string_defs[0].id = 0`, descriptor release, and conditional request
release sequence. The callback does not clear `notify_req` after freeing;
the Image matches that source behavior.

## `acm_free_func()`

Function VA `0xffffff800812234c`, Image offset `0x00a234c`, body ends at
`0xffffff800812235f`. It receives `f` in `x0`, calls the allocator free
routine with the same object address (the containing `struct f_acm` begins at
the function address), and returns. This is consistent with
`kfree(func_to_acm(f))` in the active source. The call target is preserved in
the raw listing; this note does not add a symbolic name without an exact
KALLSYMS lookup.

No field, cleanup-order, callback-argument, or branch mismatch was found in
these bounded bodies. Together with the bind, set-alt, and setup reviews,
this closes the six principal ConfigFS ACM lifecycle/control callbacks at
the source-flow level. It does not establish whole-object instruction
parity, configfs route selection in a factory boot, or completion of the
global boot audit.

No build, test, boot, flash, or device operation was performed.
