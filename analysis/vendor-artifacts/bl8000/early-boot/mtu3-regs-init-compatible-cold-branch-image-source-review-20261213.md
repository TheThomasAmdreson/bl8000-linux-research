# MTU3 `mtu3_regs_init()` compatible branches — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory function: `mtu3_regs_init`, KALLSYMS VA `0xffffff8008ca5b68`, Image
offset `0xc25b68`; next exact KALLSYMS symbol is `mtu3_stop` at
`0xffffff8008ca5f40`.  
Active source: `drivers/usb/mtu3/mtu3_core.c`.

## Evidence and address mapping

Reused the retained main raw listing
`mtu3-regs-init.s` (SHA-256
`1a8b3128b9cc92c3a3e07315640bcc82a17afbf765be1cc294b6eeb87826cbbf`) and
added one read-only raw range for the previously unlisted cold blocks at
`0xffffff8008ca5e90..0xffffff8008ca5f40`:
`mtu3-regs-init-cold-branch-stock-20261213.s` (SHA-256
`a32b839080e4a0ceaf63d13778bb408733e91b8b2c8102430194b475a250c510`). The
validated KALLSYMS boundary lookup is saved in
`mtu3-regs-init-cold-branch-kallsyms-20261213.txt` (SHA-256
`ada9b8344b3fe38cb6e0b8bca641592eb3a6c415c3d4a56977c3b67e76963dff`). The
earlier range ended at the first return instruction `0xc25e90`; the new range
is within the same function and reaches the next symbol boundary at `0xc25f40`.

The authenticated factory base-plus-DTBO FDT is
`lk-main-dtb-overlay0-20261130.fdt`, SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`. Its
full `dtc -I dtb -O dts` decode is saved as
`factory-stock-merged-fdt-dtc-20261213.dts`, SHA-256
`46e96ab304e16218600453869e56c1eb574ee18db048c58bd3c5012d0a604858` (DTC
1.8.1; DTC emitted structural warnings, so this decode is used only to inspect
the compatible string properties, not as a tree-validity check). `/compatible`
is `mediatek,MT6877`; the complete decoded tree has no
`mediatek,MT6893` or `mediatek,MT6853` compatible property. This is the
authenticated package base-plus-overlay input, not a claim about later LK
fixups or a specific boot's final FDT.

## Checked branch and discovered source mismatch

At Image offsets `0xc25c18` and `0xc25c2c`, `mtu3_regs_init()` searches first
for `mediatek,MT6893`, then for `mediatek,MT6853` only if the first lookup
returns NULL. The exact callee identity/body is reviewed in
`of-find-compatible-node-image-source-review-20261213.md`.

The Image's matched-node path (`cbnz x0` at `0xc25c1c`, or non-null return
after the fallback) enters `0xc25c34`: log `disable accept_lgo`, then join the
shared block at `0xc25c48`. The no-match path is not inside that linear range;
`cbz x0` at `0xc25c30` branches to `0xc25ec0`. That cold block logs
`enable accept_lgo`, ORs `0x300` into MAC `+0x1610`, ORs `0x00100000` into MAC
`+0x30` and `+0x34`, then branches at `0xc25f3c` back to `0xc25c48`.

Therefore the three writes at the shared `0xc25c48..0xc25cbc` tail execute
after either compatible result: clear bit 2 at MAC `+0x1410`, set bit 10 at
MAC `+0x2414`, and set bit 0 at MAC `+0x1570`. Before this review, active C
placed those operations inside the `else` block and skipped them on the
no-compatible path. This was a real source/control-flow discrepancy, not an
unknown register-name issue.

Moved only those three statements outside the `if/else` in
`mtu3_regs_init()`. New `mtu3_core.c` SHA-256:
`f0abb108ca99f9b661a8fe0972c70dce96a5828d0b47fb3ddb8e51a9053a79f9`; prior
SHA-256: `32c3a7910342f12375fe8095f4cc0e6eb77da3f0d579dac02b7ddb51404ded70`.
The named masks match active definitions: `U2U3_AUTO_SWITCH=BIT(10)` and
`SW_U1/SW_U2_ACCEPT_ENABLE=BIT(8)/BIT(9)` in `mtu3_hw_regs.h`. No attempt was
made to assign vendor-specific names to custom offsets `+0x1570/+0x828/+0x860`.

For the authenticated base-plus-DTBO FDT only, neither searched compatible
exists, so the C branch is the no-match (`enable accept_lgo`) branch followed
by the shared three-write tail. LK may modify the final tree; runtime branch
selection is not asserted.

## Limits

This closes the compatible-lookup branch CFG and the source placement of its
shared register tail at bounded static scope. It does not identify the custom
register functions, prove final post-LK FDT values, or establish that a probe
or hardware write succeeded at runtime. No build, test, config generation,
device operation, boot, or flash was performed.
