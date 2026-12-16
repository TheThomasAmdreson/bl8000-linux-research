# Factory Clang, ThinLTO and CFI source-closure gap — 2026-12-15

## Finding

The exact factory `vendor-4.19.Image` embeds a configuration selecting Clang
and LLD, ThinLTO, and Clang CFI. The active reconstruction tree has neither
those selectors in `bl8000_initramfs_defconfig` nor matching declarations in
its Kconfig files; a source-tree search also found no matching LTO/CFI build
rules under `Makefile`, `*.mk`, and `Kconfig*`. This is a confirmed gap in
reconstructing the factory build configuration and instrumentation. It is
not evidence that a non-CFI kernel necessarily fails to boot.

## Factory evidence and provenance

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Retained embedded config:
  `factory-image-ikconfig-embedded-20261215.config`, SHA-256
  `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.
- The saved audit checkpoint records that this exact config is byte-identical
  to the output of active `scripts/extract-ikconfig` for that Image. The
  extraction script SHA-256 is
  `473ffa2fa199f6d450b19221e816e7ced5aed6b84eb0ab20b96e4ce148c33a1d`.
- Embedded config lines 7–12 identify Android Clang 11.0.1, build
  `6443078 based on r383902`, LLVM revision
  `b397f81060ce6d701042b782172ed13bee898b79`, and set
  `CONFIG_CC_IS_CLANG=y`, `CONFIG_LD_IS_LLD=y`,
  `CONFIG_CLANG_VERSION=110001`.
- Lines 600–609 set `CONFIG_LTO=y`,
  `CONFIG_ARCH_SUPPORTS_LTO_CLANG=y`,
  `CONFIG_ARCH_SUPPORTS_THINLTO=y`, `CONFIG_THINLTO=y`,
  `CONFIG_LTO_CLANG=y`, `CONFIG_CFI=y`, `CONFIG_CFI_CLANG=y`, and
  `CONFIG_CFI_CLANG_SHADOW=y`; `CONFIG_LTO_NONE` and
  `CONFIG_CFI_PERMISSIVE` are unset.

## Active-tree comparison

Active target defconfig:
`sources/linux-4.19.191-stock-reconstruction/arch/arm64/configs/bl8000_initramfs_defconfig`,
SHA-256 `fef699b525eedb91d974666a8ec4435da12557f23a87ecec04c7b2d693424d24`.
It has no compiler/LTO/CFI selectors. Active `arch/Kconfig` (SHA-256
`9f16aba044bde42abbc48b3eee1c4924721940f6d07b1026dbe8a6dd3505a89f`),
`arch/arm64/Kconfig` (SHA-256
`8dfbc771311422789d57cdee6a0cdb354289b14060f912a5ac0de86084dd2c80`), and
top-level `Makefile` (SHA-256
`5ef6e95f233352b8119146d7ad22c0cf5e0272f21bc47c867c849c250ac5c5a6`) were
searched for the factory LTO/CFI Kconfig symbols and relevant build selectors;
no kernel declarations/rules were found. Incidental `-flto` flags in host-tool
test Makefiles do not provide kernel LTO support. In particular, adding only
`CONFIG_LTO_CLANG=y` or `CONFIG_CFI_CLANG=y` to the defconfig would not restore
their behavior when the active Kconfig/build machinery is absent.

## Disposition and limits

No source or defconfig edit is made: the required Android 4.19 support is a
coherent compiler/Kconfig/linker/runtime change, and the available nearby
Xiaomi source is not authenticated as BL8000's implementation. Recover and
compare that support from factory-provenance source/build artifacts (or
factory Image behavior plus an identified Android common 4.19 revision)
before porting it. Relevant follow-up includes Kconfig capability/select
logic, Clang/LLD and ThinLTO compile/link rules, CFI instrumentation and
runtime/shadow initialization. Verify each component against factory
Image/KALLSYMS and trusted source provenance before changing the active tree.

For a map of the generic implementation only, the local Xiaomi
`ruby-s-oss` worktree at commit
`914ba8403bb3a957ed37b99dcecdbafce9d16121` (2023-02-23, Redmi Note 12 Pro)
contains related pieces in `arch/Kconfig`, `arch/arm64/Kconfig`, top-level
`Makefile`, `kernel/Makefile`, `kernel/cfi.c`, `include/linux/cfi.h`, and
`include/linux/compiler-clang.h`. For example, its arm64 Kconfig selects LTO
capabilities, its top-level Makefile supplies ThinLTO/CFI flags, and
`kernel/cfi.c` implements CFI failure/shadow handling. This is a useful
component inventory and API/logic comparison, not proof that these revisions
match BL8000; none of those files were copied. The Xiaomi defconfig and
processor implementation are not used to infer BL8000 behavior.

This finding concerns exact build/config parity and CFI dispatch behavior; it
does not identify a runtime failure, prove a boot blocker, or authorize a
build/config generation. Static audit only; no build, test, config generation,
device operation, boot, or flash was performed.

## Active-source restoration update — 2026-12-16

The earlier "none of those files were copied" disposition is superseded.
Using the local Xiaomi Ruby 4.19 tree strictly as a generic Kbuild/API
comparator, the active tree now has candidate LTO/ThinLTO/CFI support in
`arch/Kconfig`, `arch/arm64/Kconfig`, `init/Kconfig`, the top-level
`Makefile`, `kernel/Makefile`, `scripts/Makefile`, `scripts/Makefile.build`,
`scripts/Makefile.modpost`, `scripts/mod/Makefile`, `scripts/mod/modpost.c`,
and `scripts/module-lto.lds.S`.

The candidate matches authenticated factory config requirements:
`LD_IS_LLD`, Clang 11.0.1, ThinLTO, strict Clang CFI, cross-DSO module CFI,
and CFI shadow. Image evidence independently establishes that each module's
`__cfi_check` address must be page-aligned: the `add_module_to_shadow` Image
body traps if it is not. The generic linker script puts `.text.__cfi_check`
first at a page boundary. This confirms the script's purpose, not its exact
factory provenance or all its layout details.

The imported generic source does not establish exact BL8000 build parity.
Remaining work includes comparing all relevant compiler/linker flags and
special-target exclusions with factory evidence, reviewing CFI-generated
symbol-name handling in active `kernel/kallsyms.c`, and identifying the exact
Android Clang 11.0.1/LLD toolchain artifact. The defconfig has not been
modified and no generated config or build was run. The row remains Partial.
The detailed source-restoration findings and hashes are in
`cfi-module-lifecycle-image-source-gap-review-20261215.md`.
