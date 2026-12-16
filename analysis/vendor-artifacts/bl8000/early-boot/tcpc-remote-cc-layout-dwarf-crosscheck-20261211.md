# TCPC remote-CC field offset: DWARF cross-check — 2026-12-11

## Factory Image observation

Factory `vendor-4.19.Image` SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved `tcpc_typec_handle_cc_change()` disassembly
(`tcpc-typec-handle-cc-change-u3-calls-factory-disassembly-20261210.s`,
SHA-256 `1ba7f1529b11d03858799ee261cd04f92dd0bb959f382cdd65d80cd1b541d656`)
loads bytes at `tcpc + 0x2047` and `tcpc + 0x2048` before its CC-state
decisions and the three direct `mt_u3_pinctrl_set()` calls. The active source
uses `typec_get_cc1/2()` to read `tcpc_device.typec_remote_cc[0/1]` after
`tcpci_get_cc()`.

## Compile-derived candidate layout

Ran the read-only DWARF query:

```text
pahole -C tcpc_device build/vendor-4.19-dev-out/vmlinux
```

The retained ELF is AArch64, not stripped, and has `debug_info`. `pahole`
reports `typec_remote_cc[2]` at byte offset 8263 (`0x2047`), size 2; the
adjacent byte fields place `typec_remote_rp_level` at 8265 (`0x2049`). It also
reports the preceding `tcpc_timer[56]` and `last_expire[56]` arrays, which are
the major config-sensitive contributors to this late structure offset.

The candidate vmlinux is historical output from the Xiaomi comparison
worktree, not the factory Image and not a build of the latest active
reconstruction. For a bounded ABI cross-check, the relevant current and
comparison headers are byte-identical:

| Header | SHA-256 in both trees |
|---|---|
| `inc/tcpci_core.h` | `541ba36e469b6548144d2e25654833f8ce5b1e34452d186b09b9a86def7d9db0` |
| `inc/tcpci_config.h` | `3f5ee86b148469bf77f09becf4aec3c0aa4f1aa5c04a22b720a31d30306f31db` |
| `inc/tcpci_timer.h` | `609d7e3a958c1c1b20ee58fe84b6602619cdea89b80060cdeecdae1737a3df14` |
| `inc/tcpm.h` | `d2bf1d641218d78da716551de739f5f945416907654ce287c0e78bbdeacd8109` |

The compared `.config` and captured factory config both set `TCPC_CLASS`,
`TCPC_MT6360`, `USB_POWER_DELIVERY`, `TYPEC`, `MTK_USB_TYPEC`, and both MTK
U3-mux selectors. The timer enum is visible in the identical `tcpci_timer.h`;
its conditional PD timer entries are therefore compiled with the checked
configuration inputs. The candidate `.config` SHA-256 is
`269bdf4fefc086422161c781ff0305338c60e8c25f991089cbb142b798ddba09`, and its
vmlinux SHA-256 is
`813f7c76524f3f70184ee342fd920fd0a4373c3f3c0c4be22484ceae0419e121`.

## Result and limit

This independently confirms that the byte offsets observed in the factory
CC-change handler agree with the compile-derived layout of the reconstructed
`tcpc_device` declaration under the checked configuration. It closes the
candidate field-offset/layout uncertainty for `typec_remote_cc[0/1]` at this
bounded scope. It does not establish that the comparison-tree vmlinux is the
factory compiler output, recover original BL8000 source provenance, prove
compiler-byte parity, or show that a CC event occurred during #103. The
factory Image remains the authority for the read offsets; the DWARF artifact
is corroboration only. No kernel build, test, boot, flash, or device operation
was performed in this review.
