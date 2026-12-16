# Factory MTU3 role-switch getter — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
KALLSYMS: `ssusb_role_sw_get`, Image offset `0x00c2de04`, VA
`0xffffff8008cade04`.  
Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_dr.c`.

## Evidence and address mapping

Reused the retained factory KALLSYMS entry and the saved read-only Ghidra
project `bl8000-vendor-4.19-corrected`. Its RAM block begins at
`0xffffff8008080000`; adding Image offset `0x00c2de04` gives the KALLSYMS VA
`0xffffff8008cade04`. The block base matters here: using `0xffffff8008000000`
as the Image base misses this function by `0x80000`.

A focused Ghidra 12.2 headless pass opened the existing project with
`-readOnly -noanalysis` and exported only the six instructions and recorded
entry references for this address:

- Raw: `ssusb-role-switch-get-image-instructions-20261214.s`, SHA-256
  `f8d075c20b65cce8239fffc5d29f4f20b4470097bd27a98bb1af11acf5408125`.
- Xrefs: `ssusb-role-switch-get-image-xrefs-20261214.tsv`, SHA-256
  `feac04665e84c25be2f8ec986ff15a1bcff6424acf2264292ace01e6f8bfe0e8`.
- The saved Ghidra database has instructions at the KALLSYMS address but no
  Function object there, so it cannot supply a pseudocode facet without
  changing the analysis database. The body is six instructions; the raw
  listing is sufficient for this branch. No table is needed to interpret the
  getter itself. Incoming references recorded at its entry are the CFI thunk
  `0xffffff800925734c` (unconditional jump) and data at
  `0xffffff80092ce100`. The descriptor's get-thunk assignment is separately
  visible in `ssusb-otg-switch-init-analysis-20261201.md`.

## Checked branch and source comparison

The Image loads `dev->driver_data` from `dev+0xb8`, reads the byte at
`ssusb+0x12c`, compares it with zero, and returns `1` when nonzero or `2` when
zero. The active `ssusb_role_switch_get()` at `mtu3_dr.c:547–552` obtains the
same `ssusb_mtk` through `dev_get_drvdata()` and returns
`USB_ROLE_HOST` when `ssusb->is_host` is true, otherwise `USB_ROLE_DEVICE`.
This matches the Image branch and the established field mapping; no source
patch is indicated.

Composed with the already reviewed factory OTG startup path, the probe seeds
`is_host=true`; successful role-switch registration invokes the setter with
`USB_ROLE_NONE`; the HOST-exit branch sends `MTU3_ID_FLOAT`; that mailbox case
sets `is_host=false`. Therefore, if the getter is subsequently called after
that successful initial callback, its static return is `USB_ROLE_DEVICE`
(`2`) even though the last requested role is NONE. This describes the getter's
implementation and the composed state transition, not proof that the getter
was called during any particular boot.

## Limits

This is bounded static Image/source parity for one getter and a composition
with the separately reviewed startup/setter/mailbox path. It does not show a
runtime getter call, runtime callback execution, compiled-object parity, #103
handoff state, USB enumeration, or watchdog behavior. No function definition
was added to the Ghidra project, no source code was changed, and no build,
test, config generation, device action, boot, or flash was performed.
