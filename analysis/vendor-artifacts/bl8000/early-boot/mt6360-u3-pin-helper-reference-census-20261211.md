# MT6360 U3 pin helper reference census

Date: 2026-12-11  
Authority: factory Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Purpose: follow up the open question whether the four GPIO-named U3 pin helpers have callers or function-pointer registrations.

## Factory symbol/body addresses

The saved MT6360 probe review identifies these bounded Image bodies:

| Function | Runtime VA | Image offset |
|---|---:|---:|
| `select_pins_u3_pos_gpio` | `0xffffff8008bad888` | `0x00b2d888` |
| `select_pins_u3_neg_gpio` | `0xffffff8008bad914` | `0x00b2d914` |
| `select_pins_u3_en_gpio` | `0xffffff8008bad9a0` | `0x00b2d9a0` |
| `select_pins_u3_dis_gpio` | `0xffffff8008bada2c` | `0x00b2da2c` |
| `mt_u3_pinctrl_set` | `0xffffff8008badab8` | `0x00b2dab8` |

The retained factory listings are `mt-u3-pinctrl-related-factory-disassembly-20261210.s` and `mt-u3-pinctrl-set-factory-disassembly-20261210.s`. The Type-C handler's observed direct callsites to `mt_u3_pinctrl_set` are recorded separately in `tcpc-typec-handle-cc-change-u3-calls-factory-disassembly-20261210.s` and the expanded `mt6360-i2c-probe-source-reconstruction-20261210.md`.

## Rechecked references

1. Re-ran the project KALLSYMS decoder over all 168,096 symbols. It resolves all five function names/addresses above. None of the four wrappers has a `.cfi_jt` entry in the decoded name matches; `mt_u3_pinctrl_set` is separately named as a body.
2. Searched the entire 32,860,160-byte Image for each wrapper's exact 64-bit little-endian runtime address. Every match is inside the KALLSYMS address table at offsets `0x1247068`, `0x1247070`, `0x1247078`, and `0x1247080`; the `mt_u3_pinctrl_set` value occurs at `0x1247088`. The table begins at `0x1202400` and holds 168,096 addresses. These matches are symbol-index entries, not executable/data caller slots.
3. The earlier whole-Image immediate-`BL` scan found no direct callers of the four wrapper bodies. The bounded ADRP+ADD scan found no simple code-address materialization. These scan limits are explicit: arbitrary register arithmetic, an unrecognized relocation scheme, or a reference constructed at runtime is not disproved by these searches.

The exact KALLSYMS extraction and nearest-symbol output are retained in `mt-u3-pinctrl-symbol-lookup-20261210.txt`; function-body disassembly and direct Type-C calls are in the files above.

## Conclusion and source consequence

The only factory Type-C dispatch recovered so far is the four-way `mt_u3_pinctrl_set()` use from `tcpc_typec_handle_cc_change()`. The four named wrappers exist in the Image, but this census found no direct call or ordinary pointer registration for them. Therefore their intended caller/API role remains unresolved; do not wire them into new active call paths based only on their names. Keep their source reconstructions available as Image-present functions until stronger reference evidence explains their use.

This narrows the xref question; it does not prove that the helpers never execute or establish their user-visible runtime effect. The Type-C/MT6360 source and the overall USB/loading audit remain open. No build, test, config generation, phone operation, or flash was performed.

## Candidate structure-layout supplement — 2026-12-11

The subsequent compile-derived DWARF cross-check reports the byte-identical
candidate `tcpc_device.typec_remote_cc[0/1]` field at offsets `0x2047/0x2048`,
matching the factory handler's raw byte loads. See
`tcpc-remote-cc-layout-dwarf-crosscheck-20261211.md`. This resolves the
candidate-layout cross-check; it does not turn the comparison-tree vmlinux
into factory authority or prove a runtime CC event.
