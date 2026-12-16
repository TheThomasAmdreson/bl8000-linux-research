# Factory xHCI OF-match entry for the BL8000 child

Date: 2026-12-15  
Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Authenticated merged base+DTBO FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.

## Factory evidence

The saved Ghidra project maps factory `mtk_xhci_driver` to VA
`0xffffff8009da07a0`; its `driver.of_match_table` pointer resolves to
`mtk_xhci_of_match` at VA `0xffffff80099f3348` (exact KALLSYMS lookup:
`xhci-mtk-of-match-kallsyms-lookup-20261215.txt`). The table's first entry
starts at `0xffffff80099f3348`; its compatible field contains
`mediatek,mt8173-xhci`. The second `struct of_device_id` starts at
`0xffffff80099f3410` and its compatible field, 64 bytes into the entry,
contains the NUL-terminated string `mediatek,mtk-xhci`. Read-only Ghidra byte
exports are `xhci-mtk-of-match-table-image-bytes-20261215.txt` and
`xhci-mtk-of-match-second-entry-image-bytes-20261215.txt`. The second-entry
address is derived from the active `struct of_device_id` size (200 bytes:
`name[32]`, `type[32]`, `compatible[128]`, pointer-sized `data`) and is
corroborated by the extracted string bytes.

The authenticated factory merged FDT identifies
`/usb0@11201000/xhci0@11200000` as `compatible = "mediatek,mtk-xhci"` and
`status = "okay"` in `factory-stock-merged-fdt-dtc-20261213.dts`.

## Active-source comparison

The active reconstruction's `drivers/usb/host/xhci-mtk.c` SHA-256 is
`46a7714e938b06022327b4aaec8f2fa1c2f26ad7f9209986c5ad616740b97fb0`.
Its `mtk_xhci_of_match[]` at lines 665–670 contains both factory strings in
the same order: `mediatek,mt8173-xhci`, then `mediatek,mtk-xhci`, followed by
the terminator. The BL8000 child string therefore has an exact factory table
match in the active source. No source change is indicated.

## Bounded conclusion and limits

This verifies static OF-match eligibility: if the factory xHCI child is
created and the registered `mtk_xhci_driver` is offered for matching, its
factory table includes the child's compatible. It does not prove that the
driver registration initcall ran, that driver-core matching/binding occurred,
that probe succeeded, or that a PHY/clock supplier was available. It also
does not identify which driver was bound at runtime. No build, test, config
generation, device access, boot, flash, or pstore attribution was performed.
