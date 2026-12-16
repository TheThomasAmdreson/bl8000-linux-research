# SSUSB HOST-exit delay guard reference census — 2026-12-11

## Subject

Factory `ssusb_role_sw_set()` references byte VA `0xffffff800a60c038`
(Image offset `0x0258c038`). The byte is read before the later HOST-exit
delay and set to 1 on the first no-delay exit. It was unnamed in the saved
Ghidra pseudocode as `DAT_ffffff800a60c038`.

## Exact local reference

Factory Image: SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved raw function listing is
`ssusb-role-sw-set-image-disassembly-20261211.s` (SHA-256
`da34154bd47ab580758940b4e7551ee70435221495bc9cdb6b7e6c1c2f5ac6cb`).

- At Image offset `0xc2d8dc` (`ssusb_role_sw_set` VA
  `0xffffff8008cad8dc`), `ADRP x8` addresses page
  `0xffffff800a60c000`.
- At `0xc2d8e0`, `LDRB w9,[x8,#0x38]` reads the guard byte.
- If it equals 1, the callback runs its 200-iteration `__delay` loop. If not,
  the branch reaches `0xc2d988` and `STRB w9,[x8,#0x38]` stores 1.
- The adjacent `loops_per_jiffy` data at VA `0xffffff8009daf4b0` is separate;
  its value supplies the delay conversion and is already symbol-resolved.

The active reconstruction models this byte as the function-local
`static bool host_exit_delay_done` at `drivers/usb/mtu3/mtu3_dr.c:450`, which
matches the observed first/subsequent-exit semantics. The original C identifier
cannot be recovered from a stripped binary address alone.

## Bounded whole-Image direct-reference scan

The Image is 32,860,160 bytes. For a reproducible AArch64 scan, the file was
walked at 4-byte alignment using virtual base `0xffffff8008080000`, checked
against the known role-function VA/file-offset pair. Every candidate `ADRP`
instruction was decoded using its signed 21-bit page displacement. Of the 116
instructions targeting page `0xffffff800a60c000`, exactly one was followed
within six instructions by a typed unsigned-immediate byte/halfword/word/
doubleword load/store using base register `x8` and effective offset `+0x38`:
the `LDRB` above. A companion scan for `ADRP` followed by an `ADD` immediate
that materializes page offset `+0x38` found no additional matches.

This is a bounded instruction-pattern census, not Ghidra ReferenceManager
xref coverage. It narrows ordinary direct references to this function but
does not exclude indirect/computed pointers, a pointer copied from another
location, unaligned/embedded instructions, or data-driven access. Accordingly,
record the variable's **semantic role** as the SSUSB HOST-exit one-time delay
guard in the reconstruction; retain the exact original symbol/name as
unknown. Do not claim universal single-use/global-reference proof.

## Consequence for source reconstruction

The active function-local static boolean is supported by its matching
zero-before-first-exit / set-on-first-exit / delay-on-later-exit behavior and
the Image's unique matching direct reference under the census above. This
resolves the prior semantic-role uncertainty at bounded evidence scope. It
does not establish compiler-byte identity, concurrency semantics for
simultaneous callbacks, or whether the branch ran on #103. No build, test,
config generation, device, boot, or flash operation was performed.
