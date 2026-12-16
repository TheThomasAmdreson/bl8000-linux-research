# Factory `usb_get_dr_mode()` — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Active tree: `sources/linux-4.19.191-stock-reconstruction`.  
Scope: factory MTU3's `dr_mode` helper and its string table; static only.

## Evidence and identities

- Factory KALLSYMS `usb_get_dr_mode`: VA `0xffffff8008cfbb18`; the exact
  KALLSYMS lookup is retained in `usb-get-dr-mode-kallsyms-lookup-20261213.txt`.
- Ghidra 12.2 saved project, queried `-readOnly -noanalysis`: combined raw
  instructions and pseudocode in `usb-get-dr-mode-image-export-20261213.txt`,
  SHA-256 `08b0a46d4e60a0c7f10492245e00524b40b717dbd190bd8bdf1f36397cdb3b55`;
  exact-entry references in `usb-get-dr-mode-image-xrefs-20261213.tsv`, SHA-256
  `0312240d050665ec541016855740f52f57efa8b2fb95f5d69bb36b8e18e0dfb1`.
- Factory data object `usb_dr_modes`: VA `0xffffff8009b171c0`. Its exact
  40-byte Ghidra memory export is `usb-dr-modes-image-table-20261213.txt`;
  decoded pointers/strings are recorded in
  `usb-dr-modes-image-decoded-20261213.txt`.
- MTU3 call site: VA `0xffffff8008ca31fc`, in `mtu3_probe()` at
  `0xffffff8008ca2b8c`; x0 is the device. It is the only direct code call in
  the retained exact-entry xrefs; the other references are one data reference
  and the CFI entry. Computed/unrecorded references are not excluded.
- Factory helper targets resolve by KALLSYMS: `device_property_read_string`
  `0xffffff800888da10`, `match_string` `0xffffff8009235da4`, and
  `__stack_chk_fail` `0xffffff800822cdd8`.
- Authenticated merged factory FDT SHA-256:
  `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`;
  `/usb0@11201000` has `dr_mode = "otg"`.

## Factory behavior and confirmed mismatch

The factory helper reads the `dr_mode` device property. A read error returns
`USB_DR_MODE_UNKNOWN` (zero). Otherwise it calls `match_string()` with
`nmemb = 5` and the factory `usb_dr_modes` table. A negative match result is
normalized to zero; a match returns its table index. The five strings at
indices 0–4 are `""`, `"host"`, `"peripheral"`, `"otg"`, and `"drd"`.
Therefore the factory helper recognizes `"drd"` and returns enum value 4.

Before this review, active `drivers/usb/common/common.c` had only four table
entries and `include/linux/usb/otg.h` defined enum values 0–3. This was a
confirmed factory Image/source discrepancy, independent of any Xiaomi source
or #103 runtime observation. The active reconstruction now appends
`USB_DR_MODE_DRD` after `USB_DR_MODE_OTG` and adds `[USB_DR_MODE_DRD] = "drd"`.
Existing enum numeric values stay unchanged. Current source SHA-256 values:

- `drivers/usb/common/common.c`:
  `68aec4d053763ab9764e52b797dd5a6897aed75d9b06ebcf36e1f3e9c15b1f2b`.
- `include/linux/usb/otg.h`:
  `043ccbcca3100436c56cf5e779642670e6f21d668a1da2fac041ed3615237124`.

For this exact factory FDT node, `"otg"` still maps to enum value 3, so this
fix does not change the selected MTU3 startup mode for the authenticated stock
FDT. It restores the additional factory-supported spelling for other callers
of the common helper.

## Limits

This verifies the helper and table behavior in the shipped Image and the
matching active-source correction. It does not establish a `"drd"` property
on this phone, runtime helper invocation/result, compiled object parity, or
why MTU3 first deferred in #103. No build, test, config generation, device
operation, boot, or flash was performed.
