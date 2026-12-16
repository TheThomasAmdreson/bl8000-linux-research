# Factory FUSB304 and MTK Type-C bridge — source reconstruction

Date: 2026-12-03  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Evidence

- `fusb304-stock-disassembly-20261203.s`, SHA-256 `c29b68d8e4ef35e7f35c2a14923a3c22c54386f3d9426fb7528a65acb200d008`: `fusb304_probe` `0xffffff80080fcd38..0x80fcfa8`, `fusb304_remove` `0xffffff80080fcfa8..0x80fcfc8`, and `fusb304_switch_set` `0xffffff80080fcfc8..0x80fd068`.
- `mtk-typec-switch-bridge-stock-disassembly-20261203.s`, SHA-256 `8221ade7657f12f41dea98bfb99abff2a4f4535ec753f78274de938ca3e1a7fe`: four MTK register/unregister wrappers `0xffffff8008bd13f0..0x8bd1798`.
- `mtk-typec-switch-set-wrapper-stock-disassembly-20261203.s`, SHA-256 `9550e4a6bd70901898aa0030b524a4af551eef112c8546be4d7911144ff39501`: `usb3_switch_set` and the complete `mtk_typec_switch_set` (`0xffffff8008bd1798..0x8bd18bc`). The adjacent `mtk_typec_mux_set` body is in `typec-mux-set-stock-disassembly-20261203.s`.
- Exact function addresses and neighboring symbols were independently decoded from the Image's 168,096-entry KALLSYMS table with `analysis/scripts/extract_bl8000_kallsyms.py`; recomputed name markers matched.

## Recovered behavior

`fusb304_probe` allocates a 0x58-byte state object, constructs a three-qword switch descriptor `{parent fwnode, fusb304_switch_set, state pointer}`, and calls `mtk_typec_switch_register(parent, desc)`. The returned child-device-backed handle is stored at state `+8`; pinctrl handle/states occupy subsequent pointer slots. The callback obtains its state with `typec_switch_get_drvdata(sw)`, then applies the pinctrl mode. Probe failures after registration and remove both pass the child handle to `mtk_typec_switch_unregister`. The mapped pointer fields account for only the first 0x38 bytes; the active candidate now reserves the remaining 0x20 bytes to preserve the observed allocation size, without assigning semantics to that tail.

`mtk_typec_switch_register` allocates a 0x20-byte list record under the switch-list mutex, calls the generic two-argument `typec_switch_register`, stores the returned handle at record `+8`, links the record, and returns the handle. Unregister finds the record by that handle, unlinks/frees it, then calls generic `typec_switch_unregister`. The mux wrappers use the parallel generic mux API and list. The Image's duplicate-parent scan reads record `+0`, but this wrapper body has no store to that field; the reconstruction retains the observed scan and does not invent a write. The focused 2026-12-13 export confirms this oddity: records are zero-allocated, this wrapper never stores the parent in `+0`, and duplicate matching against a non-NULL parent cannot succeed for these records. The same export found and corrected a separate confirmed error-path mismatch: generic switch-registration errors are normalized to `-EINVAL`, not propagated. See `mtk-typec-switch-register-error-normalization-image-source-review-20261213.md`.

`usb3_switch_set` reads the `typec_mux_switch` singleton, returns when absent, otherwise forwards orientation to its registered switch child. `mtk_typec_switch_set` gets the private state through the child's driver-data field (`device+0xb8`), logs old/new orientation, skips unchanged values, walks the MTK switch list under its mutex and CFI-dispatches each child's callback, stores the new orientation, then unlocks. The mux callback follows the corresponding mux list/state path.

The `typec_mux_switch` provider creates `{dev, switch_handle, mux_handle, orientation, mux_state}` in a zeroed 0x20-byte allocation. It registers switch and mux child devices with `{fwnode, callback, context}` descriptors, rolls back the switch if mux registration fails, stores context as platform drvdata and in the singleton. Its factory remove callback is a two-instruction `return 0` stub; the reconstruction preserves that behavior and does not infer cleanup.

## Source changes

The active `stock-reconstruction` tree now has the descriptor/device-backed Type-C API in `include/linux/usb/typec_mux.h`, its core in `drivers/usb/typec/mux.c`, and child containers/class initialization and descriptor-based lookup in the Type-C core. PI3USB30532 was migrated to descriptors. The MTK bridge now wraps generic switch/mux registration and returns handles; FUSB304 stores a handle and resolves callback state through drvdata. The MTK mux-switch provider now creates the two factory child registrations and fans out callbacks over the wrapper lists.

The source was seeded from the separate donor where useful and bounded by the stock call ABI, fields, returns, and control flow above. The Type-C port-class matcher and class initialization have now been independently disassembled and compared with the active source. At `typec_port_match` (`0xffffff8008cfbf5c`), the Image checks `con->fwnode` first and searches `typec_class` with pointer-equality against each device's fwnode; this fwnode path returns the search result as-is, including NULL. When no connection fwnode exists, it searches by `con->endpoint[ep]` versus `dev_name()` and converts a missing port to `ERR_PTR(-EPROBE_DEFER)`. The active `typec_port_match`, `typec_port_fwnode_match` and `typec_port_name_match` implement those branches. At `typec_init` (`0xffffff8009c7b634`), the Image registers the Type-C bus, registers `typec_mux_class`, creates the `"typec"` class, and unwinds mux class then bus on errors; the active init path has the same ordering. Listings: `typec-port-class-stock-disassembly-20261203.s`, SHA-256 `bb649d61ae983bc02731951595bff90f7a716b0950882fbebbfc462e03aec45d`; `typec-init-stock-disassembly-20261203.s`, SHA-256 `efc63742daae01ef87f8e296e7899da31a653a46650b45611954ff3c045badb0`.

The FUSB304 state tail and indirect CFI callback target have since been resolved at bounded static scope in the 2026-12-14 addenda below; its orientation-value branches are also compared separately. Boot-specific probe reachability remains outside these static branch checks. PI3USB30532 parity is out of the factory compiled-driver scope: its option is unset in the captured stock config and the factory Image KALLSYMS/string census has no PI3USB30532 driver symbol or compatible string; see `pi3usb30532-factory-image-applicability-review-20261213.md`. The retained FUSB probe listing's switch-registration error, mandatory pinctrl-get unwind, four optional pinctrl-state lookups, and initial orientation callback now have focused bounded comparisons; see `fusb304-switch-registration-pinctrl-error-unwind-image-source-review-20261213.md` and `fusb304-optional-pinctrl-state-lookups-image-source-review-20261213.md`. The duplicate-parent scan is no longer an unexplained item: the focused 2026-12-13 export confirms the factory switch wrapper compares record `+0` but never stores the parent there after zero-allocation; active source preserves that behavior. The same export found and corrected the separate error-normalization mismatch; see `mtk-typec-switch-register-error-normalization-image-source-review-20261213.md`. This is a bounded static source comparison, not proof of full class/source or compiler parity. No build, test, device operation or flash was performed.

## 2026-12-14 FUSB304 CFI target and state tail addendum

The saved probe listing, exact factory KALLSYMS type-id range, and direct
read-only Image bytes close the callback target and tail-access questions for
the three KALLSYMS-named FUSB functions. `fusb304_probe` forms callback entry
`0xffffff80092542b8`; KALLSYMS identifies that address with the CFI type-id
for `int(typec_switch *, typec_orientation)`. Its first Image word is an
AArch64 unconditional branch to the body at `0xffffff80080fcfc8`
(`fusb304_switch_set`). The MTK dispatch at `0xffffff8008bd17c0` loads the
registered callback, validates it against the same `0xffffff80092542b8` type
range, and reaches `blr x8` only on the accepted branch. Active FUSB descriptor,
Type-C core registration, and MTK callback source agree. Across probe/remove/
callback, the Image uses state offsets only through `+0x30`; no references to
`+0x38..+0x57` were found, so the active 0x20-byte reserve preserves the
observed 0x58-byte allocation without guessed semantics. Full evidence,
hashes, source locations, exact branch decoding and limitations:
`fusb304-cfi-target-image-evidence-20261214.md`. The focused symbol range is
`fusb304-cfi-target-kallsyms-20261214.txt`; the address-keyed index records
which Ghidra facets were not needed for this bounded result. No source change
was warranted. FUSB boot reachability, generated CFI/build parity, whole Type-C
class parity and runtime callback execution remain outside this branch. USB
roles row remains Partial; checklist tally remains 40 / 30 / 8 / 2. Static
only; no build/test/device/boot/flash.

## 2026-12-14 FUSB304 orientation callback branch

Compared the remaining short body `fusb304_switch_set` at
`0xffffff80080fcfc8` from the saved raw listing against active `fusb304.c`.
Factory NONE conditionally selects `disable`; NORMAL conditionally selects
`enable` then `sel_up`; REVERSE conditionally selects `enable` then `sel_down`;
other values select nothing. All pinctrl return values are ignored and the
callback returns zero on every branch. Active source has the same fields,
guards, order and returns. Full listing/source hashes, addresses and limits:
`fusb304-orientation-callback-image-source-review-20261214.md`. No source
patch or Ghidra export was needed because the saved raw body and established
field map completely expose this bounded branch. Provider availability and
selection success remain runtime facts; row 68 remains Partial. Tally stays
40 / 30 / 8 / 2. Static only; no build/test/device/boot/flash.
