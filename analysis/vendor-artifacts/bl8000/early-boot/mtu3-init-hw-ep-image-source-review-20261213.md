# MTU3 `init_hw_ep()` factory Image/source comparison (2026-12-13)

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Ghidra's unnamed function `FUN_ffffff8008caa254`, VA `0xffffff8008caa254`, one body range `0xffffff8008caa254..0xffffff8008caa3d3`, 96 instructions, three recorded incoming refs. No `init_hw_ep` KALLSYMS symbol is present; identification is from the two caller sites and the function body.
- Callers: `mtu3_gadget_setup()` at `0xffffff8008ca9994` and `0xffffff8008ca99ac`, corresponding to active `mtu3_gadget_init_eps()` calls for `in_eps[epnum]` and `out_eps[epnum]`.
- Read-only evidence export: `mtu3-init-hw-ep-image-evidence-20261213.json`, SHA-256 `629b610be59caff348f0f8d80bcc4c1511f74c812448bf9043e4d53e6e5fb7b0`. Existing Ghidra project opened with `-readOnly -noanalysis`; no re-import/reanalysis. Export script SHA-256 `8977d498d0ba50b536f2bf005e408c1e574481d81af245253992946f2a3fd84a`.
- Existing caller listing `mtu3-gadget-setup-stock-disassembly-20261202.s`, SHA-256 `0833e2869cbb63f6b760dac55e7ba1ddba8377767d679c320b7c0a511b7f951c`.
- Active source `drivers/usb/mtu3/mtu3_gadget.c` SHA-256 `a91283d82512c400e0d506bc9e92ec76cae9fb2ee5abd3c3936aba92f57d4431`; `include/linux/usb/gadget.h` SHA-256 `726ddb38929be83298ba8f320cc687d8c5d88ba4e978c591c5a82b0bd49d3805`.
- Embedded factory IKCONFIG SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d` includes `CONFIG_DEBUG_LIST=y` and `CONFIG_USB_GADGET=y`. Exact-Image extraction and byte match are established in `mtu3-endpoint-field-layout-image-source-review-20261213.md`; the earlier non-binding caveat is superseded. Current active `mtu3_gadget.c` SHA-256 is `75c5b0229e438d30ecd45a336954fe7a3d778a85728bd7b45087596b46dfd087`; this config-provenance update does not alter the compared helper body.

## Compared behavior

The helper's four arguments map to `mtu`, `mep`, endpoint number and `is_in`. The Image stores the endpoint number at `mep+0x68`, MTU pointer at `+0x60`, and direction byte at `+0x6a`, then self-links `req_list` at `+0x88/+0x90`; these match the active source assignments and `INIT_LIST_HEAD()`.

It formats the endpoint name at `mep+0x50` as `ep%d%s` with empty suffix for EP0, otherwise `in` or `out`; stores `ep.name` at `mep+0x08` to point at that buffer; initializes the embedded `ep_list` at `mep+0x18/+0x20`; and sets the endpoint operations pointer at `mep+0x10`. These match active `sprintf`, `ep.name`, list initialization and EP0/non-EP0 ops assignments in `drivers/usb/mtu3/mtu3_gadget.c:682–722` and the field layout established in `mtu3-endpoint-field-layout-image-source-review-20261213.md`.

For endpoint zero, Image calls `usb_ep_set_maxpacket_limit(mep, 0x200)`, selects EP0 ops, sets `g.ep0 = mep` (`mtu+0xe0`) and the control capability bit. For nonzero endpoints it calls the same helper with `0x400`, selects regular endpoint ops, ORs `0x0e` into the type-capability bits, and inserts `ep_list` at gadget-list head `mtu+0xe8`. The insertion is conditional on `__list_add_valid()`; with `CONFIG_DEBUG_LIST=y`, this is the expected `list_add_tail()` validation path. Finally, EP0 gets both direction capability bits (`0x30`), while IN and OUT endpoints get their respective direction bit (`0x10`/`0x20`). This matches the active helper's EP0 and direction branches.

The caller loop at `0xffffff8008ca9970..0xffffff8008ca99c0` initializes EP0 first, then invokes this helper with `(in_eps+epnum, epnum, 1)` and `(out_eps+epnum, epnum, 0)` for each remaining endpoint. The active `mtu3_gadget_init_eps()` loop at `mtu3_gadget.c:725–739` has the same order and arguments.

## Finding and limits

No confirmed discrepancy was found in the selected endpoint initialization body; no source patch is indicated. This closes only the Image body and caller-loop mapping. The Ghidra name remains `FUN_...` because no KALLSYMS name exists. It does not prove a runtime endpoint count, `list_add_tail()` validation result, successful UDC registration, gadget binding, or USB enumeration. Static only; no build, test, config generation, device action, boot or flash.
