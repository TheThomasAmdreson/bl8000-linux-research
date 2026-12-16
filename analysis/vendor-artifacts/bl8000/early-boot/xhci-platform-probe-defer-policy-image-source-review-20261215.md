# Factory xHCI platform probe defer policy

Date: 2026-12-15  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`  
Active tree: `sources/linux-4.19.191-stock-reconstruction`.

## Factory evidence

Factory KALLSYMS and saved-project evidence identify `mtk_xhci_driver` at
`0xffffff8009da07a0`; `xhci_mtk_init()` at `0xffffff8009c26c44` registers
that object through `__platform_driver_register()`. The object's
`prevent_deferred_probe` field is at outer offset `+0xd8`, VA
`0xffffff8009da0878`. Its exact saved-project bytes are in
`xhci-mtk-prevent-deferred-probe-image-bytes-20261215.txt`: the bool byte is
zero (the following seven bytes are padding). The active `struct
platform_driver` layout places this bool after `id_table`; the exact factory
object address is corroborated by
`platform-remove-dispatch-kallsyms-expanded-20261215.txt`.

The saved factory `platform_drv_probe()` comparison in
`platform-drv-probe-image-source-review-20261212.md` shows that it calls the
outer platform driver's `.probe` callback and, if that callback returns
`-EPROBE_DEFER`, converts the result to `-ENXIO` only when this flag is set.
`of_clk_set_defaults()` errors return directly; `dev_pm_domain_attach()` and
the driver's callback share the guarded exit. For the exact xHCI object, the
guard is false. Thus a callback-returned `-EPROBE_DEFER` passes through this
wrapper as `-EPROBE_DEFER`.

The callback is factory `xhci_mtk_probe()` at `0xffffff80081176e0`. Its
bounded register/resource/error flow and current active-source comparison are
documented in `xhci-mtk-probe-image-source-review-20261214.md`; the current
active file hash is
`46a7714e938b06022327b4aaec8f2fa1c2f26ad7f9209986c5ad616740b97fb0`.
The xHCI source uses `platform_driver_register()` from `xhci_mtk_init()` and
does not use `platform_driver_probe()`. In active `platform.c`, the latter is
the path that sets `prevent_deferred_probe = true`; ordinary registration
does not set it. This agrees with the exact factory zero field.

## Driver-core consequence

The retained factory `really_probe()` comparison
(`really-probe-image-source-review-20261212.md`) and active
`drivers/base/dd.c` show that a probe result of `-EPROBE_DEFER` is cleaned
up, added to the deferred-probe pending list, and not treated as a successful
bind. The retained `driver_bound()` and `deferred_probe_work_func()` reviews
show the generic later-bind trigger and retry through `bus_probe_device()`.
These are conditional driver-core semantics, not an observed xHCI probe or
retry.

## Bounded conclusion and limits

Static Image/source evidence closes the policy edge: if the factory xHCI
platform probe callback returns exactly `-EPROBE_DEFER`, the xHCI platform
wrapper does not convert it to `-ENXIO`; `really_probe()` queues the device
for deferred probing, and the generic worker can retry it after a trigger.
The saved `xhci_mtk_probe()` report documents multiple resource acquisition
errors, but this review does not determine which, if any, returned
`-EPROBE_DEFER` on a boot. It does not prove child creation, binding, a
particular first defer, retry scheduling, or retry success. No source patch,
build, test, config generation, device access, boot, flash, or pstore
attribution was made.
