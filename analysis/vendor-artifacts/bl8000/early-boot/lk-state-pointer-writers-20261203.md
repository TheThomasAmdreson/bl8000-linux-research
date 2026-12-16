# LK boot-state pointer: coordinator reads and writers

Date: 2026-12-03  
Artifact: `analysis/lk-a-core.bin`, SHA-256 `be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`  
Mapping: raw ARM:LE:32:v7, file offset 0 mapped at `0x46000000`; observed code is Thumb.

## Findings

The state coordinator at `0x4602a3bc` obtains an indirect pointer through the LK-relative slot `0x46159afc`, reads the first 32-bit word from the pointed object, compares it with `9`, then dispatches through a Thumb branch table (`tbb`). The slot bytes in the LK core are `d4 c5 35 48`, i.e. little-endian runtime pointer value `0x4835c5d4`. The target lies in the LK runtime zero-fill/BSS interval `[0x48359cb8,0x4848db1c)` and is therefore LK-owned mutable state, not memory outside the firmware's ownership. The source-level type/name is not recovered. BSS clear initializes it to zero; writers change it before/through boot. Its live value in #103 is unknown.

The `tbb` table starts at `0x4602a3dc`. Its ten bytes map the in-range states as follows: `0→0x4602a500`, `1→0x4602a500`, `2→0x4602a4aa`, `3→0x4602a500`, `4→0x4602a3e6`, `5→0x4602a500`, `6→0x4602a3e6`, `7→0x4602a500`, `8→0x4602a500`, `9→0x4602a500`. Values above 9 branch to `0x4602a434` before the table. The raw table bytes are `92 92 67 92 05 92 05 92 92 92`; targets are `table_base + 2*entry`. States 4 and 6 therefore share the candidate K64/prepare path at `0x4602a3e6`; state 2 has its own path; states 0/1/3/5/7/8/9 share the other path. This is dispatch structure, not proof that any path executed in #103.

### Confirmed writer: accepted-state setter

`FUN_460260a4` (`0x460260a4..0x460260fa`, REA assembly evidence `ev_d3bfdae8da5418db85c5186233224ce1b8a94c337e6a0963185f3b978ed24939`) reads a mode from a separate input record and copies accepted values to the coordinator state:

1. Its PC-relative base is `0x461595dc`; adding literal `0x520` addresses slot `0x46159afc`.
2. It loads a separate input-record pointer through base-relative offset `0x254` (the corresponding slot is at `0x46159830`; this is not coordinator slot `0x46159afc`).
3. In that input record, it zero-extends byte `+4`, then stores the resulting 32-bit value back to input-record `+4` (`ldrb` followed by `str`). This normalization happens before checking the record signature.
4. It validates input-record word `+0` against the magic constant `0x504c504c` (conventionally called `PLPL`; its little-endian in-memory bytes are `4c 50 4c 50`), then accepts only mode values `{1,2,4,5,6,7,99}`.
5. On an accepted mode it loads the coordinator-state pointer through slot `0x46159afc` and stores the mode at coordinator-state `+0`; otherwise it returns 0 without updating coordinator state. Success returns 1.

Thus coordinator state `*(u32 *)0x4835c5d4` is written only after the separate PLPL input record passes its signature and accepted-mode checks. Preserve the input-record normalization-before-signature ordering in any reconstruction; do not model the state BSS object as containing the PLPL signature or mode byte.

### Other exact writes through the same slot

- `FUN_46022798` (`0x46022798..0x46022811`, evidence `ev_bc423f57e4fe902fb7f839c7d3532652d09c0c97d24f5aebf82f28284e728b4b`) has a success/error branch at `0x460227e0..0x460227e8` that resolves the same `0x46159afc` slot and stores `0` to the pointed object's first word. The function returns a boolean-like result. Its broader role and runtime caller path remain unidentified.
- `FUN_46005bbc` (`0x46005bbc..0x46005e07`, evidence `ev_1376a1ee1b5f5815288215a178d6ce1c27ca4e714876e8db957d5d0afa185375`) reaches an exact store through the same base-relative slot at `0x46005cdc..0x46005cde`: it stores state value `2` to the pointed object's first word. Other branches store `1` to a separate pointer loaded at base offset `0x4a8`; do not conflate that adjacent state object with the `+0x520` slot.

## Resolved callers and transition context

- `FUN_460045a8` (`0x460045a8..0x4600478f`, assembly evidence `ev_c53e83a5c09be90abead78651d6b31ee4b187f56cceb951bb7db4a91625c9428`) is the direct caller of both `FUN_460260a4` and `FUN_46005bbc`. It is itself called at `0x46003a4e` from the larger boot/app initialization procedure `FUN_46003800`. Its body has state-conditioned branches that write `99`, `2`, or `4` to the same state object; it waits/polls device status in other branches. This connects several state writes to the LK boot/app initialization code, but does not prove the function completed or which branch ran in #103.
- `FUN_46022834` (`0x46022834..0x4602289d`, assembly evidence `ev_4729406e2b5dbf500a093b52676b67160c437072b70138aff5724128e4f7288a`) calls reset helper `FUN_46022798`. After the helper succeeds and `FUN_4601de58` returns 1, it writes state `8` if its saved `r6` condition is nonzero; the alternate path writes the helper result (zero) through the same `0x46159afc` slot. Its caller is `FUN_46004728` inside `FUN_460045a8`, tying this reset/transition helper into the same state manager.
- Caller edges are complete for resolved direct call references only. They do not include unresolved indirect calls and cannot establish runtime execution.

## `PLPL` input-record producer and selector handoff

`FUN_46003188` (`0x46003188..0x46003594`, assembly evidence `ev_39b18b7b46c0ecd0ed33c1610b803a629e24221b6429bef8fd6c15be3b61fb18`) is an early initializer called from `FUN_460036ac` at `0x460036b2`; that wrapper is called from `FUN_46024d78` at `0x46024d90`, which in turn is called by bootstrap `FUN_46026840`. This places it in the startup chain, before the later platform selector.

This routine is now directly connected to the setter's input record; the previous unresolved-alias note was based on an arithmetic error and is superseded here.

The exact base calculation is `0x460031a0 + literal 0x0015643c = 0x461595dc` (not `0x46187bdc`). This is the same PC-relative base used by `FUN_460260a4`. Its fields resolve as:

| Base offset | Exact address | Stored pointer/value | Role established by instructions |
|---|---:|---:|---|
| `+0x130` | `0x4615970c` | `0x48476da8` | PLPL output record buffer |
| `+0x254` | `0x46159830` | `0x4847c7ec` | Pointer cell used by both parser and setter |
| `+0x3d0` | `0x461599ac` | `0x48200020` | Pointer-to-input boot-tag source |
| `+0x520` | `0x46159afc` | `0x4835c5d4` | Coordinator state pointer slot |

At `0x460031a2`, the parser loads the `+0x254` slot, obtaining `r7=0x4847c7ec`. At `0x460031a6`, it loads the `+0x130` value, `r1=0x48476da8`; at `0x460031ae`, `str r1,[r7]` therefore writes `0x48476da8` into `*(u32 *)0x4847c7ec`. The setter follows the same `+0x254` slot at `0x460260ae`, gets `r6=0x4847c7ec`, then reads `r3=[r6]=0x48476da8` at `0x460260b2`. It reads the mode byte from this output record at `+4`, checks magic `0x504c504c` at `+0`, and (if accepted) writes that mode into the separate coordinator state object at `0x4835c5d4`. This proves the producer→record-cell→setter pointer identity statically; it does not require a runtime BSS dump.

The parser takes its source pointer through base offset `+0x3d0` / slot `0x461599ac` (`0x48200020`), dereferences it to the incoming tag block, and either copies a matching `0x5a40` PLPL block or builds the output record by parsing tags. The resulting object at `0x48476da8` has at least `+0x0 = magic 0x504c504c` and `+0x4 = selector-mode word`; that second field is at runtime address `0x48476dac`. In its exact pseudocode the tag ID `0x88610002` (signed switch label `-0x779efffe`) copies the tag payload word into output word `+4`; this is the precise source of the selector mode field on the parsed-tag branch. The parser is called in bootstrap before platform init calls the selector. The PLPL magic is the integer `0x504c504c` (little-endian memory bytes `4c 50 4c 50`).

### Earliest-entry argument → ATAG pointer (static path; stock runtime correlation)

The exact-core entry body beginning `FUN_46000024` stores its incoming `r4` through the literal pointer at `0x46000070` before relocating the image. That literal is `0x48200020`, so the early boot argument is written to runtime cell `*(u32 *)0x48200020`. Later, `FUN_46003188` loads the same cell through slot `0x461599ac` and treats the resulting value as the source tag-block pointer. This closes the static argument-to-parser chain and supersedes the older statement that the parser's ABI data source was wholly unknown. The incoming-register role is established by use, but its upstream caller/firmware ABI is not recovered from LK code.

The ordinary stock LK log independently records `boot to LK by ATAG reason=4 addr=0x49000000`, an allocated `pl-boottag` range at `0x49000000` of size `0x100000`, and `[PLFM] boot_tag size = 0x5DA4` in that same capture (`diagnostics/alpine-stock-20261125/lk.log:783-820`; corroborated by `diagnostics/acm-after-usb121-recovery-20261129/lk.log:783-820`). These values are consistent with the entry argument being `0x49000000` and the parser walking the `0x5DA4`-byte tag block. The LK log does not print `r4` or a memory dump of `0x48200020`, so the numeric argument-to-cell value is a strong same-run correlation, not a directly recorded register value. This ordinary stock runtime observation must not be attributed to #103; #103 has no retained LK log and its source pointer/tag contents remain unknown.

The parser bytes `0x3188..0x3597` in `analysis/lk-a-core.bin` are byte-identical to the same range in `tinysys/lk-payload-arm32-20261128.bin`; slice SHA-256 `91a0e9fea49049cf6b40945db0d1953bd0b00572410ab62488def9f4ca7b2e9a`. This lets the saved decompiler output for the payload be used as a same-code cross-check, while the exact shipped LK core bytes and current-core assembly remain primary evidence. The bounded exact-core Thumb listing is `early-boot/lk-plpl-atag-producer-stock-disassembly-20261203.s`, SHA-256 `c27ce8d42aa5e54b56b1058bfa9111da8811df7cf069379f3c4dcb0864707f66`. The earlier producer-alias uncertainty is closed. What remains open is which input tag/value was present in experiment #103 and which selector state branch consequently executed.

Evidence: exact-core producer assembly `ev_39b18b7b46c0ecd0ed33c1610b803a629e24221b6429bef8fd6c15be3b61fb18`; current-core slot refs `ev_f0e48ffd1adcdef6588886ab181a4d2203944fc98e9e75f820ac6b715b0b9767`; exact setter load `ev_6abb9b09901bae43dd536d97f023ce132fd72ef4b2528eac84856f5508ed2ad0`; producer caller edge `ev_58e026c7fcb5b7cb7a26cbc8f0b76d4dc28857781d3736bf824247a37b4697f4`; wrapper assembly `ev_1375cf69560425b1006ef5bff5ffc790e106ed7ae3c85dd06c0e4c53337d0592`; bootstrap caller assembly `ev_6ce03bf8364259c9027d2dc57c377a8a1b134344fa40448aaefecdc9d40de8f5`; exact-byte-matched payload decompilation `analysis/vendor-artifacts/bl8000/tinysys/lk-linux-handoff-focused-20261128.json`, entry procedure `0x3188`, evidence `ev_6ae03ea3fd3c59782d6b166cc2454e744a7d0d11b532603d2d9defa19075f6fd`.

### Exact reads and consumers

- Coordinator `0x4602a3bc`: reads `*(u32 *)0x4835c5d4` and dispatches by that value; coordinator listing remains `early-boot/lk-boot-state-coordinator-thumb-20261201.s`.
- `FUN_46003674` (`ev_2f2e4db9554b8fd9347997b84055cda480a196d258308fbbc12607d6a9ee43e`) reads the first word and calls `0x46037ce4` on the object for states `1` and `99`.
- `FUN_46003788` (`ev_d2afc0458fa7c1aa0942c072ac4e6ba6ab89f13824b852b8119426aab17ac1cd`) reads it, handles states `8` and `9`, and calls `0x4601de58`; the later branch can invoke `0x46037fd8` and return `-1`.
- `FUN_4600458c` (`ev_e6b4d2f7ac7caeb095c69a44c93eb9d57865f8da32eb188f2fbaafceb62ddc9a`) returns true for states `1`, `4`, and `5`.
- Additional exact slot references were returned by `xrefs(0x46159afc)`, evidence `ev_14b766a56df5cdb7860a538cbe571302e6e8fcf65e2c1ad469c10bad3be9cdea`; references to the external pointer value were returned as `ev_9fb91aa85d4603aeb90a00fd8b644849473193c623875fa643d1fac8274c3219`. Those lists are address projections, not typed references; each use must be disassembled before classifying it as a read or write.

## Reconstruction implications and limits

The selector is a 32-bit LK BSS state word. It is mutable shared state, with transitions driven through the common state manager and its reset/state-8 wrapper. Reconstructed code should preserve the gated setter's separate input-record signature/mode checks, accepted values, and normalization-before-check ordering. Static direct callers are now identified, but the coordinator state for #103, the executed caller branch, and the transition that led to Linux handoff remain unknown. This is analysis of the exact shipped LK core, not runtime tracing. No device operation or flash was performed.

## Runtime correlation boundary

The separate ordinary stock capture has a statically correlated normal-boot selector route that writes coordinator state 0; see `lk-mt-boot-state-gate-review-20261201.md`. Do not transfer that state to #103. #103's retained `console-ramoops-0` identifies kernel `4.19.191-bl8000-usb103-force-vbus #103`, `bootopt=64S3,32N2,64N2`, PID 1 and ACM heartbeats through 28.921430 s (`diagnostics/pstore-after-independent-boot.txt`). This proves a K64-configured Linux kernel booted and ran userspace, but not which LK state-table branch led to it. The separately captured `fastboot-pllk-usb103-after-success.txt` reports `lk log size 0x0`; it is post-run PL/LK storage output and contains no matching LK state, handoff-register or final-jump trace. Existing capture/source report: `diagnostics/usb103-success-20261126.md`.

## REA evidence IDs

- Slot xrefs: `ev_14b766a56df5cdb7860a538cbe571302e6e8fcf65e2c1ad469c10bad3be9cdea`
- External-pointer xrefs: `ev_9fb91aa85d4603aeb90a00fd8b644849473193c623875fa643d1fac8274c3219`
- Writer/setter body: `ev_d3bfdae8da5418db85c5186233224ce1b8a94c337e6a0963185f3b978ed24939`
- Reset writer body: `ev_bc423f57e4fe902fb7f839c7d3532652d09c0c97d24f5aebf82f28284e728b4b`
- State-2 writer body: `ev_1376a1ee1b5f5815288215a178d6ce1c27ca4e714876e8db957d5d0afa185375`
- State-manager body: `ev_c53e83a5c09be90abead78651d6b31ee4b187f56cceb951bb7db4a91625c9428`
- Reset/state-8 wrapper: `ev_4729406e2b5dbf500a093b52676b67160c437072b70138aff5724128e4f7288a`
- Caller edges: `ev_7ae355f96247bd09a3d6f33cabaeb94a507d5d66717d080ecdab113290b555b3`, `ev_14dab8f9a8268cc2d7ed5242aee67e049c442f741079ab5693afa7ede53a638e`, `ev_d29173371ae8d7c3594c467ebd252ecbdf7a791d615012b4019e57c62d5638ae`
- Reader bodies: `ev_2f2e4db9554b8fd9347997b84055cda480a196d258308fbbc12607d6a9ee43e`, `ev_d2afc0458fa7c1aa0942c072ac4e6ba6ab89f13824b852b8119426aab17ac1cd`, `ev_e6b4d2f7ac7caeb095c69a44c93eb9d57865f8da32eb188f2fbaafceb62ddc9a`

Raw LK pointer bytes were independently read from the artifact. Address calculations derive from the recorded Thumb PC-relative instructions and literal words; decoded assembly is Ghidra/REA output, not recovered source.
