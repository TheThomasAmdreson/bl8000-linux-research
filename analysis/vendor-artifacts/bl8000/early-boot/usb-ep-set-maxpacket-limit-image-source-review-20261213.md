# Factory `usb_ep_set_maxpacket_limit()` Image/source comparison (2026-12-13)

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory KALLSYMS exact match: `usb_ep_set_maxpacket_limit` at `0xffffff8008cda068` (Image offset `0xc5a068`), confirmed by `analysis/scripts/extract_bl8000_kallsyms.py`; the parser verified the compressed-name marker table against recomputed offsets. Lookup artifact: `usb-ep-set-maxpacket-limit-kallsyms-lookup-20261213.txt`, SHA-256 `a0fe673fc061b93a0729e8880f7d40e545a591bffbf9aadfb4e565d66852ae28`.
- Saved Ghidra 12.2 read-only/no-analysis export: `usb-ep-set-maxpacket-limit-image-evidence-20261213.json`, SHA-256 `15160eab5aba15ba2380a6d50845624b19cf1302b766664aed43c874cedba700`. Body `0xffffff8008cda068..0xffffff8008cda17b`, 69 instructions, five recorded incoming refs: `mtu3_gadget_setup` call `0xffffff8008ca992c`; `init_hw_ep` calls `0xffffff8008caa2ec` and `0xffffff8008caa33c`; one data ref; and a call at `0xffffff8009255500`. Computed/unrecorded refs may be absent.
- Active source: `drivers/usb/gadget/udc/core.c` SHA-256 `b2c6ef16937b949be3d359f4bb113000a93be5938cd56e40c6da9668dc4386e6`; trace definition `drivers/usb/gadget/udc/trace.h` SHA-256 `7f35cd82383b2ff2400ec39a2ed5420726fe42afbfe2caf51e732ae4d9b8c627`.
- Captured running-kernel config SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d` includes `CONFIG_TRACEPOINTS=y`, `CONFIG_EVENT_TRACING=y`, and `CONFIG_TRACING=y`. As elsewhere, config/Image cryptographic binding is not claimed.

## Compared behavior

At Image `0xffffff8008cda07c..0xffffff8008cda084`, the helper masks the input to 16 bits, duplicates that value into both halves of a 32-bit word, and stores the word at `ep+0x2e`. Active `usb_ep_set_maxpacket_limit()` in `core.c:62–69` sets both `ep->maxpacket_limit` and `ep->maxpacket` from the same argument before calling `trace_usb_ep_set_maxpacket_limit(ep, 0)`. These adjacent 16-bit fields therefore match the Image's paired halfword store. Call arguments from `mtu3_gadget_setup` and `init_hw_ep` are `512` for EP0 and `1024` for nonzero endpoints, as recorded in `mtu3-init-hw-ep-image-source-review-20261213.md`.

The remaining Image body first checks the tracepoint/static-key gate and, when enabled, enters the tracepoint callback iteration; that follows the source's trace macro call. The captured config enables tracepoints/event tracing, consistent with the body retaining this instrumentation. This review does not recursively compare the generic tracepoint core or assert the runtime static-key state/listener set.

## Finding and limits

The field updates, argument values and tracepoint call order match active source at bounded scope. No discrepancy or patch is indicated. The Image gives a direct anchor for the paired field store at `ep+0x2e`; this should be used alongside the endpoint name pointer anchor at `mep+0x50` when reasoning about `struct usb_ep` layout. It does not by itself prove every embedded `usb_ep` field offset or a compiler-emitted full structure layout. Config/Image binding, tracepoint enablement at the relevant boot, listener list and runtime callback outcomes remain unknown. Static only; no build, test, config generation, device action, boot or flash.
