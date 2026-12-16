# Factory FunctionFS set_alt / endpoint-state reconciliation — 2026-12-05

## Evidence identity

This compares active reconstruction sources with the exact stock Image whose
SHA-256 is `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Decoded Image KALLSYMS place `ffs_func_set_alt` at
`0xffffff8008cf0fe0` (offset `0xc70fe0`) through the next function at
`0xffffff8008cf1378` (size `0x398`). `ffs_func_eps_disable` is
`0xffffff8008cf1c0c..0xffffff8008cf1cd0` (size `0xc4`). Exact instruction
listing: `ffs-func-set-alt-stock-disassembly-20261205.s` and
`ffs-func-eps-disable-stock-disassembly-20261205.s`. Symbol starts and nearby
FunctionFS symbols are in `functionfs-stock-kallsyms-20261205.txt`.

## Callback inputs and control flow

The factory callback follows the AArch64 ABI for
`ffs_func_set_alt(struct usb_function *f, unsigned interface, unsigned alt)`:
`x0=f`, `w1=interface`, `w2=alt`, and `w0` is the return value. The body
recovers `ffs_function` by subtracting its embedded `usb_function` offset
`0x38`, then obtains `ffs_data` at `ffs_function+0x10` (`f-0x28`). This matches
the active `ffs_func_from_usb()` container conversion and structure in
`f_fs.c`.

The observed branch sequence matches active `ffs_func_set_alt()`:

1. If `alt != UINT_MAX`, search the signed interface-number map for the
   requested low-byte interface. Missing entries return `-EDOM` (`-33`). The
   compiler has inlined `ffs_func_revmap_intf()`; its loop tests each signed
   short for nonnegative before equality, as in `f_fs.c`.
2. If a function is already active, call `ffs_func_eps_disable()` and clear
   `ffs->func` before processing the new state/alternate setting.
3. `FFS_DEACTIVATED` is state value 3. That branch changes the state to
   `FFS_CLOSING` (4), initializes/schedules `reset_work`, and returns
   `-ENODEV` (`-19`). Other states except `FFS_ACTIVE` (2) also return
   `-ENODEV`.
4. `alt == UINT_MAX` in the active state clears `ffs->func`, enqueues
   `FUNCTIONFS_DISABLE`, and returns zero.
5. Otherwise the callback stores the current `ffs_function`, enables each
   endpoint under the endpoint spinlock, and enqueues `FUNCTIONFS_ENABLE` only
   for a nonnegative result. The inlined `ffs_func_eps_enable()` loop sets the
   endpoint's `driver_data`, calls the endpoint-by-speed helper with alt 0
   (the optimized equivalent of active `config_ep_by_speed()`), calls
   `usb_ep_enable()`, records the endpoint and direction/isoc state in the
   matching epfile, wakes the FunctionFS waitqueue, and releases the lock.
   Errors retain the helper return code and follow the source's no-enable-event
   path.

The separately outlined Image `ffs_func_eps_disable()` takes the same
`ffs->eps_lock`, conditionally disables each non-null endpoint, clears the
epfile endpoint, performs the buffered-read drop synchronization, and releases
the lock. Its control loop and operations match active
`f_fs.c::ffs_func_eps_disable()`.

## Conclusion and limits

This closes the FunctionFS alternate-setting state machine and endpoint
enable/disable high-level branch flow against the active source, including
argument roles, `-EDOM`/`-ENODEV` exits, endpoint configuration/enable order,
and FunctionFS enable/disable event selection. Compiler-level instruction
parity is not asserted. The bind/descriptor body, endpoint-number allocation,
EP0/control-request behavior, mount/data lifecycle, and exact factory ConfigFS
function-link tree are still open. The stock capture's `sys.usb.config=adb`
and FunctionFS mounts alone do not prove which `ffs.*` links were active at
SET_CONFIGURATION. No build, test, flash, boot, reboot, or device operation
was performed.
