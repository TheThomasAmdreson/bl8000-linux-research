# LK boot-item cache and AVB partition loop

Date: 2026-12-01  
Scope: static analysis of the exact saved LK core. No device interaction, build, or flash.

## Result

The `vendor_boot` lookup payload slot is zero in the static image, but the AVB/boot-image code has an explicit get-or-create path that fills it from partition records before entering the vendor-boot parser. Therefore the previous inference “static payload slot is zero, so `get_boot_item_payload("vendor_boot")` must return null” is valid only before runtime population and is superseded for the code path below.

The statically connected candidate sequence is:

```text
coordinator candidate
  → AVB/boot-image parent (conditional call to 0x46060e88)
  → 16-byte partition-record loop
  → FUN_4604c3fc(name, size): allocate/cache payload
  → copy partition bytes into cached payload
  → parser entry 0x4604b6fc (looks up "boot" and "vendor_boot")
  → FUN_4602e0dc (merge/prepare FDT)
```

This is a static call/dataflow chain. The branch state, partition list contents and execution in attempt #103 remain unproved.

## Static boot-item records

`FUN_4604c2f4` computes the group table at static LK address `0x46158af8` (runtime address `0x48358af8` under the observed LK relocation). It compares each key/alias slot using a 12-byte string comparison, stopping at a null alias, and returns the matched group base.

The saved 56 bytes contain two 28-byte records:

| Record base | `+0x00` key | `+0x04` alias | `+0x08` alias | `+0x0c` cached payload | `+0x10` cached arg | `+0x14` create callback | `+0x18` release callback |
|---|---|---|---|---|---|---|---|
| `0x46158af8` | `"boot"` (`0x4829ae08`) | `"recovery"` (`0x48273fc4` → static `0x46073fc4`) | null | null | null | Thumb `0x4604c340` | Thumb `0x4604c2f0` |
| `0x46158b14` | `"vendor_boot"` (`0x482a84d0`) | null | null | null | null | Thumb `0x4604c398` | Thumb `0x4604c350` |

The `+0x0c/+0x10` nulls describe the initial bytes in the image; they are mutable cache fields. Evidence: exact table bytes `ev_f5b10cf3b5b94fb0c81882a48f6ea1c7a19af04b62651fbffba65c7f782d7138`, alias string bytes `ev_d81bd5705cb2e7b1c6a41ddba7d01d774997ac5754e8cb3748642a6f9d244617`, lookup instruction listing `early-boot/lk-vendorboot-object-lookup-thumb-20261201.s`.

## Cache helper behavior

Raw Thumb body `0x4604c3fc` implements the cache producer used by the AVB loop:

1. Input ABI: `r0=partition key`, `r1=partition size/constructor argument`.
2. Calls `FUN_4604c2f4(key)` to get the matching record; missing records return null.
3. If `record+0x0c` already contains a payload, calls the record's release callback at `+0x18` with the old payload and cached argument at `+0x10`.
4. Calls the create callback at `+0x14` as `(size, key)`.
5. Stores the result at `record+0x0c`, stores the argument at `record+0x10`, and returns the result.

`FUN_4604c4d0(key)` is the corresponding accessor: it calls the same lookup and returns `record+0x0c`, or null if the key has no record.

Observed create-callback bodies differ by record. `0x4604c340` rejects sizes above `0x08000000` and otherwise calls `0x460050c8`; `0x4604c398` prepares a call to `FUN_4603f41c` with the supplied size and fixed range arguments, logging/returning zero on its failure path. The vendor_boot callback mblock request and release-range behavior are now documented below; exact allocation results and callback timing on #103 remain open. Instruction evidence: cache helper `ev_34880c7932e78fbe20bc9deaaac92b96472f482b6e8281925d081146fdacbb89`, callbacks `ev_2cdf739e5d5837d65f95a655542df6ef714868e683fcf20cdc3e978c1900357b` and `ev_5bf89b3ad858e2209933b9ac1afefa4e9e21e9139c91d1c30214c4e1e0558311`; string comparison pseudocode `ev_6fb28488592168611fe08234abbc3bdc64aa14a033f89e02a2c71b7fde618095`.

## AVB-loop connection

At `0x46060ed8`, the caller passes the current 16-byte partition record's name (`[record+0]`) and size (`[record+8]`) to `FUN_4604c3fc`. On a non-null return, it copies the partition payload into that returned buffer using source/length fields from the record, advances the record index and continues. After the loop, it calls `0x4604b6fc`; that parser looks up both `"boot"` and `"vendor_boot"` using `FUN_4604c4d0`, then calls `FUN_4602e0dc` to prepare the FDT. Exact loop bytes Evidence `ev_9752e44ae4f71b049ee6c2ad29a8631595fc18d687c21352383da6123c1c9c44`; bounded caller and parser windows `early-boot/lk-vendorboot-parser-reachability-20261201.s`.

The AVB parent is statically connected to the coordinator candidate by the guarded call previously recorded at `0x46061388`; the `0x46060ed8` loop, cache population, parser call and following DTB-preparer call lie in that candidate's Thumb body. This closes the static route from the AVB candidate to boot-item cache population. It does not prove that the guard passed, that the runtime partition list included `boot`/`vendor_boot`, or that the corresponding output buffer was the FDT passed in Linux `r8` during #103.

## `vendor_boot` work-buffer create/release callbacks

Further decompilation of the descriptor callbacks refines the lifetime model. The `vendor_boot` create callback at `0x4604c398` passes these observed arguments to `FUN_4603f41c`:

| Argument | Observed value / source | Interpretation boundary |
|---|---|---|
| `r0` | manager pointer `**(int **)(global+literal) + 0x48` | LK mblock-like context, based on callee behavior; exact C type not recovered |
| `r1` | pointer to string `vendorboot_work_buf` | Exact static string at derived address `0x460a8a48` |
| `r2` | `size` passed into callback | AVB partition record size as forwarded by `FUN_4604c3fc` |
| `r3` | `0` | Keep unnamed |
| stack arg 4 | `0x1000` | Alignment-like constraint, inferred from allocator ABI/behavior |
| stack arg 5 | `0` | Keep unnamed |
| stack arg 6 | `0xc0000000` | Upper-bound-like address parameter; do not assign a formal field name without allocator ABI proof |
| stack args 7–8 | `0`, `0` | Keep unnamed |
| stack arg 9 | same `vendorboot_work_buf` pointer | Exact repeated name argument |

`FUN_4603f41c` returns a 64-bit address-like result; callback returns its low word and maps zero to allocation failure. In the observed allocator body, the selected interval is recorded in the mblock structure with the supplied name and attributes. This supports treating the callback result as the workspace base used for caching the partition bytes, while exact return-width/physical-address semantics remain an ABI-level inference.

The release callback at `0x4604c350` calls `FUN_4603ff24(manager+0x48, manager+0x5860, payload, 0, cached_size, 0)`. `FUN_4603ff24` takes the mblock lock, calls `FUN_4603ecb0` with those arguments, then unlocks; the callee removes/splits the matching interval from its tracked range list. This is consistent with releasing the work buffer using cached payload base and size. It does **not** establish when the AVB path invokes release or whether buffer bytes remain live through FDT merge and Linux handoff. Evidence IDs: create pseudocode `ev_e6470254f335bddf6be565207b6c8843398d7688607696207be36dca83456a07`, create instructions `ev_6ae7b028776eaaa67238732e353cc5adb4be25a4d1178c33f5a14603dfa51289`, string bytes `ev_cad35641b866ac28d8bda15fb41269186c6808fdf00c9c931714468da2e65afc`, allocator `ev_df9fe23fae5c3e9d541bdb5c7c5bd733fadfc7114b5f2b81f050515fec132bff`, release callback `ev_a9c5a4b9998f3f449cb9d07ba9bee8c1b4a348dc76fe4a24be1cce5509375448`, lock wrapper `ev_550ad655c26422dc68011cc3818d474a7dfcc8f2b1118d89233b9ca2bd116c17`, range remover `ev_8e6cf220a0d9532e0b8269494f4153228b3b07067b6d63fb9236ca2125de1066`.

The separate `boot` descriptor has a different policy. Create callback `0x4604c340` compares the requested size to `0x08000000`; larger inputs return null, while accepted sizes tail-call `FUN_460050c8`, whose exact decompilation returns fixed address `0x49100000`. Its release callback at `0x4604c2f0` is a two-byte `bx lr` no-op (`70 47`), so this descriptor does not release that fixed workspace through the cache's release callback. Do not infer that the region is reserved, sized, or safe for an arbitrary payload solely from this callback; those properties belong to caller/partition loading and allocator evidence. Evidence: `FUN_460050c8` pseudocode `ev_371838cd94df7b8dd37d142eee0a6aed2120fd3cda68b54ae56e755dccda4aa6`; callback instruction bytes `ev_f69ecdab1423da19fdeabb552d9a1ad3c2c92278968c2ea7556b6a2b9030e096`; complete bounded callback/cache listing `early-boot/lk-vendorboot-object-lookup-thumb-20261201.s`.

## Loader cleanup and cache lifetime relative to FDT handoff

The previously omitted cleanup stage is now statically connected. Candidate helper `0x4604c4dc` uses the shared table base `0x46158af8`; if descriptor 0 has a payload at `+0x0c`, it passes descriptor key `+0` to `FUN_4604c480`; it then checks descriptor 1's payload at table `+0x28` and, if present, tail-calls the same release helper with key at table `+0x1c`. `FUN_4604c480(key)` resolves the mutable descriptor, calls its release callback with cached payload/size when the payload is non-null, and clears cache slots `+0x0c/+0x10`. Thus this code clears both `boot` and `vendor_boot` cache records; `boot` release is a no-op, while `vendor_boot` release removes the mblock-tracked `vendorboot_work_buf` extent.

The image-preparer/loader candidate calls `0x4604c4dc` at `0x46029984`. It then continues through the status/validation helper `0x46040dc4`; its zero result takes the success edge to `0x460299f6`, where `FUN_4603e920(r8)` begins the mblock-derived FDT reserved-memory fixup. The same saved `r8` is later passed as SMC x2/Linux x0. This places cache cleanup before the final FDT fixup/handoff on that static success route: the `vendorboot_work_buf` is not the Linux handoff FDT buffer. This does not prove the route executed in #103, exact cleanup timing under alternate branches, whether the fixed `boot` workspace remains reserved for other users, or allocator lifetime outside the observed path.

Raw helper/caller listing: `early-boot/lk-boot-item-cache-release-thumb-20261201.s`; additional Evidence IDs: release-by-key helper `ev_9dfaf98cb1208c21cfca2d1711b5d96d68858581b5ccaf4e0d310b888d8b4cd0`, table literals `ev_5ea4cd10ad2ff64ab63f240154311815c1a73f6642204816bb42d40181abb4b5`, successful-edge bytes `ev_28421dcaadabbe5b459819a6a1f5297bb63fa2c2247990c751f839e90f3060c7`.

## Follow-up

- Determine whether the fixed `boot` workspace `0x49100000` is independently reserved and trace cache/workspace ownership on alternate/error returns and any other consumers.
- Resolve the AVB parent state/guard and the actual record names, sizes and source offsets from a same-run log/image or stronger static evidence.
- **Pointer tracking correction (2026-12-01):** the coordinator-connected candidate chain now supplies the missing dataflow. Vendor_boot parser `0x4604b6fc` validates the expected workspace, copies it to context `+0x3c`, and stores the same pointer in getter slot `0x4835fea4`; its caller immediately invokes `FUN_4602e0dc`, which writes the merged FDT into that getter destination. After the parent returns, the coordinator reads context `+0x3c` into `r8`, forwards it through the wrapper/loader, calls `FUN_4603e920(r8)` to add mblock-derived reserved-memory data, and passes the same `r8` as SMC x2/Linux x0. Thus this candidate's buffer identity from merge destination through mblock fixup to Linux x0 is statically linked. The actual coordinator state, AVB/DTB guards, parser state 3/4, and values in attempt #103 remain runtime unknowns; this chain does not establish that #103 selected it. Evidence/listings: `lk-vendorboot-parser-reachability-20261201.s`, `lk-boot-context-setter-calls-thumb-20261201.s`, `lk-boot-state-coordinator-thumb-20261201.s`, `lk-image-preparer-mblock-fdt-call-thumb-20261201.s`, `lk-fdt-output-slot-writer-audit-20261201.md`.
