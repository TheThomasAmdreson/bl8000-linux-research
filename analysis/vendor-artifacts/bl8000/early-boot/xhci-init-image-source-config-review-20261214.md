# Factory `xhci_init()` — Image/source/config review

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. Image
`xhci_init` is at `0xffffff8008cafe38..0xffffff8008caff07`; the next symbol is
`xhci_get_endpoint_index` at `0xffffff8008caff08`. Active source is the static
`xhci_init()` in `drivers/usb/host/xhci.c`, SHA-256
`4312e211dafc4c4566f029576243261e7e69d4467b35d2b7c499a17874c3dbb8`.

The saved read-only Ghidra 12.2 DEV export contains 52 instructions,
pseudocode and reference lists. It reuses the saved project without
re-import/reanalysis. See adjacent `.s`, `.c`, refs, KALLSYMS and
`ExportXhciInit.java`. The generic setup call edge is in
`xhci-gen-setup-image-source-review-20261214.md`.

## Checked control flow

Image selects the xHCI object for the primary/shared HCD, initializes the
spinlock, applies the Link TRB quirk when HCI version is `0x95` and the
`link_quirk` byte is set, then calls `xhci_mem_init(xhci, GFP_KERNEL)`. It
emits the completion debug trace and returns that function's result. The
active source has the same object selection, lock initialization, quirk test,
memory-init call, and return.

The source also contains an `xhci_compliance_mode_recovery_timer_quirk_check()`
after `xhci_mem_init()`. The factory function body ends immediately after the
completion trace and return; no DMI/timer callback is present in this bounded
body. In the active tree, `CONFIG_DMI` depends on `CONFIG_EFI`; with DMI
disabled, `include/linux/dmi.h` provides inline NULL/false stubs, allowing the
static quirk check to compile away. The retained active candidate config
`active-bl8000-defconfig-resolved-20261203.config` has `# CONFIG_EFI is not
set`, which implies DMI off for that candidate. That config is not proven to
be the exact factory build config, so this is a plausible compile-time
reconciliation, not authenticated factory-config proof. No source edit is
justified from the function body alone.

## Conclusion and limits

The emitted setup/init branch matches active source when the DMI-only
compliance timer condition is compiled out. The exact factory config
provenance remains an open audit item. `xhci_mem_init()` internals, compiled
object/layout parity, and runtime allocation results are outside this review.
No build, test, config generation, device access, boot, or flash was performed.

## 2026-12-15 factory-config provenance addendum

The exact factory Image embeds IKCONFIG. The Image SHA-256 was rechecked as
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
`IKCFG_ST` is at file offset `26406512`; `IKCFG_ED` is at `26442399`. The
gzip payload between the markers is 35879 bytes and decompresses to 161612
bytes. The retained config is
`factory-image-ikconfig-embedded-20261215.config`, SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.

That exact embedded config has `CONFIG_IKCONFIG=y`,
`CONFIG_IKCONFIG_PROC=y`, and `# CONFIG_EFI is not set`; it has no
`CONFIG_DMI=y` entry. Active `arch/arm64/Kconfig` defines `CONFIG_DMI` with
`depends on EFI` at lines 1354–1356. Therefore DMI is disabled in this
factory build, and the active source's DMI-only compliance-mode timer check
can compile to the inline false stub. This resolves the prior config
provenance uncertainty for the `xhci_init()` body comparison: the observed
absence of the DMI/timer branch in factory `xhci_init()` is consistent with
the exact Image-bundled config. It does not by itself prove compiled-object
identity or runtime xHCI startup. Static only; no build, test, device access,
boot, or flash.
