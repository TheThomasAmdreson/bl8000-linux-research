# Active `of_platform_populate()` correction against factory Image

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory function: `of_platform_populate` at VA `0xffffff8008e73320`, Image
offset `0x00df3320`.  
Saved raw listing: `of-platform-populate-stock-disassembly-20261202.s`, SHA-256
`b3ddd612601cdb4d2a517fdd9dd8985f0934339e50544c8ed110a85c677889d2`.  
Active source after correction:
`sources/linux-4.19.191-stock-reconstruction/drivers/of/platform.c`, SHA-256
`0f4db87ab09daa894b00cddb4e873f3ab747e64071a5c2a2cab41346f6e8eeb6`.

## Factory Image behavior

The ABI is `x0=root`, `x1=matches`, `x2=lookup`, `x3=parent`. A NULL root is
replaced with the `/` node; failure to resolve it returns `-EINVAL`. After
the debug messages, the Image calls
`device_links_supplier_sync_state_pause()` at `0xffffff800887e544`. It walks
the root's immediate children and invokes
`of_platform_bus_create(child, matches, lookup, parent, true)` for each child.
The helper's return value is ignored: the loop advances to the next child
regardless of that result. After the loop it calls
`device_links_supplier_sync_state_resume()` at `0xffffff800887e584`, sets
`OF_POPULATED_BUS` on the root, drops the root reference and returns zero.

KALLSYMS resolves both supplier-state calls at those exact addresses. In the
saved listing, `0xdf3378` is the pause call, the recursive helper call is at
`0xdf33a4`, the iteration tests the next-child pointer (not the helper's
return) at `0xdf33b8`, resume is at `0xdf33bc`, and the root flag update is at
`0xdf33c0`. The only observed error return is the missing-root `-EINVAL` at
`0xdf33e4`.

## Active-source discrepancy and correction

The active reconstruction previously assigned the child-helper result to
`rc`, stopped iteration on a nonzero result, and returned that error. It also
omitted the supplier sync-state pause/resume calls around population. That
behavior could make MTU3's `ssusb_host_init()` fail where the factory Image
continues after an individual child creation error: factory `ssusb_host_init`
calls this function with `(parent_dn, NULL, NULL, parent_dev)` and propagates
the function's returned status.

The active `drivers/of/platform.c` now follows the bounded factory sequence:
pause supplier sync-state, iterate while ignoring each child-create result,
resume supplier sync-state, mark the root populated, release the reference,
and return zero; the missing-root error remains. The change is based on the
factory Image, not the Xiaomi/reference tree. This semantic review does not
prove child-device probe success, exact #103 final-FDT contents or compiled
object byte parity. No build, test, config generation, phone operation, boot,
or flash was performed.
