# Syscon regmap core initialization: factory Image/source review

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Evidence identity

The saved Ghidra export for the unnamed factory Image function at
`0xffffff80088a6e18` spans `0xffffff80088a6e18..0xffffff80088a79f7`; its
SHA-256 is `ccfa4cea51ca520939e31eb50919f01bfb45d445bb835c0ad9dbcabeeedb18b3`.
It is the callee of `__regmap_init_mmio_clk()` in the saved
`regmap-init-mmio-image-export-20261211.txt` and has the six-argument shape and
control flow of Linux `__regmap_init()`. The Image symbol table in the current
selected-symbol excerpt does not independently label this address, so the
name attribution is call-site/signature/source-semantic, not a KALLSYMS name.

| Source/evidence | SHA-256 |
|---|---|
| active `drivers/base/regmap/regmap.c` | `da82389c001ee9f9dab8188b381c24b11310a99b9715f7ab893d9c16d396b394` |
| active `drivers/base/regmap/regmap-mmio.c` | `ba56416a0dd8fd91fb3872ebbe71121588f74fdeedc67d7b54a6a4c3e788cfa1` |
| active `drivers/base/regmap/regcache.c` | `07de4155b822ce728e145ac6bc71b4a29a240f722377bb90ff9d4b38f94a8039` |
| active `arch/arm64/include/asm/io.h` | `d5013b5eb8a3a607229b6920c1f3aaa1ec07b33a8856b2a817a358cab06a3ede` |
| exact factory autoconf snapshot | `905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb` |

The active syscon caller is in `drivers/mfd/syscon.c`; the previous report
`syscon-node-regmap-image-source-review-20261211.md` records its Image flow and
DT-dependent inputs. The factory config has `CONFIG_REGMAP=y`,
`CONFIG_REGMAP_MMIO=y`, `CONFIG_MFD_SYSCON=y`, and `CONFIG_HWSPINLOCK` off.

## Syscon-specific inputs

The syscon config is copied from a static initializer with 32-bit register and
value widths and stride 4. The captured saved live DT has no endian or
`reg-io-width` override for TOPCKGEN or IFRAO, so those saved inputs leave
`val_format_endian` at default and yield 32/32/4. The syscon passes a NULL
`struct device` and NULL clock ID to the MMIO regmap initializer. Exact #103
FDT identity is still unproven.

## Bounded Image/source parity for `__regmap_init()`

The Image's initialization and success path agrees with active
`drivers/base/regmap/regmap.c:657-1145` for the syscon inputs:

1. A NULL config returns `-EINVAL`; map allocation failure returns
   `-ENOMEM`. The function allocates and zeroes the map, copies or duplicates
   relevant config values, and selects callbacks/locking.
2. With no custom lock and `regmap_mmio.fast_io=true`, it initializes the
   spinlock and lock/unlock callbacks and selects `GFP_ATOMIC` for map buffers.
   This identifies the syscon regmap's locking model; no runtime lock behavior
   is claimed.
3. The MMIO bus has direct `reg_read`/`reg_write` callbacks and no generic
   `read`/`write` callbacks. The Image follows the source branch for a bus
   missing either generic callback: installs `_regmap_bus_reg_read` and
   `_regmap_bus_reg_write`, clears deferred caching, and skips generic register
   format initialization. Thus this syscon path does not allocate `work_buf`
   or use the formatted bus read/write path.
4. It initializes range-tree/list/waitqueue state. The syscon config has no
   ranges, so the range-node allocation/validation loop has zero iterations.
5. Zero-initialized `cache_type` is `REGCACHE_NONE`. The Image calls the
   regcache initializer and then, because `dev == NULL`, calls the debugfs
   initialization path rather than device attachment. Active `regcache_init()`
   for `REGCACHE_NONE` sets `cache_bypass` and returns success.
6. On success it returns the map. The error branches release range/work/name/
   map allocations and return the recorded error, in agreement with the
   source's cleanup labels at this bounded level.

The Image has a sizeable generic format/range branch because this is the
shared regmap core. For this syscon caller, the direct-callback branch skips
the format selection; ranges are absent. The above is therefore a caller-
specialized parity conclusion, not proof that every generic `__regmap_init()`
branch matches source.

## Selected 32-bit MMIO callback path

In `regmap_mmio_gen_context()`, val_bits 32 and little-endian select the
index-3 table entries (byte offset +24) from the callback tables at
`0xffffff8009a9bb98` (read) and `0xffffff8009a9bbd8` (write). Saved pointer
bytes resolve through CFI entries `0xffffff8009268c90` and
`0xffffff8009256f3c` to instruction bodies `0xffffff80088b01a4` and
`0xffffff80088b01c4`. The read body performs `regs + zero-extended reg`, a
32-bit load, `dsb ld`, then the value-dependent `eor/cbnz` control dependency;
this matches `readl()`/`__iormb()` in ARM64 `io.h`. The write body performs
`dsb st`, `regs + reg`, and a 32-bit store, matching `writel()`/`__iowmb()`.
Raw pointer bytes, CFI branch instructions, and exact callback instruction
ranges are saved alongside this report. Function bodies lack standalone
KALLSYMS labels; their identities are established through the selected
callback table and CFI branch targets.

## Still open

- The syscon-specific `regmap_read/write()` wrapper, internal operation, direct
  bus wrapper and MMIO callback chain now have a bounded review in
  `regmap-operation-path-image-source-review-20261211.md`. Regmap operations
  for other bus types and all generic cache/range branches are not closed.
- The exact #103 final FDT, syscon resource mapping success, provider probe
  success, and USB clock operation/runtime parent remain unproven.
- The downstream MTU3 supplier/defer graph and LK watchdog/FDT attribution
  remain open in the boot-critical checklist.

No kernel source/config change, build, test, config generation, phone
operation, or flash was performed.

## Next-call evidence retained

The exact Image internal operation bodies have now been exported for follow-up:

| Internal function | Image VA | Saved export | SHA-256 |
|---|---:|---|---|
| `_regmap_read` | `0xffffff80088aa77c` | `regmap-read-internal-image-export-20261211.txt` | `aa0d287d085394c0e0724c5cc20451f5906e807b854a35609304a948766c577e` |
| `_regmap_write` | `0xffffff80088a8670` | `regmap-write-internal-image-export-20261211.txt` | `364213b4c33e482948c97fcb0af02c82e6a2f2cb1a807024c309b42458f9595c` |

Initial bounded flow cues for the syscon-created map: both select the callback
context from whether `map->bus` is present; read bypasses cache lookup when the
cache-bypass byte is set, returns `-EBUSY` for cache-only, applies readable
checks, dispatches through the stored read callback, and runs post-read hooks
on success. Write checks max/access ranges, handles bypass/cache-only, and
dispatches through the stored write callback. Image also contains notifier/
trace-hook machinery not yet fully mapped to the active tree's tracepoint and
cache helpers. These observations are not a completed source-parity claim.
That next step was continued in `regmap-operation-path-image-source-review-20261211.md`:
API lock/alignment wrappers, direct regmap bus wrappers, static MMIO bus
callback pointers, clockless MMIO wrappers and callback flow were resolved for
the syscon path. The Image's trace/observer listener internals and unrelated
regmap branches remain bounded/partially open; see that report for limits.
