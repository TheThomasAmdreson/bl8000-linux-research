# BL8000 MTU3 `mtu3_regs_init()` — full saved-Ghidra/Image source review

Date: 2026-12-15  
Factory `vendor-4.19.Image` SHA-256:
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`  
Function entry VA: `0xffffff8008ca5b68`; Image offset `0x00c25b68`; extent
`0xffffff8008ca5b68..0xffffff8008ca5f3f`.  
Active source: `drivers/usb/mtu3/mtu3_core.c:595–647`, SHA-256
`6cab94282cf13456593e9997fb8e3f80a41000deac8294a4f073a0adfc0d337d`.

## Evidence and missing-facet closure

The saved corrected Ghidra project `bl8000-vendor-4.19-corrected`, program
`vendor-4.19.Image`, was opened with `analyzeHeadless -readOnly -noanalysis`.
No Image import, auto-analysis, or saved-project mutation was performed. One
pass exported the missing pseudocode together with the complete function
Listing and recorded incoming/outgoing references:

- `mtu3-regs-init-ghidra-export-20261215.txt`, SHA-256
  `73c1de13619ba5fe2197567eb45d2bbfe3f7874f23d16f9695686551c0a93114`.
- `mtu3-regs-init-ghidra-readonly-20261215.log`, SHA-256
  `259567cc5705abafa4bec1df666170f6ded7da4e61061867719c22d2bda10fb6`.
- Searchable reference projection:
  `mtu3-regs-init-ghidra-xrefs-20261215.tsv` (49 recorded incoming/outgoing
  edges; the Ghidra session log remains the original export record).

This fills the prior pseudocode gap in the address index. Ghidra records two
direct incoming calls: `mtu3_start()` at `0xffffff8008ca5a60` and
`ssusb_gadget_init()` at `0xffffff8008ca6c60`. It also records one incoming
DATA reference at `0xffffff80092cded8`; its table owner/use is not identified
here. No runtime invocation is inferred from these references.

A read-only address inspection of that DATA source is retained in
`mtu3-regs-init-data-ref-inspection-ghidra-readonly-20261215.log` (SHA-256
`68958b680197fb23ae729e7f1ee06282791b71a05b2f42c670e128a1da36bded`). At
`0xffffff80092cded8`, Ghidra labels the data object as a pointer to
`0xffffff8008ca5b68`; the next pointer-sized words begin with
`0xffffff8008ca5f40` and `0xffffff8008ca6030`, which existing exact KALLSYMS
evidence names `mtu3_stop` and `mtu3_config_ep`. This supports a contiguous
MTU3 code-pointer sequence at that location. No reference to the sequence's
base, consumer, or table declaration was recovered, so its owner and purpose
remain unresolved; it is not assigned a callback role.

A follow-up queried all 12 pointer-sized slots from
`0xffffff80092cded8` through `0xffffff80092cdf30` in one additional
read-only/no-analysis pass. The inspection confirms each slot is a pointer
datum into MTU3 code, but the saved ReferenceManager has no `xref-from`
consumer for any of those 12 slot addresses. This bounds the result to the
queried contiguous window and recorded static references; indexed/table-base
access or a consumer outside the saved analysis remains possible. The raw
inspection is `mtu3-regs-init-pointer-sequence-xrefs-ghidra-readonly-20261215.log`,
SHA-256 `a44b0d2d36899b11272abb01a601c2e1f54322bbb093ef4aa93c354529dad82f`.

## Compared factory branches

The saved pseudocode and raw instructions confirm these branches and effects:

1. Clear the six interrupt/status registers at MAC-relative offsets
   `0x0c`, `0x8c`, `0x80`, `0x241c`, `0x1540`, and `0x854`.
2. Only when `is_u3_ip` is true, clear the two software link-power request
   bits; search compatible nodes `mediatek,MT6893`, then
   `mediatek,MT6853`; when neither exists, enable accept-LGO and set bit
   `0x100000` at offsets `0x30` and `0x34`; when either exists, emit the
   disable message. Both branches join before clearing bit 2 at `0x1410`,
   setting bit 10 at `0x2414`, and setting bit 0 at `0x1570`.
3. If this is not U3 IP and `max_speed > USB_SPEED_HIGH`, clamp the stored
   speed to high speed. FULL clears USB3 and HS enable; HIGH clears USB3 and
   sets HS enable; SUPER_PLUS clears bit 9 at MAC `+0x30`; the other speeds
   take no speed-specific register branch. Then log the selected speed.
4. Clear the link-reset watchdog mask, zero device configuration, clear
   `MISC_CTRL[1:0]`, set `POWER_MANAGEMENT[10]`, write `1` to offset `0x828`
   and `0` to `0x860`, request forced-VBUS state, and clear QFCR only when
   QFCR is cleared only if the existing `stock_flag_9` flag is set.

These are Image-derived offsets and masks. The three BL8000-specific offsets
`0x1570`, `0x0828`, and `0x0860` remain named by offset in active headers;
this review does not assign undocumented hardware meanings to them. Active
`mtu3_regs_init()` and its `mtu3_set_speed()` helper implement the compared
branches and ordering. The earlier confirmed correction that moved the shared
three-write tail outside the compatible `else` remains necessary and is
present. No new Image/source discrepancy was found; no kernel source patch.

## Limits

This closes the complete saved-function pseudocode/branch comparison at
bounded source-semantic scope. The DATA reference owner, final LK-mutated FDT
selection, runtime register values/writes, whether either direct caller ran,
and all outcomes of register accesses remain unknown. The factory package
FDT's absence of the two queried compatibles supports its no-match input
branch only for that captured tree, not an arbitrary later handoff. No build,
test, config generation, device access, boot, flash, or pstore attribution was
performed.
