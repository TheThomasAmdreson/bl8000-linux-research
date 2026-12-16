# Factory CFI module lifecycle integration — Image/source review (2026-12-15)

## Evidence identity

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Active reconstruction `kernel/module.c` SHA-256:
  `feebfbe7243a41043f498b0e3c49ebc0b6e08b73bbeffd9ecfea01f421b41fcd`.
- Active `include/linux/module.h` SHA-256:
  `fcfebe0a582257f40a44e2a70e59ab7a22fe3f156f1f4023d8ce38d12d120837`.
- Generic Xiaomi Ruby `kernel/module.c` SHA-256:
  `5c69ba10b576f0ce314a916877605f62b3ba2f0b1d3c74319800e1fcb338ccbd`;
  repository commit `914ba8403bb3a957ed37b99dcecdbafce9d16121`.
- Factory caller windows and KALLSYMS identities are retained in
  `cfi-module-add-callsite-windows-ghidra-readonly-20261215.log` and
  `cfi-module-add-callers-kallsyms-lookup-20261215.txt`.

## Factory Image observations

The saved caller window identifies the load-side caller as exact KALLSYMS
`load_module`. At `0xffffff80082f2a74`, it calls `update_shadow` at
`0xffffff80083728f8`; preceding instructions place the add callback address
`0xffffff8008372ab8` in x3, module min/max values in x1/x2, and the module
pointer in x0. A preceding bit-test branch can skip this block; the bit's
source-level meaning is not established by this window.

The free-side caller is exact KALLSYMS `free_module`. At
`0xffffff80082eff50`, it calls `update_shadow` with callback address
`0xffffff8008372b68` in x3, min/max values in x1/x2, and module pointer in
x0. The callback bodies and wrapper selection are separately documented in
`cfi-shadow-callbacks-image-source-review-20261215.md`.

These are static callsite facts in the factory Image. They do not prove that a
module was loaded, that either branch executed, or that a shadow allocation
succeeded at runtime. The retained windows bound callback selection and call
arguments; they do not prove the full ordering relative to every neighboring
module lifecycle operation.

## Follow-up — checker discovery and shadow-registration gate

The saved full `load_module` pseudocode (`cfi-load-module-ghidra-export-20261215.txt`, SHA-256
`ff596c1e0e633fd7e2c8199536832f7373594ff9b0f2c929cbe00d72cbaefbd8`) and focused raw
window (`cfi-load-module-cfi-condition-window-ghidra-20261215.txt`, SHA-256
`0debcb77443a0ba1af9db361b351e40f40041a45d1b1ebb68f8c0a0f4e2c48e1`) close another part
of the load-side path. Factory `load_module` scans the module's symbol table for
the literal `__cfi_check`, selects the associated symbol value when found, and
stores that pointer at module offset `+0x108`. If no matching symbol is found,
it stores zero. This matches the callback's use of the checker pointer at
`mod+0x108` documented in `cfi-shadow-callbacks-image-source-review-20261215.md`.

After the store, the Image decrements the current task's preemption counter.
When it reaches zero and `TIF_NEED_RESCHED` is set, the Image calls
`preempt_schedule()` and branches back to the instruction that calls
`update_shadow(module,min,max,add_module_to_shadow)`. This is a scheduling
point before shadow registration, not a gate that skips registration.

This mapping is supported by several independent details: Ghidra's full
function pseudocode identifies the pointer as `sp_el0`; arm64 `current.h`
defines `sp_el0` as the current `task_struct`; the exact factory config has
`CONFIG_ARM64_SW_TTBR0_PAN=y`, which places `thread_info.preempt_count` at
offset `+0x18`; `thread_info.h` defines flag bit 1 as `TIF_NEED_RESCHED`; and
KALLSYMS identifies the branch target `0xffffff800923c868` as
`preempt_schedule`. The active `preempt_enable()` /
`__preempt_count_dec_and_test()` expansion under `CONFIG_PREEMPT=y` performs
the same decrement, zero test and reschedule-flag check. This closes the
branch meaning at source/macro scope; it does not prove a runtime reschedule
or module load.

The active `struct module` still lacks a field corresponding to the confirmed
factory checker slot at `+0x108`, and active `kernel/module.c` still lacks the
observed lifecycle integration. This strengthens the source-closure finding;
it does not identify a safe patch because the matching CFI runtime, module
layout and Android 4.19 build implementation are still absent. No source patch
or runtime module-load claim is made.

## Active-source comparison

The active reconstruction has no `cfi_init`, `cfi_cleanup`, `cfi_module_add`,
or `cfi_module_remove` integration in `kernel/module.c`; its `struct module`
definition has no `cfi_check` field. In the active source,
`post_relocation()` at lines 3442–3455 calls `add_kallsyms()` and then
`module_finalize()` without CFI initialization. `free_module()` at lines
2199–2250 sets the module unformed, runs module/architecture cleanup, removes
it from RCU lists and waits for synchronization, then frees layouts; there is
no CFI-shadow removal call. This is a confirmed source-closure gap relative
to the observed factory callsites.

The Xiaomi Ruby tree provides a generic comparator: its `post_relocation()`
calls `cfi_init()` between `add_kallsyms()` and `module_finalize()`, while
`free_module()` calls `cfi_cleanup()` after the list synchronization and
before freeing module layouts. Its `cfi_init()` resolves the module's
`__cfi_check`, stores it in the module and invokes `cfi_module_add()`;
`cfi_cleanup()` invokes `cfi_module_remove()`. This resembles the factory
callsite behavior but is not evidence that Xiaomi's exact implementation or
ordering is BL8000's source.

No source patch is made. The missing integration depends on the absent CFI
runtime, module field/layout and authenticated Android 4.19 compiler/build
support; adding isolated calls or a donor field would be incomplete and could
change module layout. No build, test, generated config, device operation, boot
or flash was performed.

## Next static step

Keep the factory-proven module CFI integration as a required source-recovery
item. Continue with the next source-verifiable boot-critical checklist edge;
resolve the exact Android 4.19 CFI/ThinLTO implementation only when source
provenance can be established. Static audit only.

## Source reconstruction update — 2026-12-16

This addendum supersedes the earlier "No source patch" status below.
The previously absent CFI runtime and module hooks are now present in the
active reconstruction:

- `sources/linux-4.19.191-stock-reconstruction/kernel/cfi.c` restores the
  shadow-table update, add/remove callbacks, slowpath module lookup, kernel
  checker fallback, and enforcing failure path. Its behavior was reviewed
  earlier against the factory Image functions `update_shadow`
  (`0xffffff80083728f8`), `add_module_to_shadow`
  (`0xffffff8008372ab8`), `remove_module_from_shadow`
  (`0xffffff8008372b68`), `__cfi_slowpath`
  (`0xffffff8008372bc8`), and `__cfi_check_fail`
  (`0xffffff8008372d08`). Exact Image SHA-256 remains
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- `include/linux/cfi.h`, `include/linux/module.h`, `kernel/module.c`, and
  `kernel/Makefile` now define the checker type/API, place `cfi_check` after
  `num_syms`, register shadow state after module kallsyms setup, remove it
  after module-list RCU synchronization, and link `cfi.o` under
  `CONFIG_CFI_CLANG`.
- The factory load path stores `__cfi_check` at `module+0x108`. Under the
  embedded config and active `struct kobject`'s four 64-bit Android KABI
  reserves, the source layout places the new pointer at `+0x108` when inserted
  after `num_syms`. This is source-layout arithmetic tied to the captured
  config, not a compiler/DWARF proof.
- Runtime algorithms and module integration are reconstructed from observed
  factory behavior and compared with generic Xiaomi Ruby 4.19 code. Xiaomi is
  a comparator, not BL8000 provenance. The exact relative ordering among every
  neighboring factory module-loader/free operation is not established by the
  saved bounded caller windows.

## ThinLTO/CFI build-source recovery continuation — 2026-12-16

The active tree now also contains a generic Android 4.19 ThinLTO/CFI build
path candidate: `arch/Kconfig` declares LTO/ThinLTO/CFI options;
`arch/arm64/Kconfig` selects the two LTO capability flags; `init/Kconfig`
detects LLD; the top-level `Makefile` applies ThinLTO and CFI flags; and
`scripts/Makefile.build`, `scripts/Makefile.modpost`, `scripts/mod/modpost.c`,
`scripts/mod/Makefile`, and `scripts/module-lto.lds.S` restore bitcode archive,
module-link, `.lto` suffix, CFI section-check, and module-linker-script paths.
`kernel/Makefile` disables CFI instrumentation for `cfi.o` itself.

Factory evidence supports the required features and constraints: embedded
config SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`
selects `CONFIG_CLANG_VERSION=110001`, `CONFIG_LD_IS_LLD=y`,
`CONFIG_LTO_CLANG=y`, `CONFIG_THINLTO=y`, `CONFIG_CFI_CLANG=y`,
`CONFIG_CFI_CLANG_SHADOW=y`, with permissive mode unset. Factory Image
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35` stores
the checker at `module+0x108`; its shadow callback rejects a non-page-aligned
checker, while the recovered module linker script places `.text.__cfi_check`
first on a page boundary. That corroborates this linker-script purpose at
semantic level; it does not identify this exact script as BL8000 provenance.

The implementation source for these generic build pieces is Xiaomi Ruby
commit `914ba8403bb3a957ed37b99dcecdbafce9d16121`, used only as a 4.19
implementation comparator. Neither that source revision nor its precise
compiler flag set is authenticated as BL8000's. The exact Android Clang 11.0.1
and LLD binaries used for the Image are also not presently tied to a verified
toolchain artifact. The CFI/ThinLTO source row therefore remains Partial;
do not infer compiled parity. Remaining source review includes feature-specific
CFI name handling in `kernel/kallsyms.c` and a bounded audit of any remaining
LTO/CFI build exceptions. No build, test, generated config, device action,
boot, or flash was performed.

Current core source SHA-256 values:

- `kernel/cfi.c`: `7d00878754efe69eb564a0f13346a828c1492cd963504c5c1ecdcb9941f03455`
- `include/linux/cfi.h`: `b35d65f163169ce83e9c7fc79d6b078f0d903626a6aaad425c64c030cf547fba`
- `kernel/module.c`: `5e514bcd1e4fb323f9e16e570a7d7051b428aa93950362e9766fe6c9d6c0a99b`
- `include/linux/module.h`: `ed5d927122d90ad8e4e54dd620bef2205631865fcf9518b3787f851b5cd7fbed`
- `Makefile`: `a9daac82a2c315c3568d7208ffc6271e0dfe889b9996b486932c1d18f5d5297c`
- `arch/Kconfig`: `b79bb0feba6e34b9f82fc015e04adaf84e90d29f153b6d57a0efe7a6cb8a5130`
- `scripts/Makefile.build`: `53e78566b013406d6ed373b768ef6755f4fdba18df076bb2c3620c7084901fe6`
- `scripts/Makefile.modpost`: `eca4cb2b1511c8f4e16c8a8b1783e4ff569bd58cc1df33834663552f257a0043`
- `scripts/module-lto.lds.S`: `5566ca026afa2f5df7ca6435f2c530868b1337d5b8d8411f364194293d6940d3`

`git diff --check` passes. No build, test, generated config, device action,
boot, or flash was performed.
