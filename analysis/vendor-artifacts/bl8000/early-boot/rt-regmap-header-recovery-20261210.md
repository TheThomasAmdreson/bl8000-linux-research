# RT Regmap public interface recovery — 2026-12-10

## Evidence base

The active target is the saved Ghidra 12.2 project
`ghidra-project/bl8000-vendor-4.19-corrected.gpr`, program
`vendor-4.19.Image`; its kernel Image SHA-256 is
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The project was opened with `-readOnly -noanalysis`; the whole-image analysis
was not repeated. Bounded pseudocode and instruction exports are retained in
this directory as `rt-regmap-registration-pseudocode-20261210.c`,
`rt-regmap-cache-pseudocode-20261210.c`, and
`mt6360-regmap-caller-instructions-20261210.s`.

## Recovered anchors

- Factory KALLSYMS exports `rt_regmap_device_register_ex` at
  `0xffffff8008b9cf78`, register read/write/update APIs and the block/cache
  APIs. The registration entry consumes six AArch64 arguments: properties,
  fops, parent, client, device address, driver data.
- MT6360 TCPC's call site sets up a 48-byte properties object and calls the
  six-argument entry with client address as argument 5 and chip as argument 6.
  The active five-argument `rt_regmap_device_register()` source wrapper is
  consistent with this ABI: it supplies `client->addr` and drvdata.
- The 48-byte properties layout is anchored by factory accesses: `name` +0,
  `aliases` +8, register map +16, count +24, access groups +32, format +40,
  mode byte +44, I/O-log byte/bitfield +45. The factory registration copy,
  checks, initialization and the MT6360 caller agree on these offsets.
- Factory registration allocates the internal device as `0x538` bytes; its
  copied 48-byte properties object starts at offset 0. This agrees with the
  active source's `struct rt_regmap_device` prefix, but does not by itself
  prove every internal field offset.
- Factory register operations use register entries with address at +0, size at
  +4, type at +8, and write-bit-mask pointer at +16 (24-byte stride). Access
  group entries use 12-byte stride and fields start/end/mode at 0/4/8.
- Register read stores data in the third 32-bit slot of `rt_reg_data`; write
  stores register in slot 0 and value in slot 2; update-bits also uses slot 1
  for the mask. Active clients read the 8-bit union member as expected.
- The recovered mode values match active core branches: cache mask `0x6`,
  block-I/O mask `0x18`, debug-special bit `0x20`; register type low two bits
  distinguish normal/write-bits/volatile/reserved and write-once is bit 3.
  The `RT_REG_DECL`/`RT_REG` pattern used by active clients requires token-pasted
  names so register-address macros do not expand during token pasting.

## Source changes and remaining limits

Added `drivers/misc/mediatek/include/mt-plat/rt-regmap.h` with the public
structures, constants, register declaration macros, function declarations and
ABI-compatible inline registration wrapper. This is a reconstruction from the
BL8000 Image and active call sites, not an imported donor header.

An initial concern that the active core used questionable `rt_register_map_t`
temporaries was withdrawn after reinspection; see the correction below. At
that earlier checkpoint, generic cache callbacks, CFI dispatch, public API
exports and consumers had not yet been exhaustively matched. The
`0xffffff8008badc7c` MT6360 caller is still not a Ghidra procedure in the saved
project; raw instructions are used for that caller, while its target callback
and RT Regmap helper procedures are exported individually. No build or test
was run.

## Follow-up correction after current-tree inspection — 2026-12-10

The questioned `rt_register_map_t` NULL temporaries are not present in the
current active `rt-regmap.c`. Its array views are declared
`const rt_register_map_t *rm = rd->props.rm`; single-entry temporaries are
`const struct rt_register *rm = NULL`. This is type-correct for the recovered
typedef (`rt_register_map_t` is `struct rt_register *`) and for the properties
array. Withdraw the earlier proposed type/constness cleanup; it was based on
an incorrect reading of the current declarations. This correction does not
close the still-open Image comparison of generic cache/error paths, CFI
dispatch, all exports, and consumers, and it does not establish compile or
object parity. No source was changed and no build/test/device operation was
run.

## Saved-project procedure lookup — 2026-12-10

Opened the corrected saved project in Ghidra 12.2 with `-readOnly -noanalysis`
and requested `ExportGhidraFunction.java` at `0xffffff8008badc7c`. The process
completed in about two seconds, but the analyzed listing has no function at
or containing that address, so it returned no pseudocode. This confirms the
earlier note that the MT6360 caller is not bounded as a Ghidra procedure; it
does not indicate a binary or project error. Retained raw instruction evidence
`mt6360-regmap-caller-instructions-20261210.s` covers the region and shows the
direct `rt_regmap_device_register_ex` call at `0xffffff8008bae2d8`. No full
Image analysis or database mutation occurred. Continue from this raw caller
listing and the bounded registration procedure export; do not treat this
lookup as new function decompilation.

## Cache-reload API parity slice — 2026-12-10

The saved project contains a bounded procedure at the exact Image entry
`rt_regmap_cache_reload`, `0xffffff8008b9cef0`. Exported its pseudocode and raw
instructions in read-only/no-analysis mode to
`rt-regmap-cache-reload-image-function-20261210.txt` (SHA-256
`8f63c004ead0c5ccb8ccb040ae744e7aa7edcb36621bad9212fc76ad25113039`). The
Image locks the per-device semaphore at object `+0x408`, clears two
`register_num`-length pointer-indexed arrays at `+0x4d8` and `+0x4e0`, unlocks,
and returns zero. Active `rt_regmap_cache_reload()` locks `rd->semaphore`,
clears `rd->cache_dirty[i]` and `rd->cached[i]` for each register, unlocks and
returns zero. The bounded behavior and loop count agree. The mapping of those
Image object offsets to C members is not independently established here, so
this does not close internal `rt_regmap_device` layout parity or other cache
paths. Active core SHA-256 at review:
`83c8fd9ee99940ddef82525b659dae1a8f82ef2d434a0bf2feca32109537da2d`.
No source was changed and no build/test/device operation was run.

## Device-unregister API parity slice — 2026-12-10

Exported factory `rt_regmap_device_unregister` at `0xffffff8008b9d664` to
`rt-regmap-device-unregister-image-function-20261210.txt` (SHA-256
`1e791c1c754ee73958e01f8de3ece03ec4293acdb2cd0b2e259771211ac751d1`). Both
Image and active source accept a null pointer as a no-op. Otherwise the Image
takes the semaphore, clears the operations pointer at object `+0x30`, releases
the semaphore, unregisters the embedded device at `+0x48`, then frees the
outer object. The active source performs the same order with `rd->rops`,
`rd->dev`, and `kfree(rd)`. The `tcpc_mt6370` cleanup calls this API when
unwinding the MT6370 register-map consumer. This closes
bounded teardown control flow, not full object offsets or allocation/error
parity. No source was changed and no build/test/device operation was run.

## Update-bits API parity slice — 2026-12-10

Exported factory `rt_regmap_update_bits` at `0xffffff8008b9c8f0` to
`rt-regmap-update-bits-image-function-20261210.txt` (SHA-256
`c93d34be691b7cc5f5fda3668d70d541e7169b228352a14924d89352eab774f9`). ABI is
`(rd, rt_reg_data *, reg, mask, value)`. Image stores these in data slots 0/1/2,
requires an exact mapped register with size 1..4, and holds one semaphore across
both callback reads and writes. It endian-converts the old value, computes
`(value & mask) | (old & ~mask)`, and writes the converted result when changed
or when `RT_WR_ONCE` is clear; unchanged write-once registers skip the write.
Read/write errors remain negative and otherwise return zero. Active
`_rt_regmap_update_bits()` and its public wrapper implement this bounded
decision sequence. Internal field offsets, callback internals and generated
object parity remain open. No source was changed and no build/test/device
operation was run.

## Register-read API parity slice — 2026-12-10

Exported factory `rt_regmap_reg_read` at `0xffffff8008b9c694` to
`rt-regmap-register-read-image-function-20261210.txt` (SHA-256
`feb1d0330e156a2e0d75aa11c52e1aa32b5a939e651cf2d8e6db6aa5cee48b57`). The
Image ABI is `(rd, rt_reg_data *, reg)`: it stores `reg` in data slot 0, finds
an exact mapped register, accepts sizes 1..4, takes the semaphore, checks and
calls the block-read callback, unlocks, converts the result according to
`rt_format`, and stores data in slot 2 while preserving slot 1. Errors for an
unmapped/unsupported register are `-EINVAL`; callback errors remain negative,
otherwise success is zero. Active `_rt_regmap_reg_read()` plus the public
wrapper has the same bounded decisions and result-data slots; its behavior is
implemented through `find_register_index()` and `chip_to_cpu()`. Exact C
member offsets and generated parity remain open. No source was changed and no
build/test/device operation was run.

## Register-write API and helper parity slice — 2026-12-10

Exported public `rt_regmap_reg_write` at `0xffffff8008b9c3f0` and its direct
helper at `0xffffff8008b9c410`. Evidence is saved as
`rt-regmap-register-write-image-function-20261210.txt` (SHA-256
`c0b59534417c59c75647ca6c7bc556b7562651c759d38e0aceedb40e3cb7ac51`) and
`rt-regmap-register-write-helper-image-function-20261210.txt` (SHA-256
`1be543efc49fa46911ee7ca6636f66ec9bc63ee1f7ae5c67d0c1c5eab9160230`). The
public wrapper writes register/value to `rt_reg_data` slots 0/2 and selects
synchronous mode. The helper requires an exact mapped register, size 1..4,
converts value using `rt_format`, locks the semaphore and selects the normal
write callback or async cache callback from its mode argument. It preserves
the callback's negative error and returns zero on nonnegative success; invalid
map/size returns `-EINVAL`. Active `rt_regmap_reg_write()` and
`_rt_regmap_reg_write()` implement the same bounded behavior, including the
async sibling. C field offsets and generated object parity remain open. No
source change or build/test/device operation was run.

## Block-read API parity slice — 2026-12-10

Exported exact factory `rt_regmap_block_read` at `0xffffff8008b9cd7c` from the
saved Ghidra project. Pseudocode and instructions are preserved in
`rt-regmap-block-read-image-function-20261210.txt` (SHA-256
`0518168f02b2beaa389231cf7b229fa3d7d4fc170a8a1fca08d9beeef60c2edd`). Image
ABI is `(rt_regmap_device *, u32 reg, int bytes, void *dst)`. It takes the
per-device semaphore, validates the selected callback through the CFI table,
calls it with those four values, unlocks, then returns the negative error or
zero for any nonnegative result. Active `rt_regmap_block_read()` performs the
same lock/callback/unlock/error normalization in source. This closes the
bounded wrapper behavior, not callback-table/internal field offsets or the
selected cache/chip callback bodies. No source was changed and no build,
test or device operation was run.

## Block-write API parity slice — 2026-12-10

Exported exact factory `rt_regmap_block_write` at `0xffffff8008b9cc04` to
`rt-regmap-block-write-image-function-20261210.txt` (SHA-256
`579851470c1be93a3458d59368ee2eecbb5d623936c10ce7dc74a2f40edf9fe9`). It
has the same four-argument ABI as block-read, takes the per-device semaphore,
CFI-validates and invokes the write callback, unlocks, and normalizes its
result to a negative error or zero. Active `rt_regmap_block_write()` matches
that behavior. Image callback-pointer offset `+0x38` versus block-read's
`+0x40` is noted but not mapped to verified C member offsets here; the two
wrappers' source-level dispatch and error behavior are bounded matches only.
Callback implementations, internal layout and generated parity remain open.
No source was changed and no build/test/device operation was run.

## MT6360 callback ownership and implementation parity — 2026-12-10

Resolved the consumer ambiguity from the raw caller and the factory callback
pointer table. Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved symbol extraction identifies `mt6360_regmap_fops` at
`0xffffff8009e852b0` (`rt-regmap-header-symbols-20261210.txt`). The 16 bytes at
the corresponding Image file offset `0x1e052b0` contain these little-endian
function-pointer values:

- read slot: `0xffffff8009256e7c`; its first AArch64 instruction is an
  unconditional branch to `0xffffff8008baeb48`.
- write slot: `0xffffff8009260730`; its first instruction branches to
  `0xffffff8008baed6c`.

The Ghidra database has no function at either branch-stub address. Exporting the
resolved branch targets from the existing 12.2 project in read-only/no-analysis
mode produced:

- `mt6360-rt-regmap-read-implementation-image-20261210.txt` (SHA-256
  `96ee58cec28109d049681cfc999a15bf103109ac8708491e3cd62260aaebb7d8`), body
  `[0xffffff8008baeb48, 0xffffff8008baed6c)`.
- `mt6360-rt-regmap-write-implementation-image-20261210.txt` (SHA-256
  `2abe1083d870c0844c8e8a571c4225830d1d2bab593e512dbc5012f1f0bb4853`), body
  `[0xffffff8008baed6c, 0xffffff8008baef9c)`.

These pointers are positively tied to MT6360, not inferred from a similarly
named source file: the exact caller at `0xffffff8008bae2d8` passes the global
`mt6360_regmap_fops` address to the six-argument
`rt_regmap_device_register_ex` entry at `0xffffff8008b9cf78`. Its other
arguments match `props`, parent device, I2C client, `client->addr` and chip
private data. The probe routine checks VID `0x29cf`, PID `0x6360`, then reads
DID, matching active `mt6360_check_revision()` at lines 2498–2535. This is the
`mt6360_regmap_init()` call described by active
`drivers/misc/mediatek/typec/tcpc/tcpc_mt6360.c`; this caller provides no
positive evidence for `tcpc_mt6370.c`.

Bounded read/write callback comparison against active `tcpc_mt6360.c` lines
312–370 agrees on source semantics:

- Both callbacks use the I2C client's client-data chip object, keep its I2C
  wake source active, acquire the suspend semaphore, then release semaphore
  before relaxing the wake source.
- Length `< 2` uses SMBus byte-data operations; length `>= 2` uses SMBus I2C
  block operations. Successful byte reads store the returned byte through the
  destination pointer.
- Both retry negative I2C results up to five calls, delay 100 microseconds
  after every failed call (including the final exhausted attempt), and return
  the last underlying result. This means successful block counts / byte values
  are returned by the callback; the already-audited RT Regmap block wrapper
  normalizes nonnegative callback results to zero.

The active callback definitions and fops table are at lines 312–363; the
properties/registration setup is at 565–603. Active `tcpc_mt6370.c` remains a
separate consumer and has not been compared against its own factory callback
table. The bounded result here is MT6360 fops and callback source-semantic
parity, not generated object parity, exact helper symbol recovery, or complete
RT Regmap parity. No active kernel source was changed; no build, test, or
phone operation was run.

## Factory MT6360 software-reset path — 2026-12-10

The saved factory caller instructions at
`0xffffff8008bae5fc`–`0xffffff8008bae648` provide a further consumer check:
they call `rt_regmap_block_write` at `0xffffff8008b9cc04` with register
`0xa0` (`MT6360_REG_SWRESET`), one byte, and value `1`; log a negative result
but converge on `rt_regmap_cache_reload` at `0xffffff8008b9cef0`; then call the
millisecond-range sleep helper with 1000 and 2000. Active
`mt6360_software_reset()` at lines 606–620 writes `MT6360_REG_SWRESET=1`,
reloads the cache, and calls `usleep_range(1000, 2000)`. This matches the
factory control-flow ordering. The active lower `mt6360_reg_write()` logs a
negative block-write result but returns zero, explaining why the reset helper
continues into cache reload; the raw caller likewise does not take an error
return after its logging branch. This is a bounded source/control-flow match,
not an object-level proof of the lower inlined call chain.

## MT6360 register-map table parity — 2026-12-10

The caller setup at `0xffffff8008bae1ec` writes `register_num = 91` into the
48-byte properties object; at `0xffffff8008bae1f4` it stores the map pointer
`0xffffff8009e84fd8`. A static parser compared that Image pointer array and
its 24-byte descriptors against all `RT_REG_DECL`/`RT_REG` entries in active
`tcpc_mt6360.c` plus `std_tcpci_v10.h` and `mt6360.h`. All 91 entries match in
array order, register address, size and type; all Image mask pointers are
non-NULL. Row-by-row output is
`mt6360-regmap-table-parity-20261210.tsv` (SHA-256
`2dc77bf69d931602ff13799a38bc6e3f49f58482d92905791fbaffae57ccea15`); the
reproducible static comparison is
`analysis/scripts/compare_mt6360_regmap_table.py` (SHA-256
`bac686ff84341ad09aa65ce9d730253dc4a2f17829b69638ba706c5159a85d22`).

The mask pointers lead beyond the file-backed range of `vendor-4.19.Image`;
this comparison therefore does not assert factory mask-byte contents or
runtime BSS initialization. This closes only the MT6360 register-map order,
address, size and type slice, not complete RT Regmap or object parity.

## Factory export-table parity — 2026-12-10

Decoded and marker-validated the full 168,096-name CONFIG_KALLSYMS set from the
factory Image. The earlier `rt-regmap-header-symbols-20261210.txt` is only a
filtered selection (`--match rt_regmap`); it was not a full export inventory.
That filter omitted names which do not contain the substring `rt_regmap`,
including async APIs and RT cache helpers, and caused the apparent mismatch.

The active `rt-regmap.c` contains 17 `EXPORT_SYMBOL` entries. All 17 have the
function symbol, `__ksymtab_<name>`, and `__kstrtab_<name>` in the factory
KALLSYMS set. Exact addresses and source lines are tabulated in
`rt-regmap-export-parity-20261210.md`. This establishes export-name/table
presence only, not behavioral, signature, config-link, or object/compiler
parity. The active source/header itself was not changed.

## Cache-sync API parity slice — 2026-12-10

Exported `rt_regmap_cache_sync` at `0xffffff8008b9bcfc` from the saved Ghidra
project using `-readOnly -noanalysis`; pseudocode and instruction evidence are
in `rt-regmap-cache-sync-image-function-20261210.txt` (SHA-256
`b2ac6e20bf9f48a829481a4cf4430f1695396f899da606def759f10dfd2c6eee`). Both
Image and active source hold the device semaphore across the register walk,
skip clean registers, write only set dirty bits byte by byte through the chip
write callback, clear a register's dirty mask after its bytes succeed, and stop
on the first negative callback result while preserving that register's dirty
bits. The Image's active block-I/O mode branch rejects mode `0x18`; the MT6360
factory-selected mode `0x21` does not take that branch. This is bounded
source/control-flow parity, not generated object parity or complete callback
parity. No kernel source/build/test/device operation was performed.

## Cache-write-back and register-query API parity — 2026-12-10

The saved listing did not mark `rt_regmap_cache_write_back` as a Ghidra Function
(`function=null`), despite its exact KALLSYMS and export-table names at
`0xffffff8008b9bf30`. A read-only listing inspection nevertheless returned
existing analyzed instructions at that address. The listing artifact
`rt-regmap-cache-write-back-listing-20261210.txt` (SHA-256
`5165d47885d7601aa2037d39e8277daf784176d8cda6c76f5047e8d66b0a2e07`) includes
its bounded body through `0xffffff8008b9c1b8` and the adjacent public
`rt_is_reg_volatile` (`0xffffff8008b9c1bc`) and `rt_get_regsize`
(`0xffffff8008b9c2c0`) bodies. It is an instruction listing, not decompiler
pseudocode; the project database was opened with `-readOnly -noanalysis`.

The `cache_write_back` listing inlines the register lookup: require an exact
register start (a nonzero computed offset is rejected), then hold the device
semaphore, skip if its dirty bitmap is zero, visit only set dirty bits, and
write each dirty byte to the chip callback. A negative callback result is
logged and exits with the dirty bitmap intact; after all dirty bytes succeed,
the bitmap is cleared. Active source `rt_regmap_cache_write_back()` and
`find_register_index()` implement the same bounded behavior. The factory mode
check rejects I/O mode `0x18`; MT6360 mode `0x21` avoids that branch.

The adjacent query APIs also align with active source:

- `rt_is_reg_volatile`: out-of-map returns `-EINVAL`; any mapped byte resolves
to the entry type, returning 1 only for VOLATILE (otherwise 0). It does not
require offset zero.
- `rt_get_regsize`: out-of-map or nonzero entry offset returns `-EINVAL`; only
an exact entry start returns the descriptor size.

Both lookups use the same sorted-map scan and access-group mode lookup as the
active `find_register_index()`. This is bounded source/control-flow agreement;
full internal layout and generated object parity remain open. No active kernel
source was changed and no build/test/device operation was performed.

## Error-buffer APIs and async-write dispatch — 2026-12-10

Factory `rt_cache_getlasterror` (`0xffffff8008b9ce24`) and
`rt_cache_clrlasterror` (`0xffffff8008b9ceac`) were exported from the saved
project. Evidence files and SHA-256 values:

- `rt-regmap-get-last-error-image-function-20261210.txt` —
  `5017cb4b6481566098697b1bf5bc1937925967681521d684ae343aaf9c24a361`.
- `rt-regmap-clear-last-error-image-function-20261210.txt` —
  `153ca3bb5a49fc8b00c567c1024526f2e0e9141051c987b3132f75cb429733ce`.

Both lock the device semaphore. The getter formats the stored error string
through `snprintf(buf, size, "%s", err_msg)`, unlocks, then logs when
formatting fails or truncates (`ret < 0 || ret >= size`). The clear function
clears bit 0 of the error flag, zeroes the first error-buffer byte, and unlocks.
These match the active source implementations.

Async write dispatch was also exported:

- `rt_asyn_regmap_reg_write` at `0xffffff8008b9c674`,
  `rt-asyn-regmap-register-write-image-function-20261210.txt` (SHA-256
  `38b6c9e29d3aec0cfd55a786ba14b9698f2c86f9181833e123660fe87fc2e3d1`). It
  writes register and value into `rt_reg_data` slots 0 and 2, then calls the
  shared register-write helper in async mode. This matches source.
- `rt_asyn_regmap_block_write` at `0xffffff8008b9ccac`,
  `rt-asyn-regmap-block-write-image-function-20261210.txt` (SHA-256
  `4faa5b849bae415f89c25693bac6d334d7a855527d84e4436fd7e7ba71a3b1f4`). It
  holds the semaphore while updating through the async cache writer, schedules
  delayed work at `rd + 0x438` only on nonnegative result, unlocks, then
  normalizes success to zero while preserving negative errors.
- Internal `rt_asyn_cache_block_write` at `0xffffff8008b9cd34`,
  `rt-asyn-cache-block-write-image-function-20261210.txt` (SHA-256
  `f218be8ead1a919be8d2c516ff1e8aef8d6271ed9528a2efe92f8681cd555048`). It
  calls the shared cache-write helper with async flag 1 and schedules the same
  delayed work on success.

The active source has the same helper/call sequence and uses a 1 ms delay.
A source-tree callsite search found no consumers of the exported async APIs
outside RT Regmap itself (only declarations and definitions). A follow-up
read-only query against the saved factory Ghidra references database checked
both implementation addresses and their CFI jump-table entries; raw results
are retained in `rt-regmap-async-cfi-xrefs-20261210.txt` (SHA-256
`3d4099b280fef45faea97fea90c8c53600f3592fbc56e0906a38305687be9f90`). For
`rt_asyn_regmap_reg_write`, the only code reference to the implementation is
its CFI jump stub at `0xffffff80092579a4`; the stub itself has no incoming
code reference in the saved database, only data refs to CFI metadata and its
export record. Likewise, `rt_asyn_regmap_block_write` has only its CFI jump
stub at `0xffffff80092582fc`, with no incoming code reference to that stub in
the saved database. In contrast, the internal `rt_asyn_cache_block_write`
stub at `0xffffff80092582f4` is reached by the computed callback call in the
RT Regmap register-write helper at `0xffffff8008b9c5f0` and is also registered
as a callback from the core. This confirms core-internal async dispatch, not a
driver call to either exported async API. The negative caller result is bounded
to the saved reference database: indirect/dynamically formed targets and any
unmodeled references are not proven absent. These are bounded source/control
flow checks, not generated object parity. No kernel source/build/test/device
operation was performed.

## Factory TCPC driver ownership scope — 2026-12-10

The full decoded factory KALLSYMS search yields no `mt6370`-named symbol, and
raw Image byte strings contain zero `mt6370`/`MT6370` occurrences while
containing MT6360 names and strings. The active target defconfig sets
`CONFIG_TCPC_MT6360=y`; the active TCPC Kconfig sets `TCPC_MT6370` default to n.
Together with the positively tied `mt6360_regmap_fops` caller and register-map
parity, this supports treating MT6370 as a donor-tree driver rather than a
factory consumer. Exact query and limits are recorded in
`tcpc-factory-consumer-symbol-check-20261210.md`. No MT6370 callback comparison
is justified absent new positive factory evidence.

## Debugfs registration no-op parity — 2026-12-10

Factory `rt_regmap_add_debugfs` at `0xffffff8008b9cf70` is exactly two
instructions in the existing listing: `mov w0, wzr; ret` (body
`[0xffffff8008b9cf70, 0xffffff8008b9cf78)`). Ghidra did not create a Function
object there, so the surrounding read-only listing is retained in
`rt-regmap-add-debugfs-listing-20261210.txt` (SHA-256
`349b22e6f3b503bbafb75d78f028611a10e8272d91618bbb4a19a4ad1ac820a9`). The
active target defconfig has `# CONFIG_DEBUG_FS is not set` at line 345; active
`rt_regmap_add_debugfs()` therefore compiles to an unconditional zero return.
The factory no-op and current source/config match. The same listing continues
into registration at `0xffffff8008b9cf78`; it is not itself a function export
for `add_debugfs`. No source/build/test/device operation was performed.

## Additional MT6360 PMU/PMIC/LDO factory consumers — 2026-12-10

Correction to the earlier scope: the TCPC is not the only factory RT Regmap
consumer. Factory KALLSYMS contains MT6360 PMU, PMIC and LDO properties/fops
and registration helpers. Target config selects MT6877's `v1/` subtree and
enables all three consumers. The 192-entry PMU, 57-entry PMIC, and 30-entry LDO
maps match their active `v1` declarations exactly by order/address/size/type;
all three use mode `0x21`. Their maps and callback pairs are independently
recovered and compared in
`mt6360-pmic-regmap-consumer-audit-20261210.md`; the per-entry TSV is
`mt6360-pmic-regmap-table-parity-20261210.tsv`.

PMU uses direct SMBus block callbacks. PMIC/LDO use the distinct address/length
packet plus CRC-8 callbacks; those bodies do not share the TCPC callback retry,
wake-source or byte-data path. Do not infer the TCPC fops for PMU/PMIC/LDO.

## Factory caller xref sweep for RT Regmap exports — 2026-12-10

The saved read-only Ghidra database was queried for the 17 exported function
addresses and their available `.cfi_jt` entries. The complete bounded output is
`rt-regmap-all-api-xrefs-20261210.txt` (SHA-256
`6751b02e6e3fcacf9768f5184c3a736d7d5c5fcd15aa0d39b2b3c521cce84be7`); the
queried CFI entries are in `rt-regmap-all-cfi-xrefs-20261210.txt` (SHA-256
`c83b418911456027c3865ae3098eb3c7656911fab59fb1788909d1c5671325ca`).

Positive direct references tie `rt_regmap_device_register_ex` at
`0xffffff8008b9cf78` to exactly the four currently identified registration
helpers: MT6360 PMU (`0xffffff80088e9660`), PMIC (`0xffffff80088f1db8`), LDO
(`0xffffff80088f1e4c`), and the MT6360 TCPC caller at `0xffffff8008bae2d8`.
The matching unregister API has teardown references from these consumer paths.
Read, write, update-bits, and block-I/O APIs also have direct call references
from the expected MT6360 PMU/PMIC/LDO and TCPC code ranges. For example, the
PMU reg-read/write/update/block wrappers are at `0xffffff80088e8c58`,
`0xffffff80088e8d28`, `0xffffff80088e8e08`, `0xffffff80088e8ef0`, and
`0xffffff80088e8f9c`; TCPC accesses occur in the `mt6360_tcpc_init` and
`mt6360_init_alert_mask` bodies beginning at `0xffffff8008baef9c` and
`0xffffff8008bafc5c`. KALLSYMS and source names corroborate these bounded
ownership mappings.

The async API result is more precise than the prior source-only search:
`rt_asyn_regmap_reg_write` and `rt_asyn_regmap_block_write` have no incoming
code references to their CFI jump stubs in the saved database; the only code
references to their implementation bodies are the CFI stubs themselves.
`rt_asyn_cache_block_write` is different: its CFI stub is used from the RT
Regmap core's computed callback path. This indicates internal write-back/cache
dispatch but no observed factory driver caller of the exported async wrappers.
This remains a bounded saved-reference result; function pointers constructed
without recorded references, unresolved code, and generated-object parity are
not ruled out. No active source or device operation was made.

## Internal object offset cross-check — 2026-12-10

The prior bounded API notes left callback and cache-reload offsets unnamed.
Cross-correlating the factory `rt_regmap_block_read/write`, cache-sync,
cache-reload, unregister, and async-block-write bodies with the current active
`rt_regmap_device` declaration now maps selected fields: properties `+0x00`
(register count `+0x18`, map pointer `+0x10`, mode `+0x2c`), `rops +0x30`,
block-write callback `+0x38`, block-read callback `+0x40`, device `+0x48`,
client `+0x400`, semaphore `+0x408`, delayed work `+0x438`, cache-data array
`+0x4d0`, cached array `+0x4d8`, dirty bitmap array `+0x4e0`. `write_mode_lock`
`+0x420` is directly observed in factory `rt_block_write`, which passes that
address to the lock and unlock helpers; see
`rt-regmap-internal-block-write-image-function-20261210.txt`. The exact
evidence files and confidence limits are tabulated in
`rt-regmap-internal-field-offset-map-20261210.md`.

This supersedes only the earlier statements that the specific callback/cache
array offsets were not mapped. Full internal layout, remaining fields, total
size, and generated object/compiler parity remain open. No source/build/test/
device operation was performed.
