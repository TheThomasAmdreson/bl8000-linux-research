# LK FDT output slot `0x4835fea4`: writer audit

## Scope and result

This note audits the pointer returned by `FUN_4602dbf0`, the getter used by the FDT merge path. The target is the exact LK core `analysis/lk-a-core.bin` (SHA-256 `be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`), analyzed as ARM by Ghidra 12.1.4.

The getter body is only four Thumb instructions (`0x4602dbf0..0x4602dbf6`): it forms the literal address `0x4615fea4`, loads the word stored there, and returns it. `procedure_references` identifies the sole outgoing reference as a `READ` at `0x4602dbf4`; the only direct Ghidra xref to the slot is likewise this instruction. A raw Thumb caller decode subsequently found the writer missed by Ghidra's ARM-mode analysis; see the setter section below. This is a documented decoder-coverage miss, not evidence that no static writer exists.

The getter has seven resolved direct callers in the saved analysis (`ev_49da31cfab587d27244603a5404c552749552f6732daec137882375167031b9b`): `FUN_460008cc`, `FUN_460201c4`, `FUN_4602028c`, `FUN_46020390`, `FUN_46021794`, `FUN_4602e0dc`, and `FUN_4604f924`. The separately rechecked caller `0x4602beec` invokes it through `FUN_460008cc`; its call sequence performs FDT-oriented setup and property work, but the decompiled caller contains no obvious assignment to this global slot (`ev_c06b7f0bc05867fce4e51be0e1f8ee33096fa8bbd49da123becc50ca2d6327ef`). The caller evidence does not cover unresolved indirect effects inside its callees.

The slot's role is now established more precisely than “output pointer”: in `FUN_4602e0dc`, after copying a valid FDT result to the pointer returned by the getter, code writes `0x800` to `pointer+4`. In this byte-swapped FDT header field, that produces `totalsize=0x80000` (512 KiB). Immediately afterward it passes the same getter result in `r0` to `FUN_4602dc98`; that callee treats `param_1` as an FDT: it accesses the root tree, validates FDT magic/totalsize, and uses it as the base for overlay merge. Exact instructions show getter call at `0x4602e1fa`, followed directly by `BL 0x4602dc98` at `0x4602e1fe`, so the return remains in `r0`. Evidence: raw bytes `ev_0099abebebcf0b8353217330ddfb339927441baf41fa59d3811e1bd8b17fe464`; call decode `ev_17f5f709f82396953822dfd018e0a894ce63a63cee823c92264a954c9121de1a`; callee pseudocode `ev_1acadf297f371fb5d5ac0c49b1aac153d19ffb83f7865435edb4f01eb034797c`. Thus the slot is a shared FDT-base pointer for this path; its static producer and relation to candidate Linux `r8` are established below, while #103 runtime use is unproven.

Forced-Thumb raw listing adds an important route hidden from the Ghidra ARM-mode call graph: parent candidate `0x460611b0` calls preparer `0x46060e88` at `0x46061388` only after the preceding routine returns zero, the flag test `r9 & 1` is clear, and `r4 == 0` (`0x46061378..0x46061386`). It passes `r0=r5` and `r1=[sp+0x20]`, the local receiving AVB slot-verify output. The preparer calls merge `FUN_4602e0dc` at `0x46060f04` and then calls the getter at `0x46060f8c` and `0x460610ea`. This establishes a guarded static consumer route from the coordinator-connected AVB/DTB candidate to the output slot, but still shows reads only; it does not establish that the route executes on the stock boot. Listing: `early-boot/lk-prepare-kernel-dtb-hidden-thumb-path-20261130.s`; partition loop/parser sequence also recorded in `lk-vendorboot-parser-reachability-20261201.s`.

## Evidence

- Getter instructions: `ev_49b93502b4b8f185f2737fdb7b3e758e98ec921af3eecdb651fe1132898f69db`.
- Typed outgoing references: `ev_2968fd18a9a58ef228a1dd6897ec97345dc16293e2e25d5021dc298b6c795f62` (the literal-pool read and slot read are both `READ`, not `WRITE`).
- Slot xref query: `ev_dfadd390dbdb5cb9a3af1d37096788420698af285f25781328f38f5c181ed776`; it resolves the literal address `0x4615fea4` only from getter instruction `0x4602dbf4`.
- Querying runtime alias `0x4835fea4` returned no reference because the Ghidra image uses static address `0x4615fea4`; runtime address is the established load-bias mapping.
- `FUN_4602e0dc` direct callers query returned none in the saved Ghidra analysis, and `FUN_4604cb5c` likewise returned none. These are coverage observations only; known Thumb BLs can be missed by the ARM-mode call graph and the raw scan/source mapping must be checked before interpreting an empty result.
- Forced-Thumb consumer calls: `0x46060e88 → FUN_4602e0dc` at `0x46060f04`; `0x46060e88 → FUN_4602dbf0` at `0x46060f8c` and `0x460610ea`; see the listing above.

### Whole-core direct Thumb-BL cross-check

A halfword-aligned scan of the complete 1,416,376-byte core decoded Thumb-2 `BL` displacement fields and selected instructions targeting `0x4602dbf0`. The 13 matches are:

| Callsite | Byte sequence | Containing code |
|---|---|---|
| `0x46000a94` | `2d f0 ac f8` | `FUN_460008cc` |
| `0x460201ce` | `0d f0 0f fd` | `FUN_460201c4` |
| `0x46020296` | `0d f0 ab fc` | `FUN_4602028c` |
| `0x4602039a` | `0d f0 29 fc` | `FUN_46020390` |
| `0x460217a2` | `0c f0 25 fa` | `FUN_46021794` |
| `0x460218ca` | `0c f0 91 f9` | `FUN_46021794` |
| `0x460219d0` | `0c f0 0e f9` | `FUN_46021794` |
| `0x460240bc` | `09 f0 98 fd` | `FUN_4604f924` |
| `0x4602e1fa` | `ff f7 f9 fc` | `FUN_4602e0dc` |
| `0x4602e210` | `ff f7 ee fc` | `FUN_4602e0dc` |
| `0x4602e21c` | `ff f7 e8 fc` | `FUN_4602e0dc` |
| `0x46060f8c` | `f7 cc fe 30` | unowned Thumb candidate `0x46060e88` |
| `0x460610ea` | `f7 cc fd 81` | unowned Thumb candidate `0x46060e88` |

The first eleven sites are independently decoded as direct calls by Ghidra `inspect_native_instruction` (Evidence IDs in table order: `ev_6ee3eb830130169b22da888b247446d4188f4ed1f774e679fdb147db38547d44`, `ev_79c516dfddf0f028a9c219a7010a95bacf33afcf8aa4022487823a3b684cf22f`, `ev_73eab3f2a465bb36da57f71bf49f154ba6e185e3267be5229cd0ea30e1edfd1c`, `ev_bccd80569c3f44d15760c30000ef24b54d202b03061e1696cf2b8b27d909bea7`, `ev_147e2b2e27f820d2b26eae8268680cf98f98cb53230a3b8421408dad40f9023e`, `ev_61e2af03d692e99bf50ef01e742bfbc9d650f946815e3d8562ceda1ce5002df9`, `ev_0fd8c9bf47aac2b9ad80d64ccfb8259a6e02f00a19f68f2a7c62002c05d33330`, `ev_0899d36b6be4b6259b370b63c1dcccc3d8513bd20e0a727e8f57227b8567ed08`, `ev_7e7087dca32d73e4e4196c7fcfff2e861b4117a33a634e6f00e185b6b3853e05`, `ev_95bfc1ba9c139a56d862b7e88011829a5304696862d069a9d0b62e96220f545a`, `ev_ffddf976f881afbb9c07660cd117a08d5a6480458188f15dae5a0b9e53218249`). The last two are independently visible as `BL` in the forced-Thumb preparer listing cited above; Ghidra labels those addresses undecodable because its program context is ARM there. This reconciliation explains the difference between seven resolved Ghidra caller functions and eight actual static code containers. The raw instruction scan is a direct-call census only; the writer is covered separately below and none of this proves runtime reachability.

## Current conclusion and next static checks

The slot is in startup-cleared BSS and begins at zero. Its use as an FDT base, with a 512 KiB totalsize/capacity field, is established for `FUN_4602e0dc → FUN_4602dc98`. The writer is in the Thumb vendor_boot parser body entered at `0x4604b6fc`: its direct call at `0x4604b802` targets setter `0x4602dbe4`. The setter computes PC-relative global `0x4615fea4` and stores input `r0` there. At the callsite, `r0` is loaded from local layout/reservation record `+0x20` after `FUN_4602804c` returns. The record is prepared from context `+0x3c` when nonzero, or fallback `0x7ff80000`; `FUN_4602804c` validates the layout and checks the `dtb_kernel_addr_mb` reservation result equals expected `+0x20` (it does not return a replacement pointer). The same local value is copied into shared boot context `+0x3c`; existing LK→Linux analysis identifies that field as candidate K64 `r8`. The parser directly calls `FUN_4604b2b4` at `0x4604b9a4` and `0x4604b9d8` in two alternative paths; that helper copies its input structure's `+0x81c` field to context `+0x3c`. The parser is statically called by coordinator-connected AVB/DTB candidate `0x46060e88` at `0x46060f00`, then calls `FUN_4602e0dc` at `0x46060f04`, which consumes the getter slot. This gives a static candidate route from coordinator → parser/context setter → output-slot setter → merge consumer. The candidate route is conditional; exact guard/state selection in #103, numeric runtime address, and whether this getter buffer is the final merged FDT passed to Linux remain unproven.

### Thumb setter `FUN_4602dbe4` (Ghidra-unowned)

Callsite `0x4604b802` has direct target `0x4602dbe4` (the `BL` bytes are in `lk-boot-context-setter-calls-thumb-20261201.s`). Ghidra ARM-mode reports the target undecodable and has no containing procedure/xrefs, so decode the supplied bytes in Thumb state. At target: `ldr r3,[pc,#4]` loads literal `0x001322ba`; `add r3,pc` at `0x4602dbe6` forms `0x4615fea4`; `str r0,[r3]` writes the pointer slot; `bx lr` returns. Getter `FUN_4602dbf0` reads precisely this global, making this the missing setter. The bounded bytes are REA `read_bytes(0x4602dbe0,64)`, `bytes_hex=72fd0600014b7b4418607047ba221300014b7b4418687047ae2213001b4b10b57b441b6813b11a48784410bd1948784426f07afd08b318481022184978447944`; setter instructions are the 8-byte slice at `0x4602dbe4` (`014b7b4418607047`). The preceding halfword at `0x4602dbe2` belongs to the preceding code/data boundary and is not part of the setter.

In parser body entered at `0x4604b6fc`, `FUN_4602804c` receives `r0=sp+36` at `0x4604b7ee`, the local layout/reservation record. At `0x4604b7f2`, `r3=[r4+0x20]`; at `0x4604b7fa`, `r0=r3`; after storing it to context `+0x3c` at `0x4604b7fc`, the parser invokes the slot setter at `0x4604b802`. Earlier instructions construct record `+0x20` from context `+0x3c` when nonzero, otherwise default it to `0x7ff80000`. The helper checks the corresponding `dtb_kernel_addr_mb` reservation against that expected address; this is an equality/validation relation, not an output-pointer assignment. The parser's two earlier direct calls to `FUN_4604b2b4` (`0x4604b9a4`, `0x4604b9d8`) supply an input structure whose `+0x81c` field becomes context `+0x3c`. Exact bounded caller listing: `lk-boot-context-setter-calls-thumb-20261201.s`. This establishes the static candidate pointer-value lineage; the coordinator branch is conditional and attempt #103 execution remains unproven.

The direct caller census is complete for the getter: 13 direct Thumb `BL` sites in eight code containers. The prior unresolved writer is closed by `FUN_4602dbe4`; broad computed writes are no longer needed to explain this slot's initialization. A later exact candidate chain links this slot's buffer through `FUN_4602e0dc` merge, coordinator context `+0x3c`/`r8`, loader mblock updater, and K64 SMC→Linux x0. Remaining checks are route/guard/state attribution for normal stock boot and attempt #103, plus #103 numeric pointer/bytes and full reservation inventory; no runtime result is claimed from the static chain.

## Correction: raw Thumb setter closes the static producer chain

Forced Thumb interpretation of the exact bytes at `0x4602dbe4` gives `ldr r3,[pc,#4]; add r3,pc; str r0,[r3]; bx lr`. The literal `0x001322ba` plus Thumb PC value at the ADD resolves to LK static global `0x4615fea4`, exactly the global read by the getter. Ghidra ARM-mode had returned `undecodable`, `not in procedure`, and no xrefs for this address; those negatives were mode-limited. Exact 8-byte REA read Evidence `ev_4ce99f4382629d68f1f0bc008a57efd8669612ea655a7d599069dbd4776127ad`, bytes `014b7b4418607047`. Wider context read at `0x4602dbe0` (64 bytes) was `72fd0600014b7b4418607047ba221300014b7b4418687047ae2213001b4b10b57b441b6813b11a48784410bd1948784426f07afd08b318481022184978447944`.

The raw Thumb parser has `r0=r3` at `0x4604b7fa`, where `r3=[r4+0x20]` after `FUN_4602804c` validates the local layout record. The same expected workspace address is stored to shared context `+0x3c` at `0x4604b7fc`, and the setter call follows at `0x4604b802`. Existing handoff reconstruction maps this context field to candidate K64 `r8`. `FUN_4602804c` separately obtains the `dtb_kernel_addr_mb` reserve result and checks it against `+0x20`; successful completion therefore establishes the expected address equals the reserve result. The candidate caller immediately invokes `FUN_4602e0dc`, which merges into getter-slot destination; the coordinator later reads the same context `+0x3c` as r8, and the loader's in-place mblock updater receives that r8 before SMC handoff. Static pointer identity is therefore established through the final Linux x0 on this candidate route. Runtime #103 branch execution, numeric address/bytes, and complete reservation values remain open.

### Setter-path reachability status

The two raw Thumb direct calls previously misclassified as self-reentries are in the vendor_boot parser body, not inside `FUN_4604b2b4`: `0x4604b9a4` passes `r0=r6`, and `0x4604b9d8` passes `r0=r5`. The parser's `TBH` at `0x4604b748` indexes a five-entry table using `r3=[r4+0x28]`; values 3 and 4 branch to `0x4604b98c` and `0x4604b9c0`, respectively. These are the two paths that call `FUN_4604b2b4`, passing `r6` for state 3 and `r5` for state 4. TBH/table Evidence `ev_f3f91a5d3d06c8bf1c76f78cfb431d7df2b0d483e108474d733be44e369fafed`; call bytes are REA Evidence `ev_38bbe403d29483580c809c55339a5f8e60d2c4397689609094b7dd41da2a64a9` and `ev_79df7ac67e72bdfcc8357a5979988415fe329621eecc6ee05c1c533437470939`. Both call the context-field setter `FUN_4604b2b4`; its success return then leads through parser cleanup/back-edge to layout validation and output-slot setter. The slot setter call bytes at `0x4604b802` are `ev_e7f2c4c098faece8c3297a8186bce1311011651025dba89c2c90852b184aa16a`. Parser entry `0x4604b6fc` is directly called from coordinator-connected candidate `0x46060e88` at `0x46060f00` (call bytes Evidence `ev_9afabbf3bc2eb1be61a3dfa2397e557db8847d8c63744f3bed45da2fd79b589f`), followed by merge `FUN_4602e0dc` at `0x46060f04`. This statically connects the candidate route. The #103 coordinator state, whether the AVB/DTB guard and parser states 3/4 occur, and exact final pointer after merge/fixups remain unknown. Ghidra's absence of callers for `FUN_4604b2b4` is a mode/call-graph coverage miss; raw instruction evidence supersedes that negative.

## Static candidate chain through Linux x0

The previously separate references now connect into one candidate control/data-flow path:

1. Coordinator candidate `0x4602a3bc` calls parent `0x460611b0` at `0x4602a402` in one TBB arm (`lk-boot-state-coordinator-thumb-20261201.s`). The parent conditionally calls AVB/boot-image preparer `0x46060e88`; its vendor_boot parser call is `0x46060f00`, followed by FDT merge/prepare call `FUN_4602e0dc` at `0x46060f04` (`lk-prepare-kernel-dtb-hidden-thumb-path-20261130.s`, `lk-vendorboot-parser-reachability-20261201.s`).
2. Parser state cases 3/4 call `FUN_4604b2b4`, which writes input `+0x81c` to shared context `+0x3c`. The parser then validates workspace record `+0x20`, stores that same pointer to context `+0x3c`, and calls raw setter `0x4602dbe4`, storing it in getter global `0x4615fea4`/runtime `0x4835fea4`.
3. `FUN_4602e0dc` obtains this getter destination and copies/merges the prepared FDT into it. The coordinator resumes after the parent call, calls `FUN_4604be38` at `0x4602a43a`, and receives context `+0x3c` in `r8`. It passes that `r8` through wrapper `0x4602a2e8` to loader candidate `0x460285b4` (`0x4602a496..0x4602a49e`).
4. Loader candidate calls `FUN_4603e920(r8)` at `0x460299f8`, which updates reserved-memory/mblock properties in place, and later passes the same saved `r8` as SMC x2. Exact BL31 handler exposes x2 as Linux x0.

This establishes static buffer identity from merge destination through mblock fixup to Linux x0 on that candidate route, assuming the guarded route returns successfully and no unobserved state changes intervene. It does **not** show that the route/AVB guard ran in normal stock boot or attempt #103, nor establish #103's numeric address, exact bytes, parser state, partition record contents, or final reservation map. Coordinator, parser, mblock and handoff instruction sources: `lk-boot-state-coordinator-thumb-20261201.s`, `lk-vendorboot-parser-reachability-20261201.s`, `lk-image-preparer-mblock-fdt-call-thumb-20261201.s`, `lk-smc-boot-candidate-thumb-20261201.s`, and `tee-sip-vector-return-20261201.s`.

## Indirect dispatch to `FUN_4602beec`

The separate setup function `FUN_4602beec` has no direct `BL` caller in a full-core Thumb-2 scan. It is nevertheless statically dispatched from bootstrap thread setup: the unique runtime Thumb pointer `0x4822beed` is stored at LK static address `0x46159b0c` (bytes `ed be 22 48`, Evidence `ev_cd57f9e9f247572775e2b897fb790129bd7f2817992d8c9d63c773ce8d04204f`); Ghidra's only exact xref to that slot is the load at `0x460268f4` (`ev_6ada1ea3614776a0fbc870627b20f2f13968cac5a791177699a4ea5bce50c66b`). The surrounding bootstrap listing shows `ldr r1,[r6,r1]` at that address, then passes the loaded entry to `FUN_46026fc8` at `0x460268fa`. The arguments at the call are: name pointer in `r0`, callback `0x4822beed` in `r1`, argument `0` in `r2`, priority/value `0x11` in `r3`, and stack-size argument `0x2000` on stack. The name pointer resolves to `"iothread"` (read_bytes Evidence `ev_c6dc54c3f07ca002694a3083560c80ff3b1adca14658e8dbf6ce13568e1f4629`). `FUN_46026fc8` allocates and initializes a thread record, stores callback/argument/priority/stack-size fields, and calls its scheduler helper; pseudocode Evidence `ev_fb1f14f5d81bbd17b616a9ec45631a13e5e50e78f423716dbe5379eae0fdf50b`. Bootstrap bytes Evidence `ev_d319058124eb744febf288edcce1270d189005f9e90af665bb1a1d16f2f43599`; bounded disassembly: `early-boot/lk-bootstrap2-thread-creation-thumb-20261201.s`.

This explains the apparent missing direct caller of `FUN_4602beec`: bootstrap supplies it through a callback table as an `iothread` entry. That thread later invokes `FUN_460008cc`, whose FDT property path reads the same global getter. It improves static reachability of that consumer; no observed code in this dispatch writes the FDT slot, and the thread path is not proof of #103 runtime execution.

## `dtb_kernel_addr_mb` reservation is a distinct global

The storage objects remain distinct: `FUN_4602804c` stores the `dtb_kernel_addr_mb` reservation output through global pointer slot `0x4835db58` (and other outputs through `0x4835db3c`/`0x4835db38`), while the getter slot is `0x4835fea4`. Typed Ghidra reference evidence `ev_c2f8733d76408f88aaa50a4b6f980b67a447e604aac2415028423bc139d75f84` and instruction listing `ev_0735aad0e9abf9598cd3ad9091c34838497ae9a85c3344bf357229ba305f44a5` show those separate stores. However, in the `FUN_4604b2b4` Thumb path the expected workspace address in local `+0x20` is passed through the slot setter, and `FUN_4602804c` validates that the reservation output equals that expected address. So static success-path value equality is established without the globals aliasing. The stock log's address `0x47c80000` is corroborating historical evidence only; it is not the numeric value for #103.

No device action, build, flash, reboot, or runtime test was performed.

## Ordinary factory boot path strengthened by same-capture AVB result (2026-12-05)

For the retained 2026-11-30 factory capture, the paired normal-boot selector
messages statically identify coordinator state 0, whose TBB block calls AVB
parent `0x460611b0`. The same log records `avb_ret=0` and successful boot
image loading. Exact parent instructions show that `r9`'s two possible values
both reach `prepare_kernel_dtb` when AVB returns zero: clear-bit path checks
`r4==0`; set-bit path calls `FUN_4605d1d0(0)`, which returns 1 and branches to
the same preparer. This strengthens the ordinary stock route from
coordinator→AVB→DTB preparation to same-capture supported execution. Combined
with the logged `dtb_kernel_addr_mb=0x47c80000`, the parser equality check, and
the static shared-pointer flow through context `+0x3c`/`r8`→BL31→Linux `x0`,
the ordinary-stock FDT pointer is derived as `0x47c80000`.

This remains a static/runtime dataflow derivation, not a CPU register capture
or FDT memory dump. It does not resolve the exact final FDT bytes or attribute
the route/address to attempt #103. Exact truth-table and capture evidence:
`early-boot/stock-image-header-lk-address-crosscheck-20261205.md` and
`early-boot/lk-mt-boot-state-gate-review-20261201.md`.
