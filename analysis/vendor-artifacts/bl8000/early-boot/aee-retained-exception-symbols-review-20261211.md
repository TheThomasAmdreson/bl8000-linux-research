# Factory AEE retained-exception symbols: bounded review

## Scope and artifact

Factory uncompressed ARM64 Image:
`analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`, base
`0xffffff8008080000`. KALLSYMS was decoded using the validated
`analysis/scripts/extract_bl8000_kallsyms.py` parser (168,096 symbols; marker
offsets are independently checked).

## Findings

Image strings include AEE/FIQ diagnostic formats such as
`num_die-%d, fiq_step-%d last_step-%d` and variants including `next_step`.
Exact KALLSYMS entries expose these helper symbols:

| Symbol | Image VA | Image offset |
| --- | ---: | ---: |
| `aee_rr_rec_fiq_step` | `0xffffff8008a45bb0` | `0x009c5bb0` |
| `aee_rr_rec_exp_type` | `0xffffff8008a45bfc` | `0x009c5bfc` |
| `aee_rr_curr_exp_type` | `0xffffff8008a45c44` | `0x009c5c44` |
| `aee_rr_last_fiq_step` | `0xffffff8008a481bc` | `0x009c81bc` |

Associated `.cfi_jt` entries observed in KALLSYMS:
`aee_rr_rec_fiq_step.cfi_jt` `0xffffff800925c7fc`,
`aee_rr_rec_exp_type.cfi_jt` `0xffffff8009263070`,
`aee_rr_curr_exp_type.cfi_jt` `0xffffff80092656fc`, and
`aee_rr_last_fiq_step.cfi_jt` `0xffffff8009272020`.

The LK diagnostic string `rc_wdt_status = ...` is absent from the factory
kernel Image, consistent with its origin in bootloader/retained diagnostics.
Later bounded analysis identified the exact Linux AEE writers and proved that
their mboot-params layout matches the fields accepted by the LK validator.
The persisted expdb record's producer/transfer path and age remain unknown.
The LK expdb 0x34-byte storage/index-header writer already traced is a distinct
object; do not conflate it with the still-unidentified persisted-copy writer.

## Analysis-tool limitation and next steps

Cold REA/Ghidra raw-Image analysis timed out at 330 seconds and again at 390
seconds after the startup setting was raised. Neither produced a complete
analysis result. Do not treat either timeout as evidence or repeat the same
import unchanged. The retained native project is Ghidra 12.2, while the
installed CLI/adapter checked in this session is Ghidra 12.1.4 and rejected the
project as newer. Project provenance and reopening instructions are in
`sources/bl8000-linux-4.19/device/blackview/bl8000/vendor-image-analysis.md`
and `SESSION_CONTEXT.md`.

Resume using bounded raw AArch64 disassembly plus the validated KALLSYMS map,
or a compatible Ghidra 12.2 installation/project. Recover each helper's exact
arguments, memory writes, callers and surrounding record structure; correlate
with LK/preloader parsing and write APIs. Then continue the broader factory
loading/source-closure checklist. The static boot audit remains incomplete.

No kernel build, config generation, test, phone operation, boot, or flash was
performed for this review.

## Factory helper semantics and caller confirmation (continuation)

The bounded listings are preserved in:

- `aee-fiqa-record-helpers-stock-disassembly-20261211.s`
- `aee-last-fiq-step-helper-stock-disassembly-20261211.s`
- `aee-exception-die-callers-stock-disassembly-20261211.s`
- `aee-kwdt-dump-caller-stock-disassembly-20261211.s`
- `aee-last-fiq-step-reference-stock-disassembly-20261211.s`
- `mboot-params-init-stock-disassembly-20261211.s`
- `mboot-params-early-init-stock-disassembly-20261211.s`

Factory instructions establish the following ABI/data flow (AArch64 argument
registers):

| Factory function | Image behavior |
| --- | --- |
| `aee_rr_rec_fiq_step` | `w0` is masked to 8 bits; if `mboot_params_init_done` (`0xffffff800a223d00`) is 1 and `mboot_params_buffer` (`0xffffff800a223d08`) is non-NULL, read `off_linux` at buffer `+0x2c` and store the masked step word at `buffer + off_linux + 0`. |
| `aee_rr_curr_fiq_step` | Read the word at `buffer + off_linux + 0`; return 0 if the buffer is NULL. |
| `aee_rr_rec_exp_type` | `w0` is the type; require init-done, non-NULL buffer, and type <= 15. If the word at `buffer + off_linux + 4` is zero, write `0xaeedead0 | type`; otherwise preserve the first type. |
| `aee_rr_curr_exp_type` | Read `buffer + off_linux + 4`; XOR with `0xaeedead0`; return decoded value if it is `< 16`, otherwise return the stored word. |
| `aee_rr_last_fiq_step` | Read `off_linux` from `mboot_params_old` (`0xffffff800a223d18`) and return the old buffer's first Linux word, with zero defaults for unset state. |

The exact factory `mboot_params_init` at `0xffffff8009c6c08c` stores its input
buffer in the global at `0xffffff800a223d08`, reads/writes `off_linux` at
`+0x2c`, and sets `mboot_params_init_done` at `0xffffff800a223d00` only after
initialization succeeds. The loaded header signature is the numeric literal
`0x43474244` (the source comment labels it `DBRR`); the 0x40-byte header's
field offsets match the donor `struct
mboot_params_buffer`. `mboot_params_save_old` copies the retained buffer before
the Linux segment is reset for new AEE records. This bounds the factory data
layout; it is not proof of the physical SRAM mapping or of the specific LK
expdb copy operation.

The direct-BL census against the hash-verified Image found eight candidates
for `aee_rr_rec_fiq_step`, all in `mrdump_common_die` (`0xffffff8008a4d714`);
all eight decode as real calls in the saved complete bounded function listing.
That function writes stages `0x40..0x47`. In particular it writes `0x44` at
`0xffffff8008a4d854`, then calls the exact-symbol target
`mrdump_mini_add_extra_misc` (`0xffffff8008a4d024`), and only after that call
returns writes `0x45` at `0xffffff8008a4d860`. Thus a saved `fiq_step=0x44`
means the last recorded common-die stage is immediately before/during
`mrdump_mini_add_extra_misc`; it does not by itself identify why execution
stopped. The stage ordering agrees with the donor enum
`COMMON_DIE_EMISC=68`, but donor enum labels are a structural cross-check, not
factory provenance.

The bounded BL census found direct calls to `aee_rr_rec_exp_type` from:

| Caller and call site | `w0` immediately before call | Meaning in comparison source only |
| --- | ---: | --- |
| `mrdump_common_die`, `0xffffff8008a4d890` | 5 | hang-detect branch (reboot reason comparison is 9) |
| `ipanic`, `0xffffff8008a4d94c` | 2 | kernel exception/panic |
| `ipanic_die`, `0xffffff8008a4da14` | 2 | kernel oops |
| `kwdt_dump_func`, `0xffffff8008a4f170` | 1 | hardware-watchdog dump path |

These sites match the active reconstruction's
`drivers/misc/mediatek/aee/mrdump/mrdump_panic.c` control-flow sequence and
the `mboot_params.c` helper layout at bounded semantic scope. The two active
files are byte-identical to their Xiaomi-tree counterparts (SHA-256
`be65a72ef8e9ea27f7d1d163a180d43e1f2cfa8f0bddbada3b85d0ba8bff0062` for
`mrdump_panic.c`, `ca4e85f0d680648547976319e77fb05947736b07e1674af9697270175c9aaa29`
for `mboot_params.c`). Captured factory config has
`CONFIG_MTK_AEE_IPANIC=y` and `CONFIG_MTK_AEE_HANGDET=y`. This comparison
confirms those files are credible source candidates for the observed behavior;
it does not establish exact BL8000 C provenance or full object parity.

The old tuple's `exp_type=6` is not explained by the four direct call sites
above (which pass 1, 2, or 5). Indirect calls or other producers remain
possible, and the enum meaning of 6 remains unresolved. The LK validator now
proves the restored layout: `wdt_status` is at record `+0x40`, while Linux
`fiq_step`/`exp_type` are at `off_linux/+0/+4`, with `off_linux` computed from
the LK segment end. This matches the factory mboot-params header and Linux
last-reboot-reason layout. LK `FUN_46030820` now identifies the corresponding
dump-table producer: it stores its validated type-1 mboot-params ABI region as
`SYS_RAMCONSOLE_RAW`, and `FUN_4602f6c8` restores and validates that named
record. See `lk-kedump-pstore-ramconsole-restore-path-20261211.md`. Exact
pointer identity across handoff, raw storage destination, producer timing,
record age and `exp_type=6` remain unresolved, so the repeated old tuple still
cannot be attributed to #103's own terminal event.

`aee_rr_last_fiq_step` has one direct-BL candidate in
`powerup_reason_show` at `0xffffff8008a45230`; the body uses a nonzero result
to replace the displayed boot reason with `kpanic`. This is a consumer of the
saved old FIQ step, not a producer.

## Updated conclusion and remaining work

The Linux-side mboot/AEE writers of the FIQ-step and encoded exception-type
fields are now identified in the factory Image, and the `0x44` stage has a
bounded caller/control-flow interpretation. LK `FUN_46030820` creates the
`SYS_RAMCONSOLE_RAW` table entry from its validated type-1 mboot-params ABI
region, and `FUN_4602f6c8` restores and validates that named record. Still
unresolved are `exp_type=6`, exact raw partition destination and persistence,
producer timing, whether this record predates #103, and the reset cause of
#103. Continue tracing the LK storage callback and retained region against the
authenticated factory DT; keep the
watchdog no-reset attribution separate from the USB #103 runtime evidence.

## LK restored-record identity and HWT writer correction

The saved LK Ghidra snapshot was reopened against the same LK SHA-256
`be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`, using
the existing provider-neutral snapshot rather than a cold import. New Ghidra
Evidence:

- `FUN_4602f6c8`
  (`ev_29bc7d89cbb5bc79a6c57d3322678d79b3cbd555d77e3e13fa0764f8ced76542`)
  maps/restores saved KEDUMP/expdb candidates, passes a candidate to
  `FUN_46032fd4`, and invokes `FUN_46032ce4` when the candidate is accepted.
- Validator `FUN_46032fd4`
  (`ev_26284bf1d8c2ef3b76bf6210e37b8be4065330b969411a9983067d8184f7aa35`)
  requires `record+0x04 == 0x40`; reads `off_llk` at `+0x14`, `sz_lk` at
  `+0x18`, and `off_linux` at `+0x2c`; requires
  `off_linux == off_llk + ALIGN(sz_lk, 64)`; reads PL `wdt_status` at `+0x40`;
  and validates Linux `fiq_step` at `+off_linux` and `exp_type` at
  `+off_linux+4` using the `0xaeedead0` encoding. This exactly matches the
  factory Image's mboot-params header and `last_reboot_reason` layout.
- Formatter `FUN_46032ce4`
  (`ev_633030daaf1d9340ebd3bbf539ff7bce33fec1098c4f7c30e6dd0b6ea8f80d33`)
  consumes those same fields and emits the logged tuple. It is not a writer.

This establishes LK's recognized record layout and the Linux-side field
writers, but not the exact writer/generation of this particular persisted
record or its attribution to #103. The LK expdb storage/index helper remains a
separate storage layer; the saved parser's consumer path must not be conflated
with the record producer.

Factory `kwdt_dump_func` (`0xffffff8008a4f09c`) calls
`aee_rr_rec_exp_type(1)` (`AEE_EXP_TYPE_HWT`) at `0xffffff8008a4f170`, after
the WDT reload-key write and before saving `saved_regs`. It then calls
`mrdump_common_die` at `0xffffff8008a4f1f4` with `w0=0`, `w1=4`
(`AEE_REBOOT_MODE_WDT`), the HWT message pointer, and `&saved_regs`. The donor
source had omitted the type-1 record and passed
`AEE_REBOOT_MODE_HANG_DETECT` (9) as the first argument. The active
reconstruction now records `AEE_EXP_TYPE_HWT` and passes 0. Active file
SHA-256: `6a016a97fee82f935402a614f986f0d8cee05fe61a74ab14aab413fe0daa251c`.
This is a bounded Image-derived source correction only; no compile or object
parity check was run. Raw listing:
`aee-kwdt-dump-caller-stock-disassembly-20261211.s`.

The historical `exp_type=6` still does not match this factory HWT writer's
type 1, nor the other directly observed writer arguments (2 or 5). Indirect
or unlocated producers and older records remain possible. Do not assign type
6 an enum meaning or claim it identifies #103's reset.
