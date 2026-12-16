# Factory xHCI mem-init success tail — function-wake notification bit

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- KALLSYMS symbol: `xhci_mem_init`, VA `0xffffff8008cbb31c`
- Checked Image range: `0xffffff8008cbc8a0..0xffffff8008cbc8d8`
- Retained raw listing SHA-256: `9d5c2ac310f72d7da97862137ae0b6fbde9744dd79a50ce099eace3adef65e2c`
- Retained Ghidra pseudocode SHA-256: `5ed2a9b5b760dfa6eb5ec112e805da5faf80adad5325e6769e4498ab3cd57617`
- Active `drivers/usb/host/xhci-mem.c` SHA-256: `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`
- Active `drivers/usb/host/xhci.h` SHA-256: `296851de6cfcc4bc81fc7e54ddf014840553786df226647732eb51701db10bbf`

Saved raw instructions and Ghidra pseudocode cover this success tail; no new export was needed.

## Checked operation

At the successful end of factory `xhci_mem_init()`, the Image reads the device-notification register at `op_regs + 0x14`, preserves bits 16–31, clears bits 0–15, sets bit 1, writes the register, then returns zero. The low/high masks in the instructions are `0xffff0000` and `0x2`; the load/store barriers are present.

Active `xhci_mem_init()` at `drivers/usb/host/xhci-mem.c:2783–2787` reads `op_regs->dev_notification`, clears `DEV_NOTE_MASK` (`0xffff`), sets `DEV_NOTE_FWAKE`; active `xhci.h:260–265` defines that as bit 1 (`ENABLE_DEV_NOTE(1)`). The source write therefore has the same preserve-upper/replace-low-field behavior. This register is in the operational-register block. It is distinct from the earlier `db_off` read at offset `+0x14` in the *capability-register* block; the equal offsets have different bases and meanings.

## Limits

This verifies the static success-tail register transformation and return path. It does not show the value read from hardware, successful earlier event-ring/port setup on a boot, emitted wake events, or runtime USB behavior. No mismatch or source patch. No build, test, generated config, device access, boot, or flash.
