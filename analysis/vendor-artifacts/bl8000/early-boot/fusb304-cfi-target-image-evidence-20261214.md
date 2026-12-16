# FUSB304 CFI callback target and allocation tail — 2026-12-14

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## CFI callback edge

The saved `fusb304-stock-disassembly-20261203.s` (SHA-256
`c29b68d8e4ef35e7f35c2a14923a3c22c54386f3d9426fb7528a65acb200d008`)
shows `fusb304_probe` building a three-qword descriptor. At `0xffffff80080fcd80..0xffffff80080fcd8c`, it forms callback pointer
`0xffffff80092542b8` and stores it in descriptor word 1; descriptor word 2
is the allocated `fusb304` state pointer. The direct call at
`0xffffff80080fcd9c` passes that descriptor to
`mtk_typec_switch_register()` (`0xffffff8008bd15c4`). The wrapper's saved
evidence passes the same descriptor to generic `typec_switch_register()` at
`0xffffff8008cfe008`.

The focused factory KALLSYMS extraction in
`fusb304-cfi-target-kallsyms-20261214.txt` identifies
`0xffffff80092542b8` as
`__typeid__ZTSFiP12typec_switch17typec_orientationE_global_addr`, matching
the callback's `int(typec_switch *, typec_orientation)` signature. The four
Image bytes at that address (Image file offset `0x11d42b8`, with raw Image
mapping base `0xffffff8008080000`) are `44 a3 ba 17`, little-endian word
`0x17baa344`. Decoding its AArch64 `B` immediate gives displacement
`-0x11572f0` and target `0xffffff80080fcfc8`, the KALLSYMS-identified body
`fusb304_switch_set`. Thus the descriptor points at the callback's canonical
CFI branch entry; the entry branches to the function body.

The saved `mtk-typec-switch-set-wrapper-stock-disassembly-20261203.s` (SHA-256
`9550e4a6bd70901898aa0030b524a4af551eef112c8546be4d7911144ff39501`)
confirms the matching dispatch: `mtk_typec_switch_set` body
`0xffffff8008bd17c0` loads the registered `sw->set` slot at `+0x3b8` into
`x8` (`0xffffff8008bd1858`), computes the type-check base
`0xffffff80092542b8` (`0xffffff8008bd1828..0x8bd182c`), and reaches
`blr x8` at `0xffffff8008bd1838` only through its CFI range-check branch
(`0xffffff8008bd185c..0x8bd1868`). The FUSB descriptor's canonical entry is
the base value and is accepted by that branch. This statically resolves the
FUSB indirect callback target; it makes no claim that the callback executes on
a particular boot.

The active reconstruction agrees at the bounded source level:
`drivers/misc/mediatek/typec/switch/fusb304.c:25–28,101–124` assigns
`fusb304_switch_set` and the private state in the descriptor;
`drivers/usb/typec/mux.c:119–140` stores the descriptor callback and context;
and `drivers/misc/mediatek/typec/switch/mux_switch.c:150–169` dispatches
`entry->sw->set(entry->sw, orientation)`. Source SHA-256 values at review:
`fusb304.c` `24b80aae435f598cd151a49059cff488d2bdec700002b388d1cbc2e8faaac2a8`,
`mux.c` `5eb6174fde74efcf6ccd6b1676bca87a1f9682b38ef62f272e627e4c83d035b2`,
and `mux_switch.c`
`71cca5055993ce69a23be6a82353064cdda7e4f3e2da0e73789163c2d38f6a31`.

## FUSB state allocation tail

At probe `0xffffff80080fcd60..0x80fcd70`, the Image requests a zeroed
`0x58`-byte state allocation. Across the complete KALLSYMS-named FUSB code
functions (`fusb304_probe` `0xffffff80080fcd38`, `fusb304_remove`
`0xffffff80080fcfa8`, and `fusb304_switch_set` `0xffffff80080fcfc8`) the
saved raw listing accesses the state through `+0x30` only. These accesses map
the device, registered switch, pinctrl handle, and four pinctrl-state pointers
in bytes `+0x00..+0x37`. There are no state-object loads or stores at
`+0x38..+0x57` in those functions. The active `u8 stock_reserved[0x20]`
preserves allocation size without inventing fields and agrees with this
bounded evidence.

## Limits

This closes the statically checked FUSB descriptor-to-CFI-call edge and the
tail-access question for the named FUSB functions. It does not prove compiler
output parity for a future build, full Type-C class parity, FUSB probe
reachability or successful runtime orientation changes. No source behavior
change was warranted. No build, test, config generation, device run, boot or
flash was performed. No new Ghidra export was retained: saved Image assembly,
the extracted factory KALLSYMS range, and direct read-only Image bytes supplied
the needed facets. The temporary REA raw-Image session was closed without
snapshot or source mutation.
