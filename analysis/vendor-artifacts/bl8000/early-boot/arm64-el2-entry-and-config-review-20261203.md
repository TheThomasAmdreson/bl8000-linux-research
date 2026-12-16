# ARM64 EL2 entry path and factory configuration alignment

## Evidence inputs

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; base `0xffffff8008080000`.
- `el2_setup`: KALLSYMS VA `0xffffff8009246008`, Image offset `0x011c6008`; preceding `stext` callsite is Image offset `0x01ba0004`.
- Active source: `sources/linux-4.19.191-stock-reconstruction/arch/arm64/kernel/head.S`.
- Saved config comparator: `build/stock-config-audit/.config`, SHA-256 `cddf37c99e29385c9186e38fc2abf67c157d33f4444f2dc3437f8da58d296a35`; corresponding full resolved comparison is `analysis/stock-vs-full-source-resolved-config-delta-20261130.tsv`. This is the repository's stock-config audit artifact, not a config blob extracted from the Image. Its `Compiler: GCC 10.3.0` header describes the config-generation build; do not confuse it with the factory Image's Clang 11 compiler banner.

## Exact Image behavior

LLVM MC decoding of the exact Image at `0x011c6008` shows:

1. `MSR SPSel,#1`, then `MRS x0,CurrentEL`; compare with `#8` (`EL2`).
2. Non-EL2 path writes the reset/endian value to `SCTLR_EL1`, sets `w0=0xe11` (`BOOT_CPU_MODE_EL1`), executes `ISB`, and returns.
3. EL2 path writes `SCTLR_EL2`, reads `ID_AA64MMFR1_EL1`, extracts bits 11:8 to detect VHE, selects the NVHE/VHE `HCR_EL2` flags, enables EL1 physical timers on the non-VHE path, clears `CNTVOFF_EL2`, and continues through GIC/debug/virtualization setup.

The emitted `MRS ID_AA64MMFR1_EL1` and VHE-dependent HCR selection prove that the factory Image was built with `CONFIG_ARM64_VHE` code present. The source in `head.S::el2_setup` contains the matching `#ifdef CONFIG_ARM64_VHE` branch and EL1/EL2 paths. The Image itself does not reveal the runtime `CurrentEL` value or the CPU's VHE feature value during attempt #103.

## Defconfig correction

Before this audit, `bl8000_initramfs_defconfig` explicitly disabled `ARM64_VHE`, although the saved stock config and resolved delta both say `y`. That would remove the VHE detection/HCR path present in the factory Image. It also disabled `UNMAP_KERNEL_AT_EL0`, while the saved stock config says `y`; the existing `setup_machine_fdt` review independently identifies a compiled PTE_NG permission branch associated with this option. The explicit `n` settings also contradicted the saved stock config for these architecture and early-memory selectors:

- ARM64 errata: `826319`, `827319`, `824069`, `819472`, `832075`, `843419`, `1024718`, `1463225`, `1542419`, and `858921`.
- Other architecture errata: Cavium `22375/23154/27456/30115`, FSL `A008585`, Hisilicon `161010101/161600802`, Qualcomm Falkor `1003/1009/E1041`, QDF2400 `0065`, and Socionext Synquacer pre-ITS.
- `HARDEN_BRANCH_PREDICTOR`, `HARDEN_EL2_VECTORS`, `ARM64_SSBD`, `ARM64_HW_AFDBM`, `ARM64_PAN`, `ARM64_LSE_ATOMICS`, `ARM64_UAO`, `ARM64_RAS_EXTN`, `ARM64_SVE`, `SUSPEND`, `STACKPROTECTOR`, `STACKPROTECTOR_STRONG`, `VMAP_STACK`, `SPARSEMEM_VMEMMAP`, and `ARM_ARCH_TIMER_EVTSTREAM`.

Those explicit disabled entries are now enabled in the active defconfig to match the saved stock config. A read-only comparison of these listed families finds no remaining explicit defconfig mismatch against that artifact. The active defconfig has since been resolved through Kconfig in `/tmp/bl8000-stock-reconstruction-config-audit`; the reviewed settings, including `ARM64_VHE` and `UNMAP_KERNEL_AT_EL0`, resolve as selected. This checks Kconfig dependencies for that temporary result, not factory config parity; full config/source closure and binary parity remain open. Other differences across the full config have not been closed by this focused correction.

## Boot-audit limits

`el2_setup` handles both legal ARM64 entry levels, but the exact LK handoff `CurrentEL` for stock capture and #103 is unknown. This review proves the Image's static branches and aligns the candidate build options for the inspected architecture paths; it does not prove which branch ran. No build, test, boot, flash, reboot, or device operation was performed.
