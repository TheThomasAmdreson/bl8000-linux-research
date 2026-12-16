# Factory `driver_deferred_probe_check_state()` source review — 2026-12-14

## Identity and evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Same-build KALLSYMS symbol: `driver_deferred_probe_check_state`, VA
  `0xffffff80088858b0`, Image file offset `0x8058b0`.
- Ghidra 12.2 DEV project: `bl8000-vendor-4.19-corrected`; read-only,
  no-analysis focused export. Raw instructions, pseudocode and entry xrefs are
  retained in `analysis/vendor-artifacts/bl8000/early-boot/driver-deferred-probe-check-state-image-evidence-20261214.json`. The export has 32 instructions, 4 incoming
  references (3 call sites and 1 data reference).
- Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/base/dd.c`
  SHA-256 `8947ab9fbc3c84e9816ef4c64cd6b827ba1873f949210be30320c5ff8f671134`; function at lines 243–253.

## Factory branch and source comparison

The exact branch logic in the factory body matches `dd.c:243–253`:

1. Load byte `initcalls_done` from exact KALLSYMS VA
   `0xffffff800a192b91` (Image offset `0x2112b91`). If it is not 1, return
   `-EPROBE_DEFER` (`0xfffffdfb`) at the immediate load around VA
   `0xffffff80088858f4`.
2. If initcalls are done, load `deferred_probe_timeout` from exact KALLSYMS VA
   `0xffffff8009e28900` (Image offset `0x1da8900`). A nonzero value takes the
   `_dev_warn` path at `0xffffff80088858e8`, message
   “ignoring dependency for device, assuming no driver”, then returns
   `-ENODEV` (`0xffffffed`).
3. A zero timeout takes the `dev_driver_string()` → `__warn_printk()` path
   (`0xffffff800887f2c8`, `0xffffff800822cd44`), reaches the warning BRK at
   `0xffffff8008885920`, then the instruction at `0xffffff8008885924` loads
   `-ETIMEDOUT` (`0xffffff92`) before the common return. The warning format
   string is referenced at `0xffffff800985ad01`.

The active source has the same two global guards and return values: `initcalls_done`
false returns `-EPROBE_DEFER`; true plus `!deferred_probe_timeout` calls
`dev_WARN()` and returns `-ETIMEDOUT`; otherwise `dev_warn()` returns
`-ENODEV`. The factory string for the nonzero-timeout path is referenced at
`0xffffff800979ce35`. The initial `deferred_probe_timeout = -1`, optional
`deferred_probe_timeout=` parser, and timeout-work assignment to zero are
visible in the active file at lines 221–230 and 256–269; this review only checks
this function's decision logic and does not claim that a timeout occurred.

Factory call targets resolve by same-Image KALLSYMS: `_dev_warn`,
`dev_driver_string`, and `__warn_printk`. The three incoming call sites fall
inside `pinctrl_dt_to_map` (`0xffffff800868caf8`), `of_iommu_configure`
(`0xffffff8008735448`), and `__genpd_dev_pm_attach`
(`0xffffff80088a1434`). These references show available caller sites, not that
they ran. No direct MTU3 caller appears in this export; the generic helper is
not evidence for the first MTU3 defer or the runtime PHY-provider state in
#103.

## Result and limits

No factory/source discrepancy was found in the function; no source patch is
justified. This closes only the bounded helper decision slice. It does not
close the broader MTU3 probe/defer/provider or boot audit, establish whether a
caller opted into this helper at runtime, or prove a timeout parameter/state.
The factory binary and KALLSYMS are authoritative; no Xiaomi implementation
was used to infer BL8000 behavior.
