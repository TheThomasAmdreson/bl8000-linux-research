# Factory MTU3 gadget stop callback — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
KALLSYMS: `mtu3_gadget_stop`, Image offset `0x00c2a114`, VA
`0xffffff8008caa114`.  
Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_gadget.c`.

## Evidence and coverage

The saved corrected Ghidra project was read with Ghidra 12.2 using
`-readOnly -noanalysis`. Its RAM block begins at `0xffffff8008080000`, which
maps Image offset `0x00c2a114` to VA `0xffffff8008caa114`. Ghidra has no
Function object at this KALLSYMS entry. A bounded raw-instruction and
ReferenceManager export was therefore used; no function was defined and no
analysis database write was made.

- Raw instructions: `mtu3-gadget-stop-image-instructions-20261214.s`, SHA-256
  `a8086ece285609eb0ea8d7888b229f1babb59f884e895899656093e71d36f9a8`.
- Recorded xrefs and direct control transfers:
  `mtu3-gadget-stop-image-xrefs-20261214.tsv`, SHA-256
  `09ff497c026c79bd35c570dee5d09de185a4789a487582124e9b72742b3dfbf7`.
- Pseudocode: unavailable because the project has no Function object at this
  address. The raw body and xrefs are present. No data table is needed to
  interpret the body; the callback-table assignment is covered by
  `mtu3-gadget-setup-source-review-20261202.md` and
  `usb-gadget-workqueue-abi-review-20261202.md`.

The entry refs include the CFI thunk `0xffffff800926382c` and data at
`0xffffff80092cdfe8`. The existing table review identifies the `udc_stop`
slot at `usb_gadget_ops +0x50` as the callback to this thunk.

## Image control flow

The factory body starts at `0xffffff8008caa114`; the saved branch graph reaches
its return at `0xffffff8008caa1f8`, with cold debug/CFI blocks through
`0xffffff8008caa250` returning to the same body. The next separate
function-like prologue begins at `0xffffff8008caa254`.

The callback converts `usb_gadget *` to `mtu` by subtracting `0xa0`, takes
`mtu->lock` with IRQ save, and performs the `stop_activity()` sequence:

1. If gadget speed is UNKNOWN, it suppresses the disconnect callback; if speed
   is known, it stores UNKNOWN and retains the installed driver pointer.
2. If `softconnect` at `mtu+0x5ac` bit 4 is set, it clears the bit and calls
   `mtu3_dev_on_off(mtu, 0)` at `0xffffff8008ca57e4`.
3. It calls factory `mtu3_nuke_all_ep(mtu)` at
   `0xffffff8008ca9398` while holding the controller lock.
4. If a disconnect callback remains, it unlocks, performs the CFI-checked
   indirect call with `&mtu->g` (`mtu+0xa0`), then reacquires the lock.
5. It clears `mtu->gadget_driver`; when `dr_mode == USB_DR_MODE_PERIPHERAL`
   (enum value 2), it calls `mtu3_stop(mtu)` at `0xffffff8008ca5f40`.
6. It restores the saved IRQ lock state, calls `synchronize_irq(mtu->irq)` at
   `0xffffff80082adbd8`, and returns zero.

## Source comparison and correction

Before this review, active `stop_activity()` duplicated the endpoint drain as
`nuke(ep0)` plus an IN/OUT loop. The Image instead makes the direct call in
step 3. Active `mtu3_nuke_all_ep()` performs that same EP0 and endpoint loop,
with `-ESHUTDOWN` passed to each `nuke()`, under the caller-held lock. Replaced
the duplicate loop in `stop_activity()` with `mtu3_nuke_all_ep(mtu)` and
removed the now-unused local loop index. The adjacent speed, softconnect,
disconnect callback, driver-clear, peripheral-only stop, unlock and IRQ-sync
branches match the Image at bounded source-semantic scope.

Active source change is limited to this helper call in `mtu3_gadget.c`.
Updated source SHA-256:
`75c5b0229e438d30ecd45a336954fe7a3d778a85728bd7b45087596b46dfd087`.
The callback is an unregister/stop path; the factory evidence does not place
it on the successful `mtu3_probe()` startup route. No claim is made that UDC
stop ran during any specific boot.

## Limits

This verifies the selected `udc_stop` body and its endpoint-drain call at
bounded static scope. Ghidra pseudocode was unavailable; conclusions above
come from raw instructions, recorded refs, the Image KALLSYMS identity, and
the active helper bodies. It does not prove runtime callback invocation,
compiled-object parity, #103 state, ACM enumeration, or watchdog behavior. No
build, test, config generation, device action, boot, or flash was performed.
