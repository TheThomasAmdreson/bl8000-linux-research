# `device_link_add()` argument/flag validation — factory Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Image symbol: `device_link_add`, function entry/Image offset `0x7fdc3c`.  
Saved raw listing: `device-link-add-stock-image-disassembly-20261201.s`, SHA-256 `ff8c86b7900d7f55dfc15c1589a79b1849f7a5f2cd9d30cbd113176ad7d7c771`; selected preamble `0x7fdc58..0x7fde54`.  
Active source: `drivers/base/core.c`, SHA-256 `eb1ee88663ebe01a35ca9b14ba7ce3220a912e948e86aed64c683658eb822f71`, lines 308–327. Flag definitions: `include/linux/device.h:848–855`.

## Checked branch map

| Factory Image | Active source | Result |
|---|---|---|
| `0x7fdc58..0x7fdc64`: initialize return pointer to NULL; null consumer or supplier branches directly to return | `device_link_add()` lines 308–320; initial `link` result is NULL on invalid input | Match |
| `0x7fdc68..0x7fdc78`: reject bits outside mask `0x000000bf` | `DL_ADD_VALID_FLAGS` at `core.c:249–250`; public valid bits are flags 0–5 and 7 (`device.h:848–855`); bit 6 `DL_FLAG_MANAGED` is internal-only | Match |
| `0x7fdc7c..0x7fdc8c`: reject `STATELESS` with any `DL_MANAGED_LINK_FLAGS` (`0xb2`), i.e. bits 1, 4, 5 or 7 | `core.c:244–247`, validation at lines 313–314 | Match |
| `0x7fdc90..0x7fdc9c`: `SYNC_STATE_ONLY` is accepted only when flags equal exactly `0x80` | `core.c:315–316`; `DL_FLAG_SYNC_STATE_ONLY = BIT(7)` | Match |
| `0x7fdc9c..0x7fdcac`: reject `AUTOPROBE_CONSUMER` combined with `AUTOREMOVE_CONSUMER` or `AUTOREMOVE_SUPPLIER` (mask `0x12`) | `core.c:317–319`; source groups those flags in the same combination check | Match |
| `0x7fdcd0..0x7fdce8`: if both `PM_RUNTIME` and `RPM_ACTIVE` are set, call `pm_runtime_get_sync(supplier)`; a negative result takes cleanup | `core.c:322–325` | Match |
| `0x7fde54..0x7fde8c`: on the negative get-sync result, decrement the supplier runtime-PM usage count with an atomic retry loop, then return NULL | `core.c:323–325`, where `pm_runtime_put_noidle(supplier)` balances the attempted get before returning NULL | Match at the call/return-semantic boundary; the inlined atomic helper internals are outside this review |

The saved instruction listing is sufficient for these branches. There is no
data table on the selected path, and no new Ghidra export was needed. No #103
runtime state was used to interpret the code.

## Conclusion and limits

Argument validation, supported flag mask/combinations, and the early
`PM_RUNTIME|RPM_ACTIVE` supplier acquisition/failure handling match the active
source at bounded semantic scope. No source edit is warranted for this slice.

This does not close `device_link_add()`: lock acquisition, supplier-ready and
cycle checks, existing-link upgrades, allocation/initial state, list insertion,
device reordering, final unlock and reference unwind remain to be mapped. No
build, test, config generation, device action, boot or flash was performed.

## Follow-up status (2026-12-12)

The remaining main CFG and immediate cycle helper are reviewed in
`device-link-add-existing-new-links-image-source-review-20261212.md`. The
visible reorder helper body is now separately closed at bounded scope in
`device-reorder-to-tail-image-source-review-20261212.md`; outlined
PM/refcount/list-hardening/klist internals remain outside these reviews.
