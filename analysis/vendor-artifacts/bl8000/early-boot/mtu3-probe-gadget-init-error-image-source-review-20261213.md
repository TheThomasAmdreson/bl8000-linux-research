# MTU3 probe gadget-init failure edge — factory Image/source review

Date: 2026-12-13  
Factory Image: `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Function: KALLSYMS `mtu3_probe`, VA `0xffffff8008ca2b8c`; called function
`ssusb_gadget_init`, VA `0xffffff8008ca67dc`.  
Candidate: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_plat.c`,
SHA-256 `abac69288916e15ac206dcea05d79d06d0b79ddcfbf9175145e36e90e063c489`.

## Retained evidence and missing facets

Reused `mtu3-probe.s` (SHA-256
`f993ea37dc75de5623361ac4fb948022a6acc7f039c2eea7e15b1dc6b43df07d`) and
`mtu3-probe-image-pseudocode-20261213.c` (SHA-256
`700c165e36078e5dbaf9ac9610ea2897a257d4cefcece853105cf94be0375df`). The
full `mtu3_probe()` raw listing and pseudocode are retained. The saved export
also records incoming entry references, and a separate xref TSV exists; no
new Ghidra query was needed for this caller-local branch. There is no separate
data table needed to establish this control-flow edge. The relevant FDT input
is retained and authenticated in `factory-usb-fdt-resource-closure-20261211.md`.

## Checked branch

In Image-relative listing offsets, `bl c267dc` at `0xc230d4` is the OTG-mode
call to `ssusb_gadget_init`; it corresponds to VA `0xffffff8008ca30d4`. The
following `cbz w0` at `0xc230d8` (`0xffffff8008ca30d8`) sends success to
`0xc23254`. A nonzero return falls through, copies the original error to
`w23`, loads the `failed to initialize gadget` diagnostic, and calls the
logger at `0xffffff8008ca30ec`. The unconditional branch at
`0xffffff8008ca30f0` goes to `0xffffff8008ca32f4`, where the Image calls
`ssusb_rscs_exit()` at `0xffffff8008ca2a60`, then `regulator_disable()` on
`vusb33`, releases the PHY power/init prefix, and reaches the common PM
put/disable return path. On this failed-init caller edge, `mtu3_probe()` does
not call `ssusb_gadget_exit()` (`0xffffff8008ca78c0`). The function's own
partial-initialization cleanup is a separate concern and is covered by
`ssusb-gadget-init-source-review-20261202.md` and its focused addenda.

The authenticated factory merged FDT specifies `/usb0@11201000` with
`dr_mode="otg"`, so this is the relevant static mode branch for that FDT
input. This does not claim that a runtime probe reached this call or that
`ssusb_gadget_init()` returned an error on any boot.

## Active-source comparison

At `mtu3_plat.c:539–544`, the OTG case calls `ssusb_gadget_init(ssusb)`; a
nonzero `ret` logs `failed to initialize gadget` and goes directly to
`comm_exit`. The `comm_exit` label at lines 570–571 calls
`ssusb_rscs_exit(ssusb)`; fallthrough to `comm_init_err` at lines 572–574
does `pm_runtime_put_sync()` and `pm_runtime_disable()`, then returns `ret` at
line 576. It skips `gadget_exit`, which is reached only after the later host
initialization has succeeded and a subsequent OTG step fails. This matches
the Image's checked branch, cleanup order, and preserved error. No source
discrepancy was found; no patch was made.

## Limits

This closes one caller-side error edge only. It does not establish whether the
error branch was taken at runtime, does not re-audit all internal
`ssusb_gadget_init()` cleanup labels, and does not close the broader MTU3
probe/OTG state row. No build, test, config generation, device action, boot,
or flash was performed.
