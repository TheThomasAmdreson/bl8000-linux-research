# MTK USB extcon remove/shutdown lifecycle: bounded Image/source review

Date: 2026-12-05  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Raw Image listing: `extcon-lifecycle-remove-shutdown-stock-disassembly-20261205.s`  
Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/extcon/extcon-mtk-usb.c`, SHA-256 `0f83dfc5910c7a80a0f992e2c0db977df9183af10cb97a0f7248d7fa14ca5456`.

## Driver callback identity

The initcall at Image data offset `0x01cb9e40` stores the CFI entry
`0xffffff8009271ad8`, which branches to `mtk_usb_extcon_init` at
`0xffffff8009c75270`. That function calls
`__platform_driver_register(0xffffff8009e84c38, NULL)`. The first three
qwords of this driver object are CFI trampolines to the exact Image probe at
`0xffffff8008ba7354`, remove at `0xffffff8008ba7ab8`, and shutdown at
`0xffffff8008ba7ae0`. This binds both reviewed lifecycle bodies to the
registered extcon platform driver, rather than identifying them only from
nearby code.

## Remove callback

ABI: `int remove(struct platform_device *pdev)`, `pdev` in `x0`. It loads
driver data from `pdev+0xc8`, checks the device-connection `id` at
`extcon+0x68`, and, when non-null, calls
`device_connection_remove(&extcon->dev_conn)` with the descriptor at
`extcon+0x50`. It then returns 0. The active source performs the same
conditional `id` check and call, then returns 0.

## Shutdown callback

ABI: `void shutdown(struct platform_device *pdev)`, `pdev` in `x0`. It loads
`c_role` at `extcon+0x18` and returns immediately unless the value is zero
(HOST). For HOST, it logs the shutdown action, resolves the global
`primary_charger` lazily if needed, logs and returns if lookup fails, or
disables OTG and calls `mobile_source_handler(0)`. The active source checks
the same HOST state and calls `MTK_USB_EXTCON_SET_VBUS(extcon, false)`; its
selected `ADAPT_CHARGER_V1` helper resolves the same charger, disables OTG,
and emits the same handler call. No discrepancy was found in the reviewed
branches.

## Scope

This closes callback identity and bounded remove/shutdown behavior only. It
does not establish the vendor C callback declarations, complete extcon probe
error teardown, notifier lifetimes, queued role-work cancellation, module
unload behavior, compiler parity, or runtime invocation. In particular, the
remove body only demonstrates explicit removal of the device-connection; no
other cleanup is visible in that body. No build, test, device operation, boot,
reboot, or flash was performed.
