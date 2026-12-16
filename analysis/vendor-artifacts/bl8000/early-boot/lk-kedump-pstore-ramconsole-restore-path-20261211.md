# LK KEDUMP pstore/ramconsole restore path (2026-12-11)

## Scope and authority

This is a bounded static continuation over the shipped LK raw image
`analysis/lk-a-core.bin`, SHA-256
`be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`, loaded
as ARM:LE:32:v7 at `0x46000000` in Ghidra 12.1.4. The primary evidence is
`FUN_4602f6c8` pseudocode (`ev_29bc7d89cbb5bc79a6c57d3322678d79b3cbd555d77e3e13fa0764f8ced76542`),
the helper batch (`ev_1d690d29cd313ebce33b23b2d22ebefa762fe0bd7deddcf55da03d054d3070c4`),
and the resolved strings at `0x4609e400` and `0x4609e380`. This documents
decompiler observations, not recovered original C or emulated LK execution.

## New finding: restore is from named raw-partition records

`FUN_4602f6c8` enters the retained-record scan after `FUN_4602f5a0` succeeds.
It uses a partition callback from a context/vtable (`+0x10`) to read a
`0x1030`-byte table into `iStack_1058` and checks magic `0xaee0dead` plus a
minimum table length before iterating 0x40-byte entries. For each entry it
compares the record name against the exact strings `SYS_PSTORE_RAW` (string
`0x4609e400`) and `SYS_RAMCONSOLE_RAW` (`0x4609e380`). The entry's words at
`entry-0x18` and `entry-0x14` are passed as partition offset (low 32-bit part
with carry from addition) and size to the read callback.

For `SYS_RAMCONSOLE_RAW`, `FUN_46033080(&addr,&size)` returns two global
values holding the pointer and length accepted by the mboot-params setup. LK
allocates a temporary buffer of the size using `FUN_46038dd0` (wrapper around
`FUN_460382d4`), clears the destination with `FUN_4603908c`, reads the named
partition record into that buffer, then computes a content value with
`FUN_4602f690` and compares it with related saved state; the exact comparison
word's table-field mapping is not yet resolved. After the scan it calls
`FUN_46032fd4` on this RAM-console
buffer. On acceptance it copies the buffer to the address returned by
`FUN_46033080` using `FUN_46038f80` (bytewise memmove implementation), then
calls `FUN_46033750(0)` and `FUN_46032ce4` to set parser context and print the
retained tuple. This is the concrete LK restore path for the validated
mboot-params tuple; the `SYS_RAMCONSOLE_RAW` record is a source candidate for
the copied/validated data.

For `SYS_PSTORE_RAW`, `FUN_46033430(&addr,&size)` reads a descriptor embedded
in the parser-populated PLPL output record. Its `addr`/`size` key checks are
little-endian comparisons against those ASCII names; the descriptor supplies
the address and size for this separate retained buffer path. The exact #103
tag values and relation to the final Linux FDT remain unknown; this is not
evidence that the object itself is an FDT node.

The helper functions constrain the decompiler labels: `FUN_46038f80` is a
memmove-style copy; `FUN_4603908c` is memset; `FUN_4603931c` is bounded
string comparison; `FUN_46038dd0` delegates to `FUN_460382d4(size,0)`, a
free-list heap allocator that stamps allocated headers with `0x48454150`
(`HEAP`) (helper Evidence `ev_c32e9b84a295afa08587212eb861dcc4e86b326fe55a9581d77f6fd43bf3571c`).
It is a temporary-buffer allocator, not a physical mapper. `FUN_46033430` has direct callers `FUN_4602f6c8` and
`FUN_46030820`; `FUN_46033080` is called by both paths.

## Matching LK dump/table producer

The named table records have a writer in `FUN_46030820` (pseudocode Evidence
`ev_68cf7f8ed71658795320eb2aaaed65f56932b1866ad92b69e41a0070746e9edb`).
It initializes an in-memory table with magic `0xaee0dead`, version `0x11`,
and size `0x1030`, then calls the generic image writer `FUN_46030104`. It sets
context `1` with `FUN_46033750(1)`, obtains a source address/length via
`FUN_46033080`, appends that source into the dump image with
`FUN_460303e0`, computes the separate content value with `FUN_4602f690`, and
registers a record through `FUN_46030458`. It then sets context `2`, obtains a
second region via `FUN_46033430`, appends it similarly, and registers the
second name. Cross-references identify the first registered name as
`SYS_RAMCONSOLE_RAW` and the second as `SYS_PSTORE_RAW`. The direct caller of
`FUN_46030820` is `FUN_460045a8` (caller Evidence
`ev_a5263bd2d86991093409a2adbd9ab05f7682d79203a6393ef0588b3547479032`).
The exact string xref Evidence is
`ev_646a604b48af1e0b2bb7a2cb98f5355539120cc84d5c9cb2192454da31153de2`
for `SYS_PSTORE_RAW`, and
`ev_8ccde840e082e808b9136458f684f2485968b0e20040b2c4fbb49419f582902a`
for `SYS_RAMCONSOLE_RAW`.

`FUN_46030458` allocates the next free 0x40-byte table entry: `+0x04` is the
used flag, `+0x08` receives its first argument, `+0x0c` receives its third
argument, `+0x10` receives its second argument, and `+0x20` receives the
0x20-byte record name. On the first and second registration paths, the first
argument is the current output position and the second is the source length;
the third is the return value from `FUN_460303e0`. The producer also computes
`FUN_4602f690(src,len)` and stores it in a separate global. The exact
relationship of that global/table value to the reader's comparison remains
to be reconciled; do not label table `+0x0c` a checksum without that proof.

`FUN_460303e0(src_lo,src_hi,source_start,total_length,dst_lo,dst_hi)`
normalizes the source start modulo its length and splits a wrapped source
range into up to two `FUN_46030104` writes. In the two raw-record calls,
`source_start` is zero.
`FUN_46030104` buffers output in `0x8000`-byte chunks and invokes a callback
at `*(vtable+0x14)` with destination offset, chunk buffer, and length; its
destination mapping is traced below. `FUN_46033750(x)` stores `x` at
global-context offset `+0x24` when the context exists. Context values 1 and 2
select the two raw-data regions described above.

## Expdb storage destination

`FUN_4602f5a0` (`ev_f6fca90d4af87ffa6b3053e2ebf3e1255b9a3af79f9bd4d1d84374705675861f`)
resolves the exact ASCII partition name `expdb` at string `0x4609e288`
(string xrefs `ev_82478cc2d6629e900a7b4fd90fc648adb7c3136364208649b4d36fdefff87cfc`).
It gets a partition-table index from `FUN_46053e04`, gets the block-device
context from `FUN_4606246c`, and records the selected descriptor's `+0x0c`
field using `FUN_46053f84`. `FUN_46054008(index)` derives the partition start
byte offset as descriptor start-block multiplied by the device block size at
device-context `+0x14`. `FUN_46054064(index)` similarly derives byte length
from descriptor block count. The setup rejects an expdb size below `0x300000`
and sets the writable byte limit to `partition_size - 0x300000`.

The shared I/O state used by `FUN_46030104` is at `0x46164f70`: context
pointer `+0x00`, selected descriptor field `+0x04`, expdb base byte offset
`+0x08/+0x0c`, and maximum writable length `+0x10/+0x14`. This field mapping
is derived by matching the exact literal-pool-relative addresses in
`FUN_4602f5a0` and `FUN_46030104`; xrefs to the state are in
`ev_a8ef532465ab2b825310ac33a753a62c46cc143a7d9ac3ce0d4fb105fc6197f5`,
`ev_e9bf244c5f31182965deeb841006ada7dcbbc501a02d039fb861b63bfa29ce98`, and
`ev_0049cbd76c76a79887f3216297d1c28abe75f28f4d068d7177a2af2cbcc1a9c2`.
`FUN_46030104` checks that each relative write is within that limit, copies
each at-most-0x8000-byte chunk to heap scratch, and calls the device-context
vtable entry at `+0x14` with the chunk and absolute destination
`expdb_start + relative_offset`. The matching read path uses vtable `+0x10`.

Thus the LK dump writer persists the mboot-params ABI buffer as a named
`SYS_RAMCONSOLE_RAW` entry in `expdb`; next-boot restore reads the table and
record from that partition. This closes the LK-side named-record→expdb
destination path, including the reserved tail limit. It does not show the
physical device identity/block size at the time of a given dump, successful
runtime completion, record generation/age, or which Linux boot populated the
handed-off mboot buffer.

## PLPL output record and mboot layout preparation

`FUN_46032898` (`ev_fd2c36932c879b4a357fbfbea112f96201d8e0047dce2156951534be733d23e9`)
validates the PLPL output record reached through the pointer chain
`0x46159830 -> 0x4847c7ec -> *0x4847c7ec` (the last value is the PLPL buffer
address when initialized by the parsed-ATAG branch). Its `type==1` branch
takes a data pointer at PLPL `+0x5a0c` and length at `+0x5a10`; `type==2`
derives a region from PLPL `+0x1c/+0x20` and maps it. Both
branches place their selected pointer/length into the globals later read by
`FUN_46033080`, and both require the first word of the selected data to be
`0x43474244`. The runtime choice between types 1 and 2 is not established.
The factory Linux
`mboot_params.c` defines `REBOOT_REASON_SIG` with the same numeric value and
comment `DBRR`; use the literal numeric value as authority because ASCII
rendering of that comment is ambiguous. `FUN_46032afc`
(`ev_72a1ff60bc6a73f79025cdd0fc5163d5a6b3f0914f7d96463655d46d5849d6ab`)
calls this validator/setup, sets `sz_lk(+0x18)` to 0x40, computes `off_lk(+0x10)`
as `off_lpl(+0x08)+ALIGN(sz_pl(+0x0c),64)`, sets
`off_llk(+0x14)=off_lk+0x40`, copies the 0x40-byte LK segment from `off_lk`
to `off_llk`, and writes `off_linux(+0x2c)=off_llk+ALIGN(sz_lk,64)`. This is
the same layout relation consumed by `FUN_46032fd4`. In the writer,
`FUN_46033750(1)` selects the context-1 buffer before `FUN_46033080` returns
the selected pointer/length and the raw bytes are stored as
`SYS_RAMCONSOLE_RAW`.

This identifies the context-1 payload as a validated mboot-params ABI buffer
selected by LK; Linux's numeric signature, offsets, and segment fields
independently match that ABI. The runtime type branch and literal pointer
identity with Linux's C global cannot be observed from this static path.

Both `FUN_46032898` and `FUN_46033430` reach the same PLPL output buffer
through the outer image cell `0x46159830`, the runtime pointer slot at
`0x4847c7ec`, and the pointer stored there. The exact parser
`FUN_46003188` writes output-buffer address `0x48476da8` through that runtime
slot at instruction `0x460031ae`; on the other parser branch it copies a
matching `0x5a40`-byte PLPL block into that output buffer. For the parsed-tag
branch, tag `0x8861001c` writes its four payload words to PLPL offsets
`+0x5a0c/+0x5a10/+0x5a14/+0x5a18`; `FUN_46033430` then interprets these fields
to locate and extract the `addr`/`size` descriptor. The parser source is the
ATAG pointer through slot `0x461599ac` (`0x48200020`). Exact xrefs to the outer
cell are retained as
`ev_f0e48ffd1adcdef6588886ab181a4d2203944fc98e9e75f820ac6b715b0b9767`;
the `FUN_46033430` dossier is
`ev_d57ead91e20616f0dc4e96347a4e4957f17deb2a8d003034d808b8e3f0505264`.
This closes the parser-to-PLPL-record relationship statically. It does not
recover #103's input tag contents, prove that the resulting descriptor equals
the final Linux FDT node/address, or establish which type branch executed.

`FUN_460045a8` is called directly by LK init function
`FUN_46003800` (caller Evidence
`ev_75a2e9f7c14de6c118a9d665ff3039f30510eeabd58651366d0f6f0ea11c368b`),
so table creation is in the LK initialization path; the call is guarded, and
precise ordering against reset-state import/clear and successful persistence
for a particular boot remains unresolved.

`FUN_46038dd0` is a heap allocation wrapper, not a physical mapper: it calls
`FUN_460382d4(size,0)`. The allocator validates power-of-two
alignment, finds/splits a free-list extent and places heap header magic
`0x48454150` (`HEAP`). The restore path reads a partition record into that
temporary allocation and then copies accepted bytes to the validated
mboot-params address.

## What this proves and what remains open

The retained tuple consumed by the LK validator is reconstructed from a
named `SYS_RAMCONSOLE_RAW` record and copied to the accepted addr/size region
before validation/formatting. LK producer `FUN_46030820` stores the
selected runtime mboot-ABI region under this name in the dump table. This rules
out the separate 0x34-byte expdb index record as the tuple payload. The writer
and reader use the `expdb` partition; its base and writable length
(`partition_size - 0x300000`) are statically traced. Still unproven are
successful persistence for this exact historical record, exact pointer
identity with the Linux C global `mboot_params_buffer`, and the record's age.
LK invokes the writer under a guard during `FUN_46003800` initialization, but
its ordering relative to prior-state import/clear remains open. The
#103 input values for the PLPL descriptor used by `SYS_PSTORE_RAW`, its exact
relation to final FDT, `exp_type=6`, and #103 reset attribution also remain
unresolved.

No build, test, config generation, phone operation, boot, or flash was done.

## Historical log and pstore-range cross-check (not #103 attribution)

`diagnostics/fastboot-pllk-after-usb95-earlyramlog.txt` contains a separate
LK dump report: `KEDUMP_CRC` at expdb offset `0xe2800`, `SYS_PSTORE_RAW` at
offset `0x2800` with size `0xe0000`, and `SYS_RAMCONSOLE_RAW` at offset
`0x2000` with size `0x800`. These values corroborate the table reader's
partition-offset/length behavior. A separately captured live stock DTB
inventory reports `/reserved-memory/mblock-16-pstore` at `0x48090000`, size
`0xe0000`, and its bootargs include matching ramoops address/size. The size
match is consistent with `SYS_PSTORE_RAW` carrying the pstore carveout, but
the live DT capture is not the exact final FDT for that LK dump, and neither
artifact identifies #103's final handoff. The stock+DTBO candidate FDT
`lk-kernel103-base-plus-factory-dtbo0-candidate-20261203.fdt` has no
`/reserved-memory/mblock-16-pstore` node; it is only a candidate merge and
must not be treated as the final LK-fixed tree. Keep the pstore mapping as a
strong cross-capture correlation, not an exact-address proof.

## LK pointer chain: PLPL output record

The exact LK Image hash remains
`be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`.
`FUN_46033430`'s instructions load the address of `DAT_46159830`, load its
value `0x4847c7ec`, then dereference the runtime pointer slot at that address.
In the parsed-ATAG path, `FUN_46003188` writes `0x48476da8` into this slot;
that is the PLPL output record, whose fields include
`+0x5a0c/+0x5a10/+0x5a14/+0x5a18`. A direct
REA `read_bytes(0x46159830, 32)` returns
`ec c7 47 48 d0 80 48 48 08 91 48 48 51 6b 26 48 ...`; the first little-endian
word is `0x4847c7ec`. An independent file read at offset `0x159830`
(`0x46159830 - 0x46000000`) confirms the same bytes. Thus the raw LK Image
contains the initialized outer-cell value pointing at the runtime pointer
slot `0x4847c7ec`. The exact parser write to the pointee slot is documented in
`lk-state-pointer-writers-20261203.md`; do not confuse that indirect target
with the outer image cell. The bounded typed-reference review finds no direct
WRITE reference to `0x46159830`.

A fresh typed incoming-reference inspection reports exactly 55 direct
references to outer cell `0x46159830`, all `READ` (`write=false`); Evidence
`ev_25699e6c1734554f430a4d847e9c411210b964d4f2d8a550acd3edcd7884e6ac`.
This strengthens the bounded “no direct writer in analyzed references” result,
This direct-reference result is consistent with the separate parser writing
through the pointer value to `*(u32 *)0x4847c7ec`; it says nothing about writes
to that pointee.
An additional early consumer is `FUN_46001fc8` (`0x46001ff6` and
`0x46002022`): it reads the same cell, uses the resulting `0x4847c7ec`
context address, dereferences its first word, passes offsets `+0x48` and
`+0x5860` with values from separate globals/helpers to `FUN_4603ff24`, then
clears selected globals. The helper's detailed behavior is reviewed below;
its vendor source type and touched context substructure remain unnamed. Its
complete dossier is
`ev_bfdccd150645d9f57c604faddd793b62144c9c775d84d35652131c1c7bb60e6a`.

The runtime slot at `0x4847c7ec` is outside the raw Image mapping; REA returns
zero bytes there. Its parsed-ATAG writer is nevertheless statically recovered:
`FUN_46003188` writes `0x48476da8` into it, or copies a complete `0x5a40` PLPL
record there on the alternate input branch. The downstream function reads
the four tag-derived fields as described above. The exact input values in
#103, the semantics/name of tag `0x8861001c`, and identity with the final
Linux FDT remain open. Evidence IDs:
`ev_dbbb17a841fc2127720198795bb93628382744047e2c77ca7fbdb6844caa8b05`
(global cell bytes),
`ev_609b93ac7351fb1dbddf56bc381fe713881b1c1bce48c19e93a8199aa3b999c3`
(unmapped pointed-to address), and
`ev_84f37bf8697fb6a21d9778120e9a6feae4596a10443d615fd308eabf6621b8f7`
(`FUN_46033430` dataflow).

## PLPL range helper follow-up

`FUN_4603ff24(p1..p6)` takes a lock at `DAT_4603ff60 + 0x4603ff38`, calls
`FUN_4603ecb0(p1..p6)`, then unlocks. In the callee, bounded pseudocode
inspection indicates `param_1` is a range-table object (count at `+0xc10`,
records at `+0xc18`, stride `0x98`), `param_2` is a range-list object (count
at `+0`, records from `+8`, stride `0x10`), and `param_3/param_4`,
`param_5/param_6` are two low/high 64-bit values. The code rejects empty or
non-4-KiB-aligned inputs, checks the requested interval against two
context-resident 64-bit intervals at `+0x58a8` and `+0x58b8`, checks overlap
with `param_2`, and updates/splits or merges `param_1` records. Error paths
return `0xffffffff`; success returns 0.

The wrapper caller passes PLPL-relative substructures at `+0x48` and
`+0x5860`; the two protected intervals are held in the same PLPL record at
`+0x58a8/+0x58b8`. This supports identifying the output object as a large
PLPL boot-state record containing memory-range tables, rather than a generic
FDT node. The exact source type/name is not recovered. It does not prove that
the separate `+0x5a0c` descriptor equals a final FDT node or its runtime range.
Function Evidence:
`ev_43747b81a13cf2f829d0249e68b0ff4ebf1db267a46a91a9af5f444774dd59cf`
(`FUN_4603ff24`) and
`ev_f72e67e8a4b03a83bde85b6366b12b87d499caa7585cd0549c5273d04c009a6f`
(`FUN_4603ecb0`).

## PLPL tag source for the pstore descriptor

The saved exact-core parser listing and a fresh complete REA dossier establish
that `FUN_46003188` has a parsed-ATAG branch and a whole-record-copy branch.
If the incoming record already has PLPL magic `0x504c504c`, it copies
`0x5a40` bytes to output buffer `0x48476da8`. Otherwise the switch dispatches
by ATAG ID; case `-0x779effe4` (unsigned ID `0x8861001c`) copies payload words
at tag offsets `+8/+0xc/+0x10/+0x14` to PLPL output offsets
`+0x5a0c/+0x5a10/+0x5a14/+0x5a18`. The function writes the output buffer
pointer through runtime slot `0x4847c7ec`, reached from image cell
`0x46159830`. This exact producer chain is independently documented in
`lk-state-pointer-writers-20261203.md`; parser dossier Evidence is
`ev_52eb87dd45dab192952f22529973d974ef28102472d4296d47137369dc1a16b8`.

`FUN_46033430` reads those four PLPL words. It accepts the type word at
`+0x5a14` only in range 1..2, uses the pointer at `+0x5a0c` and companion
words `+0x5a10/+0x5a18` to locate a descriptor, requires the strings `addr`
at descriptor `+0` and `size` at `+0x3c`, and returns values from `+0x24` and
`+0x28` as address and size. The parsed tag ID is exact; its vendor name and
#103 payload are not recovered. The whole-record-copy branch can supply these
fields without the parsed-tag path. This replaces the earlier shorthand
“global FDT-like object”: the recovered immediate source is the PLPL record;
whether its `addr`/`size` values equal the final Linux FDT ramoops reservation
remains unproven. `FUN_46033430` Evidence:
`ev_84f37bf8697fb6a21d9778120e9a6feae4596a10443d615fd308eabf6621b8f7`.

A bounded preloader cross-check found the same numeric literal
`0x8861001c` at load-segment file offset `0x3ebd4` (runtime VMA `0x240ad4`),
but its only code xref is in `FUN_002407c0`: it is loaded as an MMIO pointer
and bit 0 is set on that register. This does not identify the LK ATAG's
semantic name and is not corroboration of its payload meaning. Preloader
Evidence `ev_aef29f71af4f853ae6b91a38eb7563af624a67978c4a3d3d714fe2cc1c43a031`;
artifact `preloader-loadseg-20261128.bin`, SHA-256
`503279a6ff292c79e3182bb8f4247055f9695c4f52e82f214a797462b39c56df`.

## Restore-versus-write gate follow-up (2026-12-11 continuation)

Fresh static review of `FUN_46030820` resolves the control-flow ordering that
was previously listed as open. At first entry it prepares mboot params with
`FUN_46032afc`, sets a one-shot flag, and calls `FUN_46032ce4` as a
precheck/diagnostic parser. A false result branches to `FUN_4602f6c8`, the
saved-record restore/read path. A true result proceeds to the new expdb
table/raw-record writer. On re-entry, the nonzero one-shot flag also selects
`FUN_4602f6c8` directly. Thus this function has a statically recovered
restore-versus-write gate; it is not accurate to leave that branch ordering
unresolved.

The precheck examines the saved mboot record's `+0x40` WDT-status word and
returns false for observed values 0, 2, and `0x800`; nonzero values other than
2/`0x800` can pass, subject to the other checks. The restore branch reads the
prior named expdb record; no expdb write was observed on that branch. The
writer is selected only on the accepted first-entry path. This is static
control-flow evidence, not proof which branch #103 took, that a write
completed, or that the tuple reported after #103 was newly written on that
boot. Persistent old state remains compatible with the repeated diagnostic
tuple.

Evidence: `FUN_46030820`
`ev_bde1d9577911ebbba4222b766278b2a0cb0f79a4a0324ad34ca6d8bac8555f0e`;
precheck `FUN_46032ce4`
`ev_88878cdc6a0698cfadcb3e72971c226b646f2d4a84eef48b0fc2b27eb72e3603`;
restore `FUN_4602f6c8`
`ev_29bc7d89cbb5bc79a6c57d3322678d79b3cbd555d77e3e13fa0764f8ced76542`;
startup caller `FUN_46003800`
`ev_db9f6a88d1d813a3aed151ca8d85001c2cd19f6d273c38ff621ba7db487fbc32`.

Accordingly, branch order is closed statically; runtime branch selection,
write completion, tuple age/#103 attribution, PLPL tag payload, and final-FDT
identity remain open. No build, test, config generation, phone operation,
boot, or flash was done.

## `FUN_46032ce4` return predicate refinement (2026-12-11 continuation)

The preceding short description of this precheck as rejecting WDT status
0/2/`0x800` was incomplete. A fresh exact ARM/Thumb listing shows the return
is driven first by the Linux exception fields, with WDT-status checks only on
the fallback branches. Listing Evidence:
`ev_30d2aff2203202527e984493ff089dde7fcad5aa3e2f6b3c6ad27b3fd73101ce`;
pseudocode Evidence `ev_633030daaf1d9340ebd3bbf539ff7bce33fec1098c4f7c30e6dd0b6ea8f80d33`.

Observed decision sequence:

1. If no selected mboot buffer exists, call `FUN_46032898`; if it still yields
   no buffer, return false. A malformed record (`off_linux` inconsistent
   with the aligned LK segment end, or header size other than `0x40`) also
   returns false.
2. Load `fiq_step` from `buffer + off_linux`, encoded `exp_type` from
   `buffer + off_linux + 4`, and WDT status from `buffer + 0x40`. Decode
   `exp_type` with XOR `0xaeedead0`.
3. For a decoded `exp_type` in 1..15, return true regardless of the WDT
   status. The assembly checks decoded range at `0x46032d64` and routes a
   nonzero encoded type to true at `0x46032dfa` (or via `0x46032dda`).
4. For decoded type 0 with nonzero `fiq_step`, return `wdt_status != 0` via
   `0x46032eb2`; this route bypasses the special 2/`0x800` rejection.
5. For decoded type 0 with `fiq_step == 0`, and for undecodable types >=16,
   statuses 2 and `0x800` return false at `0x46032ea2..0x46032eae`; other
   statuses return whether the status is nonzero.

Conditional implication only: if the later-observed `exp_type=6` was already
present in the exact buffer passed to this invocation, the precheck returns
true and the first-entry dispatcher proceeds to the writer path. No evidence
identifies that runtime buffer with the later `SYS_RAMCONSOLE_RAW` record or
proves that this branch ran on #103. This predicate refinement supersedes the
simplified status-only wording above; branch order remains statically closed,
while #103 buffer identity, branch selection, write completion, tuple age,
and reset attribution remain open.
