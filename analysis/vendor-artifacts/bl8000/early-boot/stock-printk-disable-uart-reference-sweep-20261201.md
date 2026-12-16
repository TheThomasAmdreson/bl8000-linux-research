# `printk_disable_uart` static reference sweep

Date: 2026-12-01  
Target: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Result

The exact Image has a `printk_disable_uart` BSS symbol at Image-relative `0x02067c20` (runtime `0xffffff800a0e7c20`) and two parameter descriptors named `disable_uart`, each with a distinct argument pointer. This establishes that the kernel parameter storage is real and separate from `printk_ctrl`.

A second, local instruction sweep was performed after REA's global `xrefs` query hit the client deadline. The available Image-derived ELF was disassembled with LLVM's AArch64 decoder, then decoded instructions were scanned for references formed from ADRP page `0x02067000` followed by an address calculation or load/store resolving to `0x02067c20`. No such direct sequence was found in the decoded listing. The nearby `console_unlock` code does address the same page, but forms offset `0xc1c`, not `0xc20`; this does not read `printk_disable_uart`.

This is evidence against an ordinary direct C load/store consumer in the scanned instruction patterns, and is consistent with a parameter retained for ABI/command-line compatibility whose value has no factory consumer. It is not a complete proof that no consumer exists: the listing came from a flat Image-derived ELF with no preserved original section ownership, the disassembler necessarily interprets non-code bytes as instructions, and the bounded pattern scan does not resolve every possible indirect/address-propagation form. Therefore retain the variable and parameter descriptor in the reconstruction; do not invent consumer behavior.

## Exact-address literal cross-check (2026-12-05)

A read-only byte scan of the exact SHA-pinned Image for the little-endian
64-bit pointer value `0xffffff800a0e7c20` finds two occurrences, at file
offsets `0x0133be88` and `0x01b94c50` (the Image load base is
`0xffffff8008080000`). The latter is the `arg` word at offset `+0x20` in
`__param_disable_uart`, whose descriptor begins at `0x01b94c30`; the observed
layout agrees with the active `struct kernel_param` fields (`name`, `mod`,
`ops`, permissions/level/flags, then `arg`). This is the expected parameter
registration pointer, not evidence that code reads the value.

The other occurrence sits in a contiguous pointer-data run beginning at
`0x0133be68`. Adjacent qwords point at several nearby BSS addresses, including
`0xffffff800a0e7c08..0xffffff800a0e7c28`, then at another global group. The
table's owner and consumer are not identified by this byte scan. It therefore
adds a data-reference candidate to the ledger but does not establish a
`printk_disable_uart` code reader or clear the indirect-use question. Keep the
variable and parameter, and retain the prior bounded xref/disassembly limits.

## Donor comparison boundary

The Xiaomi Ruby tree also declares `printk_disable_uart`, but text search finds no C read in its `kernel/printk/printk.c`, `drivers/tty/serial/8250/8250_mtk.c`, or legacy Mediatek UART C files; the legacy UART header only declares it. This is donor-only corroboration, not BL8000 evidence. Some legacy code is guarded by `CONFIG_MTK_PRINTK_UART_CONSOLE`, while the factory BL8000 config uses `CONFIG_PRINTK_MTK_UART_CONSOLE`, so that legacy path cannot be assumed active here.

## Next closure probe

The remaining stronger static probe is a target-specific Ghidra/REA reference query once the analysis provider can return results within its client deadline. The earlier `xrefs(0xffffff800a0e7c20)` call timed out after 450 seconds; it was not repeated unchanged. Until then, classify the storage and parameter descriptor as observed, and consumer presence/absence as unresolved with negative bounded-sweep evidence.
