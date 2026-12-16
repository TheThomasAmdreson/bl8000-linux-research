# Factory GIC extension init — current worktree revalidation

Date: 2026-12-15  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Embedded config SHA-256: `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`  
Scope: revalidation of the early GIC-extension source slice against retained saved-project exports and exact config; no new Ghidra export.

## Current tree state

The earlier `gic-domain-registration-image-source-review-20261215.md`
recorded the extension as missing. Current worktree inspection shows it is
now present in untracked files:

- `drivers/misc/mediatek/ext_gic/mtk-gic-v3-extend.c`, SHA-256
  `18724899b76362a008cf0b4b0e5ea11e7ccdf4d113bc3584a275a35414188613`;
- `drivers/misc/mediatek/ext_gic/mt6853/plat_sw_mode.c`, SHA-256
  `5deb0da7a183ff5c6dd4c02701ab2ab9a01ed498e7e41e0e12d9c9a3f15188f4`;
- `include/linux/irqchip/mtk-gic-extend.h`, SHA-256
  `6b9a517b79a130b90a03a8614d8face6ba41024c5a0e1fddbcdf7acddcda31cf`.

Current Kconfig/Kbuild wiring sources `drivers/misc/mediatek/ext_gic/Kconfig`
and adds `ext_gic/` when `CONFIG_MTK_GIC_EXT=y`. The ext-gic Makefile selects
`mtk-gic-v3-extend.o` for `CONFIG_MTK_GIC_V3_EXT=y` and selects the
`$(CONFIG_MTK_PLATFORM)` subdirectory. The exact embedded config has
`CONFIG_MTK_GIC_EXT=y`, `CONFIG_MTK_GIC_V3_EXT=y`, `CONFIG_CPU_PM=y`,
`CONFIG_MTK_PLATFORM="mt6853"`, and no `CONFIG_MTK_SYSIRQ`; this selects
`mt6853/plat_sw_mode.c` and compiles out the optional polarity-register path.
The existing config/Kbuild inclusion is present in the current tree. No files
were edited in this revalidation.

## Image branches compared

The retained saved-project exports used are
`mt-gic-ext-init-ghidra-export-20261215.txt`,
`irq-sw-mode-init-ghidra-export-20261215.txt`,
`irq-sw-mode-cpu-hotplug-ghidra-export-20261215.txt`, and
`gic-sched-pm-notifier-ghidra-export-20261215.txt`. Factory symbol addresses:

| Factory function | Image VA / range | Current source | Bounded result |
|---|---|---|---|
| `mt_gic_ext_init` | `0xffffff8009c76ec8..0xffffff8009c76f97` | `mtk-gic-v3-extend.c:712–757` | Finds `arm,gic-v3`; maps distributor and redistributor indices 0/1; logs/returns `-EINVAL` on the same error-pointer branches; calls `irq_sw_mode_init`; computes `min(((GICD_TYPER & 0x1f) << 5) \| 0x1f, 0x3fb)`; logs success and returns zero. Match with captured config (`MTK_SYSIRQ` off). |
| `irq_sw_mode_init` | `0xffffff8008be7acc..0xffffff8008be7b8b` | `mtk-gic-v3-extend.c:685–710` | Checks support equals 1; finds/maps `mediatek,mcucfg` resource 0, but continues when absent; initializes lock, registers CPU-PM notifier, and requests dynamic CPU-hotplug state with label/callbacks matching the Image. Match at bounded control-flow scope. |
| `irq_sw_mode_support` | `0xffffff8008be7ca8..0xffffff8008be7caf` | `mt6853/plat_sw_mode.c:6–9` | Factory returns 1; active platform function returns 1. Match. |
| add/remove CPU callbacks | `0xffffff8008be79a4..0xffffff8008be7a37`; `0xffffff8008be7a38..0xffffff8008be7acb` | `mtk-gic-v3-extend.c:623–670` | Same support/base guards, lock, MCUCFG `+0xaa88` bit set/clear by `cpu & 31`, and zero return. Match at bounded semantic scope. |
| CPU-PM notifier | `0xffffff8008be7b94..0xffffff8008be7ca7` | `mtk-gic-v3-extend.c:659–679` | `CPU_PM_ENTER` clears the current CPU bit; `CPU_PM_EXIT` sets it; other events return `NOTIFY_OK` without register access. Active source matches. |

`drivers/irqchip/irq-gic-v3.c` calls `mt_gic_ext_init()` after GIC domain and
PPI setup when `CONFIG_MTK_GIC_V3_EXT` is enabled; current hash is
`77e2ebd3ba9a3966f9adfbc6b553f8d88aba30b94569beb1a80ca5de4982eb4d`.
Like the factory Image, the caller ignores the extension's return value.

## `WARN_ON` versus the Image breakpoint

The Image's negative CPU-hotplug registration branch calls `printk()` with the
warning marker and executes `brk #0x800`. The current source uses
`WARN_ON(ret < 0)`. This is not a mismatch: active arm64 `__WARN_FLAGS` emits
the BUG_BRK instruction with `BUGFLAG_WARNING`; `lib/bug.c::report_bug()`
classifies it as `BUG_TRAP_TYPE_WARN`, and arm64 `bug_handler()` advances past
the BRK and resumes. The factory branch is a warning trap, not an unconditional
fatal BUG. Current source evidence is in `arch/arm64/include/asm/bug.h`,
`include/asm-generic/bug.h`, `lib/bug.c`, and `arch/arm64/kernel/traps.c`.

## Conclusion and limits

The previously reported absence of the early GIC extension is superseded for
the current worktree: its config wiring and the checked init, software-mode,
CPU-hotplug and CPU-PM callback slices are now present and match the retained
factory Image at bounded source-control-flow scope. No source discrepancy or
patch was justified. The extension files are currently untracked; this report
does not claim they compile, have object parity, or are complete for every
header API consumer. Other extension functions and callers remain outside
this comparison. GIC-domain initialization opportunity precedes the USB
drivers statically, but no runtime IRQ-domain state, xHCI probe, or #103 result
is inferred. No build, test, config generation, device access, boot or flash
was performed.
