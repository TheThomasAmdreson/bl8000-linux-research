# `usb_gadget_giveback_request()` factory Image/source review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory function: `usb_gadget_giveback_request`, VA
  `0xffffff8008cdc764`, Image offset `0x00c5c764` using the corrected Ghidra
  RAM mapping. The saved raw function spans through `0xffffff8008cdc8cc`;
  the next entry begins at `0xffffff8008cdc8d0`.
- Existing raw listing SHA-256:
  `892b48f479b3fc197aa90fb0ee1c849cc8237275e064e7c439cca6c5e172144d`.
- Read-only/no-analysis Ghidra pseudocode SHA-256:
  `8000194f171ea128379ea8b04154ac685ddf37395cce4d84b7074267eb31f542`.
- Recorded incoming-xref TSV SHA-256:
  `8764dfc4982138734f524f75d06674b6b083a205d896d28ba71b5324fa6117e6`.
- Active `drivers/usb/gadget/udc/core.c` SHA-256:
  `b2c6ef16937b949be3d359f4bb113000a93be5938cd56e40c6da9668dc4386e6`.
- Active `drivers/usb/gadget/udc/trace.h` SHA-256:
  `7f35cd82383b2ff2400ec39a2ed5420726fe42afbfe2caf51e732ae4d9b8c627`.

## Compared behavior

At `0xffffff8008cdc78c–0xffffff8008cdc7c4`, the Image tests the tracepoint
static key and exits the trace path when it is disabled. The enabled path
walks the tracepoint callback list and invokes each callback with the data
pointer, `ep`, `req`, and zero (`ret`). The call has an Image CFI check. After
the callback list is drained, the Image loads the request callback from
`req+0x30`, performs its CFI range check, and invokes it with `(ep, req)` at
`0xffffff8008cdc880`.

The saved factory KALLSYMS data map names
`__tracepoint_usb_gadget_giveback_request` at
`0xffffff8009f63058`; the same name is present in the `__tracepoint_ptr`
symbol sequence. In active `include/linux/tracepoint-defs.h:30–36`, the
static key follows the name pointer and `funcs` follows the registration
callbacks. These fields place the key at descriptor `+0x8` and callback list
at `+0x20`, matching the Image accesses at `0xffffff8009f63060` and
`0xffffff8009f63078`. Active `trace.h:274–277` defines the event arguments as
`(ep, req, ret)`, and `core.c:929` calls
`trace_usb_gadget_giveback_request(ep, req, 0)`. This maps the Image dispatch
to the source trace event at bounded symbol/layout/call-argument scope.

The active implementation at `core.c:923–932` places the optional success
LED call before the trace event and then calls `req->complete(ep, req)`,
matching the Image's observable trace/callback order. The Image body contains
no load of the request status field and no status-dependent branch. The
archived config snapshots report `CONFIG_USB_LED_TRIG=n`, which is consistent
with the compiled Image omitting the conditional `usb_led_activity()` call,
but those config snapshots do not establish this Image's build config. No
config-provenance claim is made from them.

## Cross-layer caller

The recorded incoming refs include the direct call from
`mtu3_req_complete()` at `0xffffff8008ca9330`. The existing chain report
places that call after QMU TX completion and before the gserial
`gs_write_complete` callback/refill path. Other recorded refs are a data
reference at `0xffffff80092cf060` and a call at `0xffffff8009261f70`; those
two are not attributed here. The `req+0x30` source-field interpretation is
based on active source and is not a full compiled-structure ABI proof.

## Disposition and limits

The reviewed generic giveback tracepoint and callback sequence matches the
active source at this function's bounded scope. No source correction is
indicated. This closes only the generic giveback function comparison; it does
not establish that an ACM request completed at runtime, identify the
callback selected in a particular run, prove all CFI configuration details,
or explain #103. The tracepoint-enabled runtime branch is not inferred from
the static key's value. No build, test, config generation, device access,
boot, or flash was performed.

## Exact factory config provenance addendum — 2026-12-15

The gzip IKCONFIG embedded in the exact factory Image is retained as `factory-image-ikconfig-embedded-20261215.config` (Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; config SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`). It explicitly says `# CONFIG_USB_LED_TRIG is not set`. Active `include/linux/usb.h` then provides the empty inline `usb_led_activity()` stub, which explains the factory giveback body omitting the conditional LED call. This replaces the earlier supporting-only archived-config note for that specific branch. It does not determine the runtime tracepoint key/listeners or request callback.
