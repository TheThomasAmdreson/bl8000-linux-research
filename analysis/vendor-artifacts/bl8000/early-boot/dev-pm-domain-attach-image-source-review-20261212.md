# `dev_pm_domain_attach` on the factory MTU3/T-PHY path

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Active config SHA-256: `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.  
Active source: `drivers/base/power/common.c::dev_pm_domain_attach()` and `drivers/base/power/domain.c::genpd_dev_pm_attach()`.

## Evidence and missing facets

The saved factory Ghidra project had no indexed raw listing or entry xrefs for `dev_pm_domain_attach()` or its direct `genpd_dev_pm_attach()` callee. Read-only/no-analysis queries exported only the instructions and xrefs needed for these two functions:

- `dev_pm_domain_attach`: VA `0xffffff8008892240`, Image offset `0x812240`, bounded body `0xffffff8008892240..0xffffff800889226b`; export `dev-pm-domain-attach-ghidra-readonly-export-20261212.txt`.
- `genpd_dev_pm_attach`: VA `0xffffff80088a13d8`, Image offset `0x8213d8`, bounded body `0xffffff80088a13d8..0xffffff80088a1433`; export `genpd-dev-pm-attach-ghidra-readonly-export-20261212.txt`.

The first function's call target at `0xffffff80088a13d8` resolves to the second function. Its only further call is `of_count_phandle_with_args` at `0xffffff8008e715d8`. Factory KALLSYMS lookup is retained in `pm-domain-attach-stock-kallsyms-lookup-20261212.txt`. Image exports and the existing `of-count-phandle-with-args-image-source-review-20261212.md` provide the address and argument linkage.

## Verified behavior and source comparison

`dev_pm_domain_attach(dev, true)` in the Image loads `dev->pm_domain` at `dev+0x260`; a non-null domain returns zero immediately. Otherwise it calls `genpd_dev_pm_attach(dev)` and normalizes every nonnegative return to zero while preserving negative errors. The Image contains no ACPI attach call. The factory config has `CONFIG_PM=y`, `CONFIG_PM_GENERIC_DOMAINS=y`, and no `CONFIG_ACPI`; the active ACPI stub therefore compiles away. This matches `common.c` lines 104–117 for this config.

The Image's `genpd_dev_pm_attach()` returns zero if `dev->of_node` is null. Otherwise it calls `of_count_phandle_with_args(node, "power-domains", "#power-domain-cells")`; only a result exactly equal to one enters `__genpd_dev_pm_attach()`. Every other count result returns zero. This matches active `domain.c` lines 2304–2317. The delegated one-domain attachment can defer when its provider is unavailable, but it is unreachable for a node without exactly one power-domain specifier.

The authenticated factory merged FDT (`lk-main-dtb-overlay0-20261130.fdt`, SHA-256 `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`) lists properties for `/usb0@11201000` and `/usb-phy0@11e40000`; neither has `power-domains`. Consequently this factory MTU3/T-PHY route takes the zero-return branch from `genpd_dev_pm_attach()` and proceeds from the platform wrapper into the selected probe callback without a power-domain provider dependency. This conclusion is specific to the authenticated factory merged FDT.

Source hashes: `common.c` `961b0d2ce45ecf05f1117ef3aaafe1d6a7f345468d78f9d95d63dbe6c2a85743`; `domain.c` `5b1c9b92e986eeff4805b49452e3040d2fe13af3bd7705d392404c35228ecc66`. The called phandle-count helper's parser behavior is separately reviewed against the Image. No source discrepancy or patch was found.

## Limits

This closes the PM-domain attach edge for the stock MTU3 and T-PHY nodes, not all users of generic power domains or lower PM-domain provider internals. It does not infer a runtime event from #103. No build, test, config generation, device operation, boot, or flash was performed.
