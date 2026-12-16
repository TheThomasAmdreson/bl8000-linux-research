# Type-C mux get/put core — stock Image review

Date: 2026-12-03  
Stock Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Bounded listing: `typec-mux-core-get-put-stock-disassembly-20261203.s`, SHA-256 `98868474daf5ea4e5ec6fe9e43480dfc79ac41a2950da072bc4efaf5bda1e819`  
KALLSYMS lookup: `analysis/scripts/extract_bl8000_kallsyms.py` against that exact Image (168,096 names; marker offsets recomputed and matched).

## Function map

| Image address | Function | ABI / result |
|---|---|---|
| `0xffffff8008cfdedc` | `typec_switch_get` | `x0=device`; returns switch child handle, NULL, or error pointer |
| `0xffffff8008cfdf48` | `typec_switch_match` | `x0=connection`, `w1=endpoint index`; returns matching switch device, NULL, or defer error |
| `0xffffff8008cfdfc8` | `typec_switch_put` | `x0=switch handle`; releases module and device references |
| `0xffffff8008cfe124` | `typec_mux_get` | `x0=device`, `x1=altmode descriptor`; returns mux child handle, NULL, or error pointer |
| `0xffffff8008cfe190` | `typec_mux_match` | `x0=connection`, `w1=endpoint index`, `x2=altmode descriptor`; applies accessory/SVID match |
| `0xffffff8008cfe2e4` | `typec_mux_put` | `x0=mux handle`; releases module and device references |
| `0xffffff8008cfe114/11c` | switch drvdata set/get | Direct qword store/load at child device `+0xb8` |
| `0xffffff8008cfe430/438` | mux drvdata set/get | Same child-device `+0xb8` store/load |
| `0xffffff8008cfe0f4`, `0xffffff8008cfe410` | switch/mux unregister | NULL/error-pointer guard then `device_unregister(handle)` |

## Observed behavior

`typec_switch_get` calls `device_connection_find_match(dev, "orientation-switch", NULL, typec_switch_match)`. A found non-error handle is a child device whose parent driver owner is passed to `try_module_get`; the Image warns and reaches `brk #0x800` if that acquisition fails. `typec_switch_put` performs the matching `module_put` and `put_device` operations. The mux getter uses connection name `"mode-switch"`, passes the caller's alternate-mode descriptor to `typec_mux_match`, and applies the analogous parent-driver/module and device reference accounting.

The switch matcher branches on connection `fwnode`. With an fwnode and a non-NULL connection ID, it first requires `fwnode_property_present(fwnode, id)`; a false result means no match. Otherwise it searches `typec_mux_class` by fwnode. Without an fwnode it searches by the indexed endpoint name. Failure to find the child after a connection was found returns `-EPROBE_DEFER`; a connection that does not satisfy its property filter returns NULL.

The mux matcher also supports endpoint-name lookup when the connection has no fwnode. For fwnode connections, a NULL alternate-mode descriptor selects accessory mode and requires the `accessory` property. A non-NULL descriptor requires a readable `svid` u16 array on the connection fwnode and a match against the descriptor's first u16 SVID field. It allocates `count * sizeof(u16)`, reads the property array, frees it on every exit, propagates allocation/read errors, and returns NULL when no SVID matches. After a successful accessory/SVID filter it searches the mux class by fwnode; a missing child returns `-EPROBE_DEFER`.

The embedded string pointers resolve to stock Image strings `orientation-switch`
(file offset `0x1798104`), `mode-switch` (`0x18a4b67`), `accessory`
(`0x17be9d6`), and the SVID property literal `svid` (`0x192a326`). Other
unrelated `svid` strings also exist in the Image.

The stock getters return device-backed handles, not the original list nodes. Registration listings independently show parent, fwnode, child class/type, callback and drvdata being installed into the child `struct device`; `set_drvdata`/`get_drvdata` access the `+0xb8` field. The active tree has since migrated to that descriptor/device-backed design; this paragraph describes the pre-migration state.

## Limits and next reconstruction boundary

This review follows bounded getter/matcher bodies and reference operations. The exact Image-derived API migration is documented in `fusb304-typec-bridge-source-review-20261203.md`; it includes the mux header/core, class initialization, consumers, provider callsites, and child-device release callbacks. A follow-up read of the current active files found two remaining matcher errors and missing conversion helpers: the switch fwnode miss incorrectly returned `-EPROBE_DEFER` instead of NULL, and both mux-match success paths incorrectly converted the child with `to_typec_switch`. Added `to_typec_switch()`/`to_typec_mux()` container helpers, made switch fwnode misses return NULL while preserving endpoint deferral, and changed mux matches to return `to_typec_mux`. These branches follow the Image observations above. Active files at correction: `drivers/usb/typec/mux.c` SHA-256 `5eb6174fde74efcf6ccd6b1676bca87a1f9682b38ef62f272e627e4c83d035b2`; `include/linux/usb/typec_mux.h` SHA-256 `edcdea916aefa1d8107e8d83fc40852a64e128726f4fa96e19a376f12338c571`. No build, test, device operation or flash was performed.
