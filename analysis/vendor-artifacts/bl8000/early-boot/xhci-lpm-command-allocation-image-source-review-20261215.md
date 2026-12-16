# Factory xHCI LPM command allocation — Image/source review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Caller: KALLSYMS `xhci_mem_init`, VA `0xffffff8008cbb31c`
- Call site: `0xffffff8008cbb798`; callee `0xffffff8008cb84e0`
- Retained raw listing SHA-256: `9d5c2ac310f72d7da97862137ae0b6fbde9744dd79a50ce099eace3adef65e2c`
- Retained pseudocode SHA-256: `5ed2a9b5b760dfa6eb5ec112e805da5faf80adad5325e6769e4498ab3cd57617`
- Active `drivers/usb/host/xhci-mem.c` SHA-256: `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`

The saved `xhci_mem_init()` Ghidra pseudocode, raw listing and KALLSYMS target map cover this call; no new export was needed.

## Checked branch

After programming CRCR, the Image calls factory `xhci_alloc_command_with_ctx` at `0xffffff8008cb84e0` with `(xhci, 1, flags)`, stores the returned pointer as `lpm_command`, and sends NULL to the shared `xhci_mem_init()` failure tail. On success it increments `cmd_ring_reserved_trbs` by one. The argument value 1 selects allocation of a completion object in the active callee signature.

Active `xhci_mem_init()` at `drivers/usb/host/xhci-mem.c:2739–2747` makes the same call as `xhci_alloc_command_with_ctx(xhci, true, flags)`, applies the same NULL-to-`fail` branch and increments `cmd_ring_reserved_trbs` only after success. This is bounded caller/argument/error-branch correspondence. The internals of `xhci_alloc_command_with_ctx()` are outside this particular callsite comparison.

## Limits

This does not prove command/completion/context allocation success, LPM command execution, or xHCI startup. It does not establish runtime use of the reserved TRB. No discrepancy/source patch; no build, test, generated config, device access, boot, or flash.
