# MTU3 runtime-PM resume callback — factory Image/source review

Date: 2026-12-13  
Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Factory functions: `rpm_resume` at `0xffffff80088949ac`; `__rpm_callback` at
`0xffffff80088962fc`.  
Active source: `drivers/base/power/runtime.c`, `include/linux/pm.h`.

## Evidence and checked path

Reused the retained 510-instruction `rpm_resume()` export. Its callback dispatch
at `0xffffff8008894d7c..0xffffff8008894da4` first changes runtime status to
`RPM_RESUMING`, obtains the `runtime_resume` callback through the PM-ops
selection sequence, and passes the function pointer and device to the exact
KALLSYMS function `__rpm_callback`. The direct call is at `0xffffff8008894da4`.
When `memalloc_noio` is set, the alternate branch at
`0xffffff8008894d94..0xffffff8008894ea0` sets `PF_MEMALLOC_NOIO`, calls the
same helper at `0xffffff8008894e8c`, then restores the previous task flag.

The saved-project, read-only/no-analysis Ghidra export for
`__rpm_callback` is `rpm-runtime-callback-image-evidence-20261213.json`, SHA-256
`d9d8fce0d0cb8560f58ef863a7b5350db2f87c39765e501c8c436635fc889f39`. It records
158 instructions, pseudocode and six incoming references. The Image body
releases the device PM lock (with IRQ handling selected by `irq_safe`); while
resuming and with supplier links present it walks runtime-PM supplier links,
gets supplier references, calls the supplied callback indirectly, and on the
relevant error/suspend branches drops supplier references before reacquiring
the device lock. The direct callback is therefore a runtime-selected pointer;
its concrete target and supplier-link state are not established by this export.

In active source, `RPM_GET_CALLBACK(dev, runtime_resume)` selects PM ops in
`__rpm_get_callback()` order (`pm_domain`, type, class, bus), then falls back to
driver PM ops when the selected callback is NULL (`runtime.c:17–52`).
`rpm_callback()` wraps `__rpm_callback()` with the matching
`memalloc_noio_save/restore` behavior and records the callback result in
`runtime_error`, converting `-EACCES` to `-EIO` (`runtime.c:440–468`). The
Image stores the callback errno before normalizing `-EACCES` to `-EIO` at
`0xffffff8008894ea4..0xffffff8008894f48`.

The resulting state paths match active `rpm_resume()` (`runtime.c:812–832`):
success sets `RPM_ACTIVE`, marks the device busy and updates parent child
accounting; failure sets `RPM_SUSPENDED`, cancels pending requests and runs the
wake-IRQ error handling. Both paths wake waiters, and nonnegative returns enter
the asynchronous idle notification path. `__rpm_callback()`'s supplier
reference rules match `runtime.c:264–359` (`rpm_get_suppliers()`,
`rpm_put_suppliers()`, and callback lock transitions). The checked branches
match; no source discrepancy or patch is indicated.

KALLSYMS identity evidence is retained in
`rpm-runtime-callback-kallsyms-lookup-20261213.txt`, SHA-256
`fb88c831da26138b37c48654bbd467a45e1754804716bd724223a4627d6dac5e`. Active
`runtime.c` SHA-256 at review time:
`330e7a01e31fe217d1c13f879450e099b2d559dd81ad62684379f68e4e2a537c`.

## Limits

This closes the generic callback-dispatch and state-update slice for the
MTU3-originated synchronous `rpm_resume(dev, 4)` request. It does not prove
whether any supplier links exist, whether supplier resume succeeds, or that
this branch ran on a particular boot. At the time of this review, the concrete
callback pointer was unresolved; that specific gap is closed by
`mtu3-runtime-pm-concrete-callback-image-source-review-20261214.md`, which
identifies the platform generic wrapper and the NULL MTU3 runtime slot. The
earlier MTU3 PHY lookup/defer remains separate. Row 66 remains Partial for
broader probe/start and boot-critical DT/source closure. Static only; no build,
test, config generation, device operation, boot, or flash was performed.
