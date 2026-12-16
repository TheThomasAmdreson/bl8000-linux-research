# Stock Image `usb_gadget_probe_driver()` WARN preamble

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Symbol: `usb_gadget_probe_driver`, VA `0xffffff8008cdd138`, Image offset `0x00c5d138`  
CFI entry: `0xffffff800925221c` (`usb_gadget_probe_driver.cfi_jt`) branches to the symbol.

## Observed entry sequence

The first 0x24 bytes save callee-saved registers, load the literal
`usb_gadget_probe_driver`, call `__warn_printk` at `0xffffff800822cd44`, and
execute `BRK #0x800`. Ordinary probe logic starts at `0xffffff8008cdd15c`.
Both the ConfigFS UDC store (`0xffffff8008cd5e78`) and
`usb_composite_probe()` (`0xffffff8008cd4070`) call the symbol entry directly.

## Interpretation against the reconstructed 4.19 arm64 sources

`0x800` is `BUG_BRK_IMM`, used by the arm64 `WARN` machinery. In the matching
4.19 source, `arch/arm64/kernel/traps.c::bug_handler()` asks `report_bug()`
for the trap type. For `BUG_TRAP_TYPE_WARN`, it does not die; it calls
`arm64_skip_faulting_instruction()` and returns handled. Execution resumes at
the instruction after BRK, exactly where the ordinary probe body begins.
The relevant local references are `arch/arm64/include/asm/brk-imm.h`,
`arch/arm64/include/asm/asm-bug.h`, and `arch/arm64/kernel/traps.c`.

Therefore this is not evidence that the probe entry is terminal or that
registration cannot succeed. The leading unconditional warning and its
message are a vendor delta from the active generic `core.c` source and must
be preserved/reconstructed; the probe implementation after the warning is
reachable under normal WARN handling. Exact Image `__bug_table` record at
Image offset `0x01f4f5e0` has relative bug-PC displacement `-0x012f2488`,
resolving to `0xffffff8008cdd158`, and flags `0x0901`. Bit 0 is
`BUGFLAG_WARNING`; the upper taint field is 9. This confirms that this BRK is
recorded as a warning in the factory image and will be skipped by the
matching handler. The most direct pseudocode reconstruction is
`WARN(1, "usb_gadget_probe_driver")`; this is now present at the start of the
active `core.c` reconstruction. It recovers the observed call, format and
ordering. The original vendor source text is unavailable, and byte-for-byte
compiler parity is not claimed without the selected compiler/configuration.

No build, test, boot, flash, or device operation was performed.
