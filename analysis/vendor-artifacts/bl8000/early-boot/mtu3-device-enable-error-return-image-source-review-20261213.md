# MTU3 device-enable error return — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory caller: `ssusb_gadget_init`, KALLSYMS VA
`0xffffff8008ca67dc`; helper `mtu3_device_enable`, VA
`0xffffff8008ca5494`.  
Active source: `drivers/usb/mtu3/mtu3_core.c`, SHA-256
`f0abb108ca99f9b661a8fe0972c70dce96a5828d0b47fb3ddb8e51a9053a79f9`.

## Evidence reused

The saved Ghidra 12.2 read-only/no-analysis function export already contained
raw instructions, pseudocode, and direct references for `ssusb_gadget_init`:
`ssusb-gadget-init-ghidra-evidence-20261213.s`, `.c`, `.json`, and
`-xrefs.tsv`. The related bounded caller review is
`ssusb-gadget-init-source-review-20261202.md`; helper body/source behavior is
in `mtu3-device-enable-source-review-20261202.md`. No new Image export was
needed.

## Checked error edge

The expanded factory caller resets the device block, then calls
`mtu3_device_enable()` at `0xffffff8008ca6a38` with the `struct mtu3 *`.
`cbz w0` at `0xffffff8008ca6a3c` continues hardware initialization on success.
For nonzero return, the Image preserves the errno in `w23`, logs
`"device enable failed %d"`, and branches at `0xffffff8008ca6a58` to
`0xffffff8008ca6c30`. That block logs `"mtu3 hw init failed:%d"` and returns
the error. It bypasses the later `mtu3_hw_exit()` cleanup block at
`0xffffff8008ca6d6c`; on this edge the Image does not call
`mtu3_device_disable()` or free endpoint/QMU allocations, which have not yet
been allocated at this point.

Active `mtu3_hw_init()` performs the same reset and enable call at
`mtu3_core.c:823–829`, returning the original error immediately. Its caller
`ssusb_gadget_init()` logs `mtu3 hw init failed` and returns that error at
`mtu3_core.c:926–930`, before DMA-mask setup, IRQ request, wakeup enable, or
gadget setup. The later shared `mtu3_hw_exit()` path is reserved for failures
after hardware init succeeds (DMA-mask, IRQ, or gadget setup). This matches
the factory branch and avoids adding cleanup that the Image does not perform.

No source patch was indicated. This is a static error-path result; no runtime
clock-check failure, partial hardware state, or boot outcome is asserted. It
does not close the whole `ssusb_gadget_init()` body, MTU3 probe, or USB audit.
No build, test, config generation, device action, boot, or flash was performed.
