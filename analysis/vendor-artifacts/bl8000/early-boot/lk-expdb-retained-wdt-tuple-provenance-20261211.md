# LK expdb provenance of the retained watchdog tuple — 2026-12-11

## Question and conclusion

The fastboot `dump_pllk_log` output after USB #103 contains both a cleared
`wdt_status=0, fiq_step=0, exp_type=0` tuple and a later restored tuple
`wdt_status=6, fiq_step=0x44, exp_type=6`. This review checks whether the
nonzero values prove that #103 ended in a watchdog reset.

They do not. In the retained LK core, the `detect abnormal boot exp_type`
diagnostic is emitted from a path reached while LK parses/restores a retained
KEDUMP/expdb record. The fastboot dump is therefore evidence that LK found and
reported a nonzero saved record; it is not a same-run terminal reset capture
for #103. The numeric meaning of `exp_type=6` and the writer of the exact
three-field tuple remain unresolved. Do not equate that tuple with the cause
of #103's later Linux disconnect.

## Shipped LK artifact and analysis identity

- Artifact: `analysis/lk-a-core.bin`
- SHA-256: `be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`
- REA/Ghidra: ARM:LE:32:v7, load base and entry `0x46000000`, Ghidra 12.1.4.
- Prior matching analysis snapshot was imported from
  `../lk-a-core-analysis-resume-20261210.rea-snapshot.json`.
- New retained evidence bundle:
  `../lk-expdb-watchdog-tuple-evidence-20261211.rea-evidence.json`.
- Updated reusable Ghidra/REA snapshot, exported on close:
  `../lk-a-core-analysis-resume-20261211.rea-snapshot.json`.

## Address-level observations

1. The format string at `0x4609f43c` is
   `"%s detect abnormal boot exp_type:0x%x\n"`. Exact Ghidra references are
   `0x46032de6` and `0x46032df0`; both are in `FUN_46032ce4`, whose observed
   body is `0x46032ce4..0x46032f27` (580 bytes). Its two logging calls are
   `FUN_4602f4cc` and `FUN_460387e4`.
2. `FUN_4602f6c8` contains a KEDUMP/expdb restore path: it reads a record,
   checks its magic/size, iterates records, maps retained data, calls
   `FUN_46032fd4`, and on the successful retained-console branch calls
   `FUN_46033750(0)` followed by `FUN_46032ce4()`. The decompiled function
   uses a 4096-byte scratch array and callback-based partition access. This
   establishes the diagnostic's saved-state context; static analysis does
   not emulate the LK execution.
3. The string at `0x4609ad1c`,
   `"rc_wdt_status = %d, rc_exp_type = %d\n"`, is present in the LK image,
   but Ghidra reported no direct xrefs. A complete search of initialized LK
   memory for its absolute little-endian address also found no pointer. Its
   writer and relationship to the separately printed FIQ-step field are not
   established by this pass.

The Ghidra evidence IDs and full provider records are in the retained bundle;
key operations include string lookup (`ev_17e3178c9c3c4ee93fe0070796663850701ad09babfd5895ca02aef707a25e01`), exact xrefs (`ev_9f8667a7c6c1e131fc3925bedaa32f879cba4661cf38128de46cecf52f7a10bc`), and the parent restore-path pseudocode (`ev_e9933afe3b72ca0f1515e3d86eff1164baad52aa47f05df0abff4d26ddc5e877`). The code/data evidence is from the shipped LK artifact; Ghidra's generic ARM raw-image model does not emulate firmware or MMIO.

## Fastboot output cross-check

`diagnostics/fastboot-pllk-usb103-after-success.txt` shows an initial cleared
tuple around lines 7110–7143 and the nonzero restored tuple around lines
7152–7153, followed by `detect abnormal boot exp_type:0x6`. A separate
`diagnostics/fastboot-pllk-after-usb86-acm-highspeed.txt` also reports
`wdt_status=0x6`, `fiq_step=0x44`, `exp_type=0x6`. The repeated tuple across
separate diagnostic dumps is consistent with retained state; it weakens any
attempt to assign it specifically to #103. Neither file is a same-run LK
record captured at the #103 terminal event.

The controlled #103/#104 contrast and the factory-kernel first-ping capture
remain the stronger evidence for the inherited-watchdog hypothesis; see
`lk-watchdog-103-vs-104-controlled-contrast-20261205.md` and
`watchdog-first-ping-runtime-crosscheck-20261206.md`. Report the #103 watchdog
explanation as strongly supported by timing and the #104 control, not as a
direct reset-cause observation.

## What remains open

- No authoritative LK enum/table/source was recovered that assigns the
  semantic meaning of `exp_type=6`, `wdt_status=6`, or `fiq_step=0x44`.
- The saved-record writer and record layout have not been fully traced.
- No same-run #103 LK record ties the nonzero tuple to the #103 boot.
- The exact flashed #103 image and final LK handoff FDT remain unavailable.

This closes only the provenance question for the printed abnormal-boot
diagnostic. It does not close LK watchdog cause attribution or the loading
audit. No build, test, config generation, device action, or flash was done.
## Additional LK expdb filter analysis (2026-12-11)

Static Ghidra analysis of LK function `FUN_46032fd4` at `0x46032fd4` was
retained as REA evidence `ev_d0e2c317549bec74c3b222e0daa2250f12f101aac6c1763e38adf4a095a1a76b`
(parent function dossier `ev_386b2ea9e9f17e8a9887946d0a8921204ca9a3f34d434ac78d3fbaa5c8bba3d6`).
The function validates an expdb record using its length/offset fields and the
`0xaeedead0` magic-derived value, compares selected record fields against
globals, and may call `FUN_46032ce4` to inspect/log abnormal-boot metadata.
It returns a Boolean filter/decision. The pseudocode does not establish a write
to the retained watchdog tuple fields (`rc_wdt_status`, FIQ step, or exp_type),
so this is not the tuple writer. `FUN_46032ce4` likewise appears to inspect and
diagnose a record; the writer and enum semantics remain open. See the saved
REA snapshot for the retained function evidence; this is decompiler output,
not recovered original C.
## Record-field mapping from the LK diagnostic formatter (2026-12-11 continuation)

Reopened the same raw LK artifact and rechecked `FUN_46032ce4` at
`0x46032ce4`. Its full pseudocode is retained in REA snapshot evidence
`ev_88878cdc6a0698cfadcb3e72971c226b646f2d4a84eef48b0fc2b27eb72e3603`.
The format string at `0x4609f4e4` is
`"%s. wdt_status 0x%x, fiq_step 0x%x, exp_type 0x%x\n"`; exact xrefs are
`0x46032d7e`, `0x46032d86`, `0x46032e3c`, and `0x46032e44` (the paired
logger backends at two branches).

The decompiler shows the formatter taking `wdt_status` from the saved-record
header at `record+0x40`, `fiq_step` from the first word of the trailing record
at `record+record_length`, and `exp_type` from the next word after XOR with
`0xaeedead0` when the decoded value is below `0x10`. For larger decoded values
the logging branch passes the raw second word. Thus the printed `6 / 0x44 / 6`
is consistent with fields decoded by LK from a retained record; it still does
not identify the record's original writer or prove that this tuple was produced
by #103's current boot. The record parser also assigns a global pointer to the
trailing record and mutates parser state; those stores are not established as
the persistent-record writer.

The string `"rc_wdt_status = %d, rc_exp_type = %d\n"` at `0x4609ad1c` still has
no direct xrefs in this Ghidra view. `FUN_46033750` at `0x46033750`, called by
the restore path with argument zero, is only observed assigning that argument
to a global context field at offset `+0x24`; its field meaning is unknown and
it is not evidence of writing the watchdog tuple. Dossier evidence is
`ev_b698471a3298da6d165b251015760269d7569389de4516520923991bcf7e65aa`.

The large caller `FUN_46030820` (KEDUMP/mrdump path) calls the formatter but
has no referenced strings matching `wdt`, `fiq`, or `exp_type`; this inspection
does not identify the tuple writer. REA evidence for the summary dossier is
`ev_585dadd76c2404130318e0f8cd3df3d94bb666575bd37702a97e83412586d624`.
All statements here are static Ghidra observations over LK SHA-256
`be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`, not
emulated LK execution or recovered C source.
## LK WDT initialization and reset control-flow slice (2026-12-11 continuation)

Static review of strings and xrefs identifies a separate WDT configuration
path. `FUN_460042b4` (`0x460042b4`; dossier
`ev_eb070d5a4f974caf90a4cb29576489c8f2acc9ceb90f7b9d18d06172ad747ebd`)
performs staged LK initialization and calls `FUN_4605a1f8()` when its
preceding status check is nonnegative. It then continues through additional
initializers. This establishes that the WDT configuration helper is part of
that LK init path, but the raw binary has no recovered original symbol names
for these functions.

`FUN_4605a1f8` (`0x4605a1f8`; dossier
`ev_3634871d1dc4e014f76933c0b00507d076cc4004085aea4f960700e7a1cd4daa`)
reads WDT MMIO at `0x10007010`, checks helper-derived mode values, writes
`0x10007000` and `0x10007024`, then calls `FUN_4605a018(10)`. The latter
(`ev_b19b7152f4f451aaf3b0daef2a2abdb6a8dc1402ecd52e5a08b62b4bc7d50600`)
writes `10 << 11 | 8` (`0x5008`) to `0x10007004` and to a shadow global.
`FUN_4605a034` writes unlock key `0x1971` to `0x10007008`; it has nine callers.
The helper's observed direct behavior is an unlock write, not proof by itself
of a periodic kick schedule. These values and ordering are Ghidra
decompiler/MMIO observations; hardware timing semantics were not emulated.

`FUN_46059f54` (`0x46059f54`; dossier
`ev_8a3e61bb988e723980340e09d49602060ba34c6516101cdf6e35cf82fd1d3b7c`)
looks up an `apwdt_en` property and conditionally updates WDT registers,
including `0x10007030`/`0x10007034`; the exact property-value branch is in the
retained pseudocode. `FUN_4605a33c` (`0x4605a33c`; dossier
`ev_af43417ef8de6b5286edc63526cfeb6699faa77a844a1a438daf9863dc6dbe27`)
is an explicit non-returning reset path: writes key `0x1971`, changes
`0x10007024` and `0x10007000` control bits, waits via a 100-unit helper,
logs, calls `FUN_4601db54`, and enters an infinite loop. Nearby strings
`mtk_wdt_reset`, `mtk_arch_reset`, and `mtk_arch_full_reset` support these
function-role inferences; they do not prove reset cause for a prior boot.

This closes a small LK WDT configuration/reset-control-flow slice only. It
does not reveal a periodic feed loop, prove the Linux-side inherited timeout,
attribute #103's reset, or identify who wrote the retained expdb tuple.
## `wdt_check_exception` and pre-reset expdb metadata write (2026-12-11 continuation)

The reference to the log label `wdt_check_exception` in LK's entry/init
routine is adjacent to a call of `FUN_4605a43c` (`0x4605a43c`; dossier
`ev_9c2625e41c11a98245f8114209579d9e27074d01ad78b53212b67b7f0e4fb514`).
Its pseudocode reads `0x10007020`, clears that register by writing zero, and
calls `FUN_4605a424` if `((status & 0xbfffffff) != 0 || *(0x1000700c) != 0)`
and a separate global value is not 99. The condition's global meaning is
unknown. This is an observed early LK exception/reset decision; static
analysis does not establish how the hardware status bits were set.

`FUN_4605a424` calls `FUN_4604d848` before its reset log and terminal
`FUN_4601dd24`/infinite-loop sequence. `FUN_4604d848` is an expdb storage path
(dossier `ev_2a398687c6e56c1a512283bfcc2f1d4a67af328e29d8cf637f0c1315c79e1a41`):
it zeroes a 0x34-byte local buffer, invokes `FUN_4604d3b0`, then uses the
partition write helper `FUN_460559b8` to update expdb data and metadata. The
0x34-byte block is validated/initialized by `FUN_4604d36c` with signature
`0x785690ef`; it manages a write offset/size. Dossiers:
`FUN_4604d3b0` `ev_61bd18277c1c4abb3213f0ba73c0f83be54a065c8e93474f1adba76d56796ee7`,
`FUN_4604d36c` `ev_4017a673963767fcb74e61f32bbdf6e6a2e53790f72362d7c434db43ff8d1889`,
and `FUN_460559b8` `ev_d2280a2d4eeaef914116521e5ec4d7394d219a54495d529605c4b7828371d0d1`.
This proves an LK expdb write on this reset path, but the object is the
0x34-byte storage/index header and no field correspondence to the decoded
`wdt_status / fiq_step / exp_type` tuple is shown. It is not established as
the retained tuple writer.

The `mtk_wdt_doe_setup` and `wdt_check_exception` strings are diagnostic
labels in the large LK init function `FUN_46003800`, not recovered function
symbols. At the relevant callsites it invokes `FUN_46059f54` (DOE setup) and
`FUN_4605a43c` (exception check), then logs the stage label. Preserve that
distinction when naming recovered functions. The current evidence narrows the
tuple-writer search: LK's known pre-reset expdb writer handles a distinct
header; continue examining the separate captured record/data producer and
remaining LK reset/exception paths.
## Direct callers of the observed partition-write helper (2026-12-11 continuation)

Ghidra reports six direct callers of `FUN_460559b8` in the imported LK image:
`FUN_46026084`, `FUN_4604c55c`, `FUN_4604d3b0`, `FUN_4604d520`,
`FUN_4604d848`, and `FUN_46054798` (caller facet on dossier
`ev_d2280a2d4eeaef914116521e5ec4d7394d219a54495d529605c4b7828371d0d1`).
The inspected bodies show separate objects: `FUN_4604d848` updates expdb's
0x34-byte index/header; `FUN_4604c55c` reads/writes a 0x20-byte `BCAB`
signature block at a 0x800 offset; `FUN_46054798` writes a 0x4000-byte
`ENV_v1` block at offset 0x20000 and updates a checksum. These are not shown
to contain the watchdog tuple.

`FUN_4604d520(param_1,param_2)` is a further expdb-shaped candidate: it accepts
indices below 6, initializes a 0x34-byte local block with `FUN_4604d3b0`,
stores either `0x44495341`/`0x454e454e` for selected indices or `param_2` in a
word indexed by `param_1`, then sends the 0x34-byte block through
`FUN_460559b8`. Its direct-caller facet is empty and exact xrefs to its entry
are empty in this import, so an active call path (including any indirect
callback) is unproven. Its indexed fields do not directly match the parsed
record's `+0x40`/trailing two-word tuple without additional layout evidence.

This inventory bounds direct users of this one low-level helper; it is not a
whole-image proof that no other partition-write API exists. It narrows the
likely tuple writer away from the reviewed direct paths while leaving the
captured record's producer unresolved.

## LK validator proves the mboot-params record layout (2026-12-11 continuation)

Reopened the retained LK snapshot and decompiled `FUN_46032fd4` again. New
Evidence ID:
`ev_26284bf1d8c2ef3b76bf6210e37b8be4065330b969411a9983067d8184f7aa35`.
The validator requires header field `+0x04` to be `0x40`, checks
`off_linux(+0x2c) == off_llk(+0x14) + ALIGN(sz_lk(+0x18), 64)`, reads the
preloader WDT status at `record+0x40`, and takes FIQ step / exp_type from
`record+off_linux` and `record+off_linux+4`. `FUN_4602f6c8` maps the candidate
KEDUMP/expdb record, validates it, and calls the tuple formatter on acceptance
(Evidence `ev_29bc7d89cbb5bc79a6c57d3322678d79b3cbd555d77e3e13fa0764f8ced76542`).
Formatter Evidence
`ev_633030daaf1d9340ebd3bbf539ff7bce33fec1098c4f7c30e6dd0b6ea8f80d33`
confirms it reads those same fields. This resolves the record-layout link to
the factory `mboot_params_buffer` and Linux `last_reboot_reason` structures;
it does not identify the writer/transfer of the persisted expdb copy, the age
of the particular record, or #103's reset cause.

The factory `kwdt_dump_func` also directly calls
`aee_rr_rec_exp_type(AEE_EXP_TYPE_HWT=1)` before saving regs, then
`mrdump_common_die(0, AEE_REBOOT_MODE_WDT=4, ..., &saved_regs)`. The active
reconstruction now includes the missing type write and exact first argument
in `drivers/misc/mediatek/aee/hangdet/aee_hangdet.c`. Details and bounded raw
listing are in `aee-retained-exception-symbols-review-20261211.md` and
`aee-kwdt-dump-caller-stock-disassembly-20261211.s`; no build/object parity
check was run.

## LK payload restore source path (2026-12-11 continuation)

Additional static tracing of `FUN_4602f6c8` found it iterates `0x40`-byte
records from a `0x1030`-byte table and recognizes `SYS_PSTORE_RAW` at
`0x4609e400` and `SYS_RAMCONSOLE_RAW` at `0x4609e380`. The RAM-console record
is read into an LK-provided addr/size buffer, content-checked, validated with
`FUN_46032fd4`, copied to the accepted region, and passed to the tuple
formatter. This identifies the LK-side named-record payload path; the table
writer, exact mapping to the current kernel `mboot_params_buffer`, and record
age remain unknown. The pstore record is a separate read path and its payload
semantics are still open. Full bounded call/helper details are in
`lk-kedump-pstore-ramconsole-restore-path-20261211.md`.

## Restore-versus-write gate follow-up (2026-12-11 continuation)

The earlier statement that `FUN_46030820`'s ordering relative to prior-state
restore remained open is superseded. Its first-entry path calls
`FUN_46032ce4`; a false result selects `FUN_4602f6c8` (restore/read), while a
true result selects the new expdb table/raw-record writer. Re-entry selects
restore/read directly through the one-shot flag. The precheck returns false
for observed WDT status values 0, 2, and `0x800`; nonzero values other than
2/`0x800` can pass if the other checks accept the record.

This settles static branch order only. It does not show which path #103 took,
that the writer completed, or the age/source boot of the reported
`6 / 0x44 / 6` tuple. The repeat of that tuple across #86 and #103 remains
consistent with an older retained record. Evidence: dispatcher
`ev_bde1d9577911ebbba4222b766278b2a0cb0f79a4a0324ad34ca6d8bac8555f0e`,
precheck `ev_88878cdc6a0698cfadcb3e72971c226b646f2d4a84eef48b0fc2b27eb72e3603`,
and restore path
`ev_29bc7d89cbb5bc79a6c57d3322678d79b3cbd555d77e3e13fa0764f8ced76542`.

## Precheck predicate correction (2026-12-11 continuation)

The immediately preceding summary that `FUN_46032ce4` rejects WDT statuses 0,
2, and `0x800` was too broad and is superseded by its exact branch behavior.
After buffer/header validation, a decoded `exp_type` in 1..15 returns true
independently of WDT status. If the decoded type is zero and `fiq_step` is
nonzero, the function returns `wdt_status != 0` directly, so 2/`0x800` are
not rejected on that route. Only the decoded-zero/zero-step and undecodable
(type >=16) fallback routes reject 2 and `0x800`; all routes reject status 0
unless a prior nonzero exp_type already returned true. Missing/invalid buffers
return false.

The exact disassembly at `0x46032d64`, `0x46032dda`, `0x46032dfa`, and
`0x46032ea2..0x46032eb8` is retained as Evidence
`ev_30d2aff2203202527e984493ff089dde7fcad5aa3e2f6b3c6ad27b3fd73101ce`.
Thus, conditionally, the observed exp_type 6 would select true if it were in
the buffer passed to that invocation; the historical LK output does not prove
that buffer identity or a #103 execution of the path. This does not resolve
record age, write completion, or #103 reset attribution.
