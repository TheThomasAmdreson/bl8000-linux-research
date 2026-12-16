# Factory `mtu3_probe()` top-level CFG — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS: `mtu3_probe`, VA `0xffffff8008ca2b8c`, Image offset `0xc22b8c`; saved body reaches `0xffffff8008ca34d4`.  
Raw listing: `mtu3-probe-stock-disassembly-20261202.s`, SHA-256 `4b3a672eea3525963d7cd7e84e202e574dcee0af70dcc7b248dbad3c9f6cf1a9`. Pseudocode: `mtu3-probe-image-pseudocode-20261213.c`, SHA-256 `700c165e36078e5dbaf9ac9610ea2897a257d4dcefcece853105cf94be0375df`. Recorded xrefs: `mtu3-probe-image-xrefs-20261213.tsv`, SHA-256 `34606ee79332585d31aba74730aec9533bb14025cca821486f1c90aa0d6d681a`. Existing saved evidence was reused; no Ghidra request.  
Active source: `drivers/usb/mtu3/mtu3_plat.c::mtu3_probe()`, SHA-256 `dc10f5918fffe63d9b73f45a9cbbf17b7982d5e82e0526601b1c87d01b04c35a`.

## Checked top-level order and branch mapping

The saved Image pseudocode and raw listing were compared to active source lines 482–586. This report checks the caller orchestration; helper internals are only relied on where separately cited below.

1. **Allocation and DMA setup:** Image allocates the zeroed `ssusb_mtk` object at the source's `devm_kzalloc()` call. The allocation-failure return is `-ENOMEM`. The 32-bit streaming/coherent DMA mask setup is next; its source-level callback/fallback and error normalization are covered by `mtu3-dma-mask-image-source-review-20261213.md`. On failure the Image logs and returns `-ENOTSUPP`, matching active caller behavior.
2. **Best-effort device rename and ownership:** Image attempts `device_rename(dev, node->name)`; nonzero result logs but continues. It then stores platform drvdata and `ssusb->dev`, and calls `get_ssusb_rscs()`. A resource-discovery error returns directly. This matches the active caller; resource helper internals and ordered resource lookups are covered in `mtu3-get-ssusb-rscs-source-review-20261205.md` and the row-66 resource reports.
3. **Runtime-PM/common initialization:** After successful resource discovery, Image calls `pm_runtime_enable()`, calls `pm_runtime_get_sync()` and does not branch on that return, then calls `device_enable_async_suspend()`. The PM get branch is separately compared in `mtu3-pm-runtime-get-sync-image-source-review-20261213.md`; the async-suspend flag update is covered by `mtu3-async-suspend-flag-image-source-review-20261213.md`. `ssusb_rscs_init()` follows. Its failing return goes to the PM put/disable tail without a second `ssusb_rscs_exit()`, consistent with the helper's own partial-prefix unwind and active caller labels. On success the Image calls `ssusb_ip_sw_reset()` before role-mode setup.
4. **Mode and startup dispatch:** The Image sets `is_host` from the resolved `dr_mode` (`false` only for peripheral, true otherwise), then dispatches HOST, PERIPHERAL, OTG, or unsupported mode. HOST invokes `ssusb_host_init()`; PERIPHERAL invokes `ssusb_gadget_init()`. OTG runs gadget init, then host init, then `ssusb_otg_switch_init()`. The active source has this same order and diagnostic/return behavior. The factory FDT's mode selection and role-switch state are covered separately; this CFG comparison does not infer a runtime role transition.
5. **Mode-specific error unwind:** Gadget-init and host-init errors reach common resource teardown. In OTG, host-init failure first exits the already initialized gadget. Role-switch-init failure first exits host, then gadget. These edges match the active labels `gadget_exit`, `host_exit`, and `comm_exit`; helper-level cleanup is separately reviewed in `mtu3-probe-gadget-init-error-image-source-review-20261213.md`, `mtu3-probe-otg-switch-init-error-unwind-image-source-review-20261214.md`, and the host/init reports linked in checklist row 66.
6. **Common cleanup and success:** The `comm_exit` path calls `ssusb_rscs_exit()` before `pm_runtime_put_sync()` and `pm_runtime_disable()`. The earlier shared-init failure enters below `ssusb_rscs_exit()` because `ssusb_rscs_init()` handles its own partial teardown. Unsupported mode returns `-EINVAL` after common teardown. On success the Image initializes `dp_work` only after the selected startup path succeeds, then returns zero. This matches `INIT_WORK()` and the success return in active source and the focused work-init review `mtu3-probe-dp-work-init-image-source-review-20261213.md`.

No caller-level control-flow or error-order discrepancy was found. No source patch was made.

## Limits

This closes the top-level `mtu3_probe()` ordering and caller unwind labels at bounded Image/source-semantic scope. It does not re-audit each nested helper body, prove any error branch was taken, establish MTU3 resource/provider binding at runtime, resolve the exact historical #103 FDT/provider-list state, or prove USB ACM enumeration/watchdog behavior. Relevant nested branches are explicitly linked above and in checklist row 66; remaining probe/role/provider edges stay open. No build, test, config generation, device action, boot, or flash was performed.


## Revalidation after the 2026-12-15 MTU3 PM correction

The saved Image inputs remain unchanged: raw listing SHA-256
`4b3a672eea3525963d7cd7e84e202e574dcee0af70dcc7b248dbad3c9f6cf1a9`,
pseudocode SHA-256
`700c165e36078e5dbaf9ac9610ea2897a257d4dcefcece853105cf94be0375df`, and
xref TSV SHA-256
`34606ee79332585d31aba74730aec9533bb14025cca821486f1c90aa0d6d681a`.
The active `mtu3_plat.c` is now SHA-256
`b91e0a04ad13b4e4a34c59d2acbc172b92cc58f6a014134f9fbecd96419c9f8d` after
the verified `mtu3_resume()` PHY-error correction. Rechecking the probe caller
sequence around `ssusb_rscs_init()` confirms its failure still jumps below
`ssusb_rscs_exit()` to runtime-PM put/disable, since the resource helper
performs its own partial teardown. On successful shared-resource setup, the
caller performs IP reset, selects HOST/PERIPHERAL/OTG, and applies the
previously documented gadget→host→OTG-switch ordering and reverse caller
unwind. This revalidation found no additional caller-branch mismatch.
Current active line range is `mtu3_plat.c:482–586`; the file hash remains
`b91e0a04ad13b4e4a34c59d2acbc172b92cc58f6a014134f9fbecd96419c9f8d`.
Provider bind/defer outcome and later runtime role behavior remain outside
this static caller comparison.
