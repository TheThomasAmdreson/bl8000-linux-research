# LK SMC boot wrapper ABI review — 2026-12-05

## Scope and authority

This note decodes only the shipped LK core bytes in `analysis/lk-a-core.bin`
(SHA-256 `be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`),
raw ARM32/Thumb mapping `0x46000000 + file_offset`. The bounded listing is
`early-boot/lk-smc-boot-candidate-thumb-20261201.s`. No source-level semantic
name for the containing routines is asserted. These static callsites do not
establish that the path ran in attempt #103.

## Wrapper chain and recovered ABI

- Candidate wrapper `0x46028354` receives four AAPCS32 register arguments:
  `r0..r3`. It saves them as `r4=arg0`, `r8=arg1`, `r7=arg2`, `r6=arg3`.
- It calls `0x46035824` with the same four register values. This helper stages
  an eight-argument call to `0x46035804`: `r0=0x82000115`, `r1=arg0`,
  `r2=arg1`, `r3=arg2`; its outgoing stack words at `[sp+0,+4,+8,+12]` are
  `[arg3,0,0,0]`.
- At `0x46035804`, after saving `r4-r7`, instructions load incoming stack
  words `[sp+16,+20,+24,+28]` into `r4-r7`. Since the 16-byte save precedes
  these loads, those addresses correspond to the caller's original
  `[sp+0,+4,+8,+12]`. Thus `r4=arg3`, and `r7/r6/r5` hold the three zero-valued
  output pointer slots.
- `0x46035804` executes `smc #0` with `r0=0x82000115`, `r1=arg0`,
  `r2=arg1`, `r3=arg2`, and `r4=arg3`. On return, it conditionally stores
  returned `r1`, `r2`, and `r3` through pointers in `r7`, `r6`, and `r5`,
  respectively. The helper does not store returned `r0`.
- The exact loaded BL31 has already been analyzed at its observed runtime
  mapping. `early-boot/../tee-sip-handoff-review-20261201.md` confirms this FID
  routes to its bootloader SiP handler, validates x1 as the kernel entrypoint,
  saves `(pc,arg0,arg1,k32_64)`, and prepares the selected K32/K64 entry
  context. The vector's normal return restores that context and reaches
  `eret`. Thus the monitor-side meaning is Image-evidenced; this note isolates
  the LK-side arguments. The generic Xiaomi/MTK source is not used as authority.
- Returning through `0x46028354`, it re-reads LK state via
  `FUN_46025990`. While that helper reports state `<=2`, it repeats the
  `0x46035824` call with the original four args. This is a retry/state loop,
  not evidence that the secure call returned success.

## Caller-specific facts and unresolved values

The loader/state-loop slice at `0x46029fd8..0x4602a000` has two call forms.
The first arm explicitly sets `(r0,r1,r2,r3)=(fp,r8,0,1)` before calling
`0x46028354`; therefore the inner SMC receives `(r1,r2,r3)=(fp,r8,0)` and
the wrapper stages `arg3=1`. The alternate arm sets `r1=*(sp+0x18)` and
`r2=r8`; the reaching definition of r3 is the zero value loaded/tested at
`0x46029fd2..0x46029fd6`. The existing exact LK handoff map
(`analysis/vendor-artifacts/bl8000/lk-handoff-function-map-20261130.md`,
§“LK-to-BL31 secure entry call contract”) independently records the full
alternate tuple `(fp,0x1add,r8,0)`. These correspond to BL31 inputs:

| Loader branch | SMC x1 | SMC x2 | SMC x3 | SMC x4 | BL31 interpretation |
|---|---:|---:|---:|---:|---|
| first/K64 | `fp` | `r8` | `0` | `1` | `pc=fp`, K64, Linux `x0=r8`, `x1=0`; descriptor zeroes x2/x3 |
| alternate/K32 | `fp` | `0x1add` | `r8` | `0` | `pc=fp`, K32, Linux `r0=0`, `r1=0x1add`, `r2=r8`; r3 zero-initialized |

### Provenance of the kernel entry register `fp`

The saved LK coordinator/loader listings resolve `fp` as a value flow, though
not as a #103 numeric address. Coordinator helper `0x4604b50c` reads shared
boot context field `+0x28`; its caller at `0x4602a434` preserves the return
in `r5` and passes it as loader argument 0 at `0x4602a49c`. Loader candidate
`0x460285b4` copies incoming `r0` into `fp` at `0x460285e2`, then passes that
register as SMC x1. The vendor_boot context setter `FUN_4604b2b4` stores its
input field `+0x10` into context `+0x28`; the setter's exact branch/state and
the #103 input structure contents remain unproven. Thus the static producer
chain is `boot input +0x10 → context +0x28 → coordinator r5 → loader fp → SMC
x1 → BL31 kernel PC`. A prior nearby helper, `0x4604b544`, returns an address
derived from context `+0x40` and `+0x1c`; it is used for later image/preparation
work and is **not** the kernel entry producer.

The ordinary 2026-11-30 stock LK capture logs `jump to K64 0x40080000`, which
is consistent with that factory route, but it does not supply the numeric
entry for attempt #103. The exact flashed #103 image is identified by its
recorded SHA-256 but its bytes were not retained, and the later rebuilt image
has a different hash. Preserve `fp`'s source provenance while leaving its
#103 value unresolved. Source listings and offsets are indexed in
`analysis/vendor-artifacts/bl8000/lk-handoff-function-map-20261130.md` under
the correction distinguishing `0x4604b50c` from `0x4604b544`.

The LK path then calls `0x46038128` for state/log handling and loops to
`0x46029f5e`; the `0x46029f66` branch invokes the IRQ/timer helper and programs
a 30-second WDT length/reload. Exact secure-world context construction and
the K64/K32 entry-register contracts are covered in the cited BL31 review.
Still unresolved for #103 are the final numeric `fp`/`r8` values and FDT
bytes, whether the guarded vendor_boot/AVB candidate route supplied them, and
the ordinal iteration/timing of the final LK watchdog refresh. The retained
pstore's bootopt resolves the K64 selector; it does not capture these
arguments or prove that particular candidate producer. The control-flow
relation between the successful K64 transfer and its preceding final reload
is resolved in the superseding section below.

## Next evidence needed

1. Recover the exact origin/meaning of state returned by
   `FUN_46025990` and all branches into `0x46029fd8/0x46029ff8`.
2. Resolve the coordinator state and guarded input path that feed context
   `+0x28/+0x3c`, then continue the value/lifetime audit for kernel and DTB;
   cross-check ordinary stock addresses without attributing them to #103.
3. Locate the actual non-returning AArch64 entry transfer, if present in this
   LK core, and prove the final register setup from its own instructions.
4. Preserve the runtime boundary: #103 retained evidence proves Linux reached
   PID 1/ACM, but the corresponding LK state and final handoff registers were
   not captured.

No source code, Ghidra project, device state, or boot image was modified.

## Correction: #103 selects the K64 SMC arm through the parsed bootopt — 2026-12-05

The earlier “Caller-specific facts and unresolved values” list left the
selected loader branch open. The selector-to-branch dataflow can now be
joined from the existing exact LK listings and #103 pstore:

1. Loader prologue `0x460285bc..0x460285f2` forms the static global-data base
   `0x461595dc`. Its literal at `0x460291dc` is `0x494`, so the loader reads
   the pointer slot at `0x46159a70`, stores the resulting pointer in its
   frame `[sp+0x1c]`, and dereferences the pointed-to 32-bit mode word.
2. Exact vendor_boot context setter `FUN_4604b2b4` calls
   `FUN_4604bfe8(param+0x1c)`. That parser writes 1 through the same pointer
   slot `0x46159a70` when the selected `bootopt=` token is `64`, and writes 0
   for `32`. Its byte-exact parser and caller evidence are indexed in
   `lk-handoff-function-map-20261130.md` (entries `0x4b2b4` and `0x4bfe8`)
   and `lk-boot-context-setter-thumb-20261201.s`.
3. In the exact loader loop, `0x46029fd2..0x46029fd8` reloads the selector
   through `[sp+0x1c]`; zero branches to `0x46029ff8`, which calls the SMC
   wrapper with the K32 tuple. Nonzero falls through to `0x46029fda..e0`,
   which calls it with `(r0=fp,r1=r8,r2=0,r3=1)`, the K64 tuple already
   resolved against BL31.
4. The retained #103 kernel command line in
   `diagnostics/pstore-after-independent-boot.txt:43` contains
   `bootopt=64S3,32N2,64N2`. The parser's selector offset `+0x12` is the
   third token `64`, selecting mode 1. The #103 pstore also identifies the
   executed kernel as the AArch64 candidate (`Linux version ... #103`, line
   12; `Machine model: MT6877`, line 13). The observed command line plus the
   exact parser/branch dataflow therefore resolves #103 to the K64 SMC arm.

This is a static-and-runtime-dataflow join, not a saved CPU-register capture.
It closes the former uncertainty about whether #103 selected K32 or K64.
The numeric kernel PC `fp`, FDT pointer `r8`, final FDT bytes, and exact
watchdog refresh-to-driver timing remain unobserved for #103. The saved
linker/raw coordinate table and binaries are unchanged; no build, boot, test,
device operation, or flash was performed.

## Architecture diagnostic at the pre-refresh convergence (2026-12-05)

A separate exact-image listing,
`early-boot/lk-bootopt-arch-log-branch-20261205.s`, resolves the selector
comparison immediately before the LK WDT refresh. The pointer saved by the
loader prologue at `[sp+0x1c]` is the same parsed bootopt selector used by the
SMC branch. If its word is zero, LK supplies `"32Bit"` to the format string
`"lk finished --> jump to linux kernel %s\n\n"` at logger `0x46037fd8`; if
nonzero it supplies `"64Bit"`. Both paths converge at `0x46029f66`, which
runs the IRQ/MMIO helper, sets WDT length 30, and reloads WDT. Thus the log
label and K32/K64 SMC split are controlled by the same parsed word. The #103
pstore `bootopt=64S3,32N2,64N2`, together with the exact parser selection of
the third token, means the K64 label/SMC arm is selected for #103. This is a
selector/dataflow conclusion, not proof that this exact loop iteration ran
or a measurement of its final refresh timing. It does not resolve the
meaning of LK INTID 316 or MMIO `0x10017078`; see the GIC numbering correction
above. No build, test, boot, device operation, or flash was performed.

## Watchdog reload on the successful #103 K64 handoff path — 2026-12-05

The selector and loop listings together narrow the last-refresh question.
Every traversal through the loader/state loop's architecture-log convergence
at `0x46029f66` invokes `FUN_460598d8`, `FUN_4605a018(30)`, then
`FUN_4605a034()` before the selector test and SMC call. The exact helper bodies
write the 30-second WDT length and reload key `0x1971`; see
`early-boot/lk-final-wdt-refresh-to-sip-thumb-20261201.s` and
`early-boot/lk-finished-log-state-loop-thumb-20261201.s`.

The #103 `bootopt`/parser join establishes the K64 selector for the run, and
the retained pstore establishes that Linux was entered. The successful K64
handoff uses SMC `0x82000115`; the exact shipped BL31 dispatch prepares the
non-secure Linux context and reaches its normal EL3 restore/`eret` path
(`tee-sip-handoff-review-20261201.md`). Therefore, conditional on the saved LK
loader candidate being the executed route, the last LK WDT reload belongs to
the loop traversal whose K64 SMC successfully transfers to Linux. An SMC
return that resumed LK would instead return to the loop/log continuation and
perform another traversal/reload before a later successful transfer.

This resolves the control-flow relation, not the ordinal iteration, timestamp,
elapsed time from final reload to Linux entry, or hardware reset cause. The
LK candidate routine is still inferred from bounded code with no owning
Ghidra procedure; the #103 runtime lacks register trace/LK logs (`lk log size
0x0`), and the SMC's exact runtime arguments were not captured. The ~28.92 s
heartbeat cutoff remains strong WDT-consistent evidence when paired with the
watchdog-off #103 config and watchdog-on #104 control, not direct reset-cause
proof. No source/build/test/device/boot/flash action was performed.
