# Factory MTU3 gadget `udc_start` callback — Image/source review — 2026-12-14

## Evidence identity

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Factory KALLSYMS names the function `mtu3_gadget_start$e942fe1a0e92e78cee604e2c023d008d` at `0xffffff8008caa05c`; its CFI thunk is `0xffffff800925564c`. The callback is selected by the `udc_start` entry in `mtu3_gadget_ops` at `0xffffff8009b147b0`, as recorded in `udc-bind-to-driver-source-review-20261202.md`. Read-only/no-analysis Ghidra raw instructions, pseudocode and entry references are retained in `mtu3-gadget-start-image-evidence-20261214.json`; symbol and target lookup is in `mtu3-gadget-start-kallsyms-targets-20261214.txt`. The prior full raw listing is `mtu3-gadget-start-stock-disassembly-20261202.s`.

## Checked callback behavior

Factory body range: `0xffffff8008caa05c–0xffffff8008caa113`. Active source SHA-256 for `drivers/usb/mtu3/mtu3_gadget.c`: `a91283d82512c400e0d506bc9e92ec76cae9fb2ee5abd3c3936aba92f57d4431`.

- The first gate loads the currently installed gadget-driver pointer (`gadget + 0x468`, equivalent to `mtu + 0x508`). If non-NULL, the Image logs `"%s is already bound to %s\n"` with the gadget name and current driver's embedded driver name, returns `-EBUSY` (`-16`), and makes no state changes. This matches the active `mtu3_gadget_start()` busy check.
- On the unbound path, the Image's optional dynamic-debug block logs `"bind driver %s\n"` using `driver->function`, then acquires `mtu->lock` via `_raw_spin_lock_irqsave()` (`0xffffff8009242ba8`). The corresponding active code calls `dev_dbg()` and `spin_lock_irqsave()`.
- While holding the lock, the Image stores the new driver pointer at `mtu + 0x508`, then clears bit 4 of the packed halfword at `gadget + 0x50c` (equivalent to packed state at `mtu + 0x5ac` after accounting for the embedded gadget's `+0xa0` offset), then checks `ssusb->dr_mode` at `ssusb + 0x128`. The active C statements assign `softconnect = 0` before `gadget_driver = driver`; these are independent fields protected by the same lock. Their observed machine-store order differs, which can arise from compiler reordering and does not by itself establish source mismatch or object-level parity.
- Only numeric mode 2 calls `mtu3_start(mtu)` (`0xffffff8008ca5a14`); active `USB_DR_MODE_PERIPHERAL` is enum value 2. Other modes skip this start call. The Image then releases the same lock with `_raw_spin_unlock_irqrestore()` (`0xffffff8009242cec`) and returns zero.

This matches active `drivers/usb/mtu3/mtu3_gadget.c::mtu3_gadget_start()` and `gadget_to_mtu3()` in `mtu3.h`: reject an existing binding, log, lock, set `softconnect = 0`, publish `gadget_driver`, conditionally start hardware for peripheral-only mode, unlock and return success. No source/control-flow discrepancy or patch was found. The independent-store ordering difference above is recorded as a compiler/object-parity limit, not hidden.

## Boot-path interpretation and limits

This closes the controller callback's bounded source/control-flow edge when the UDC core invokes `udc_start` after the gadget driver's bind succeeds. It does not prove that ConfigFS/ACM was bound in a boot or that the callback ran. For the authenticated factory merged FDT, MTU3 `dr_mode` is `otg`; in that mode this callback stores the driver but does not directly call `mtu3_start()`. The separately reviewed OTG role-switch transition and pullup path govern later start/stop behavior. Do not infer the callback's runtime reachability from this static comparison.

The Ghidra export has one exact-entry CFI-thunk call reference and one data reference; this is the recorded database reference set, not proof that no other computed references exist. No build, test, generated config, device action, boot, or flash was performed.
