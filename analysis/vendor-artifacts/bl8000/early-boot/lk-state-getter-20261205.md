# LK state getter used by the handoff loop — 2026-12-05

## Artifact and method

Target: `analysis/lk-a-core.bin`, SHA-256
`be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`,
loaded as little-endian ARM32 raw code at `0x46000000`. The saved evidence
was produced using REA / Ghidra 12.1.4 in a separate LK analysis session; the
currently open REA session is bound to the vendor kernel, not this LK payload.
Static analysis only; no LK runtime state was observed.

## Recovered function

`FUN_46025990`, exact body `0x46025990..0x46025997` (8 bytes), has no
arguments and returns one 32-bit value in `r0`. Instructions:

```asm
0x46025990  ldr r3, [0x46025998]  ; PC-relative literal resolves to global slot
0x46025992  add r3, pc
0x46025994  ldr r0, [r3]          ; dereference global at 0x460bda44
0x46025996  bx  lr
```

The literal resolves to address `0x460bda44`; for the selected raw mapping the
corresponding file offset is `0xbda44`. **Correction (2026-12-05):** the exact
raw file's little-endian word at `0xbda44` is `2`, not `1`. The adjacent word
at `0xbda40` is `1`; the earlier note transposed these two neighboring values.
The SHA-256 was rechecked as
`be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`, and
the address-to-file calculation is `0x460bda44 - 0x46000000 = 0xbda44`.
Ghidra reports a single direct reference to that global,
the read at `0x46025994`, and the getter itself has many callers. The direct
reference listing is not proof that no alias-based or runtime-only writer
exists.

At the LK loader candidate's handoff loop (`0x46029f3c..0x46029f50`), the
getter return guards an optional log. Later at `0x46029f4c..0x46029f58`, the
same returned value controls whether the code tests a loaded word through
`[sp+0x1c]` and branches to the alternate loop path. Other loader sites
compare its return against 0 or 2. Thus the exact mechanical fact is a global
control/configuration value; do not rename it to a kernel-boot state or claim
that it selects K32/K64. Its semantic name, runtime value in attempt #103, and
all indirect writes remain unresolved.

REA evidence from the saved LK analysis session:

* Function dossier: `ev_3aea136820c206b479f5ecab5ec118eebf8270c1de18c43b25e73a752ebb007f`.
* Direct global xrefs: `ev_de92d937a3357bfc8f127f7cf5cdc7acaa58238e54e5e5b06170358dbaaad495`.
* Existing forced-Thumb loader context:
  `lk-finished-log-state-loop-thumb-20261201.s` and
  `lk-image-preparer-loader-thumb-20261201.s`.

## Writer scan boundary

The saved `xrefs` record for `0x460bda44` contains only the read at
`0x46025994` (record `ev_de92d937a3357bfc8f127f7cf5cdc7acaa58238e54e5e5b06170358dbaaad495`).
To extend that result without switching the live vendor-kernel REA session,
the exact LK bytes were wrapped as raw ARM and Thumb code in temporary ELF
objects and disassembled locally with LLVM 23.1.5. A whole-payload Thumb
instruction-text scan (394,555 decoded instructions, including data decoded
as code) found exactly one `LDR literal → ADD PC` pattern whose arithmetic
resolves to `0x460bda44`: `0x46025990..0x46025994`, the getter's read. The
same pattern scan in ARM mode (225,206 decoded instructions) found none. A
separate byte search found no inline little-endian pointer literal for
`0x460bda44`. This corroborates the saved direct-xref result for those
specific reference forms, but is not a proof of no stores: mixed-mode/code
boundaries, MOVW/MOVT or other address construction, aliases, and stores
through pointers derived elsewhere still need data-flow analysis. Keep all
writers unresolved. The payload word at offset `0xbda44` is `2`.

The active REA/Ghidra session is bound to the vendor kernel, so this LK xref
evidence is retained from the earlier saved LK session; do not describe the
live kernel session as an LK session.

This narrows the audit question: remaining LK work is to identify writes and
meaning of the getter's global without treating its raw initialized value as
the live attempt #103 value, then recover the loader branch and final handoff
register/FDT/watchdog evidence. No boot image, Ghidra project, or device was
changed.
