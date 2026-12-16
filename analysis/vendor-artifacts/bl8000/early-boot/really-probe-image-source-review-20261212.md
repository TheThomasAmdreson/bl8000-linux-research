# `really_probe` bind/defer path — Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
KALLSYMS symbol/address: `really_probe`, VA `0xffffff8008885f80` (Image offset `0x805f80`).  
Active source: `drivers/base/dd.c`, SHA-256 `8947ab9fbc3c84e9816ef4c64cd6b827ba1873f949210be30320c5ff8f671134`; function lines 449–597.

## Evidence used

Reused the retained full bounded listing `really-probe-stock-disassembly-20261201.s`, SHA-256 `147b619bbdfb0f4072ff63546927a2895b6fcce0fb6f22d1bb0055708abadd24`, and the detailed branch/address ledger in `android-sync-state-driver-core-source-gap-20261201.md`. The ledger identifies this function's range as `0x805f80..0x806748`, ending before `really_probe_debug`. The retained `driver_probe_device` listing establishes the caller and arguments; it is not re-audited here. No separate complete xref or Ghidra pseudocode export is retained or required for this bounded comparison.

## Image branches against active source

| Image offset / branch | Image behavior | Active C correspondence |
|---|---|---|
| `0x805fac..0x806028` | If `defer_all_probes` is set, enqueue the device and return `-EPROBE_DEFER` before probe accounting. | `defer_all_probes` branch and immediate return, lines 461–470. |
| `0x806030..0x80614c` | Call `device_links_check_suppliers`; return any nonzero error, enqueue `-EPROBE_DEFER` with the sampled trigger generation first. | Supplier check and trigger-aware defer, lines 472–476. |
| `0x806150..0x806198` | Increment `probe_count`; reject a non-empty `devres_head` with `-EBUSY` through the accounting tail. | Increment, invariant check and `goto done`, lines 478–485. |
| `0x80619c..0x8061bc` | Set `dev->driver`, run pinctrl binding then DMA configuration; pinctrl and DMA errors enter their observed cleanup labels. | `re_probe`, pinctrl, DMA and labels, lines 487–498 and 550–553. |
| `0x8063f8..0x8064fc` | Add driver sysfs, activate PM domain if present, prefer `bus->probe`; use `drv->probe` only when bus probe is absent. Profile the selected callback. | Setup and callback precedence, lines 500–521. |
| `0x8061dc..0x806270` | Failure cleanup includes bus not-bound notifier on the relevant path, `device_links_no_driver`, devres release, DMA teardown, sysfs removal, driver/drvdata clearing and PM-domain/runtime reset. | `probe_failed` / `pinctrl_bind_failed`, lines 550–563. The earlier pinctrl failure enters cleanup without the notifier, matching its distinct label. |
| `0x806274..0x80628c` | Distinguish deferred probe, declined match (`-ENODEV`/`-ENXIO`) and other errors. | `switch (ret)` and trigger-aware requeue, lines 565–581. |
| `0x8063ac..0x8063e0` | Ordinary probe/setup failures are normalized to 0 so driver iteration can continue; `-EBUSY` reaches the common tail without that normalization. | `ret = 0` after the switch; `done` accounting, lines 582–596. |
| `0x806504..0x806554` | Successful callback path runs pinctrl completion, optional PM-domain sync, `driver_bound`, sets return 1, then shares accounting/wakeup tail. | Success tail, lines 540–548 and 594–596. |

The saved factory config has `CONFIG_DEBUG_TEST_DRIVER_REMOVE` unset; the active source's test-remove loop is therefore excluded from this stock-config path. `CONFIG_MTPROF` is enabled in the saved factory config and both callback alternatives route through `bootprof_probe` in the Image/source path.

## Result and limits

The retained Image branch map and active C agree at bounded source-semantic scope for supplier gating before binding, defer generation handling, pre-probe resource invariant, setup/callback order, callback precedence, failed-bind rollback and return normalization, and successful `driver_bound` publication. No source discrepancy or patch is indicated.

This does not close `driver_probe_device`'s runtime-PM wrapper, every callback/helper implementation, all CFI target identities, generated-object parity, or which device/driver callback completed in a particular boot. No runtime attempt attribution is needed for this static comparison. No build, test, config generation, device operation, boot, or flash was performed.
