# Factory xHCI extended-capability initialization — Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Ghidra project: `bl8000-vendor-4.19-corrected`, saved project opened read-only
with analysis disabled. Factory KALLSYMS resolves
`xhci_ext_cap_init` at `0xffffff8008cbcc98` (Image offset `0x00c3cc98`);
function body ends at `0xffffff8008cbcf0f`.

## Saved facets and references

Raw instructions, pseudocode and saved-project xrefs are retained as:

- `xhci-ext-cap-init-image-instructions-20261214.s`
- `xhci-ext-cap-init-image-pseudocode-20261214.c`
- `xhci-ext-cap-init-image-xrefs-20261214.tsv`
- Original combined Ghidra export and xref log are adjacent.
- `xhci-ext-cap-init-kallsyms-lookup-20261214.txt` records the exact symbol
  and call-target lookups.

Ghidra records one incoming DATA reference at `0xffffff80092ce490` and one
call from `0xffffff800925bff0`. KALLSYMS names the latter
`xhci_ext_cap_init.cfi_jt`; it is a CFI jump-table entry, not by itself proof
of a runtime caller. Its callsite provenance is not resolved here. No
function-specific constant table is required; the function reads the
controller's MMIO extended-capability list. Ghidra references are saved
ReferenceManager edges and do not exclude computed or indirect references.

## Checked branch and source mapping

The function starts from the capability-register base, reads HCCPARAMS at
offset `0x10`, rejects an all-ones value or a zero xECP pointer, and walks the
extended-capability linked list. The repeated MMIO reads and `dsb` sequences
in the Image implement the reads/barriers represented by active
`readl()` calls. Its list traversal and termination conditions match inline
`xhci_find_next_ext_cap()` in `drivers/usb/host/xhci-ext-caps.h:100–126`.

For each entry, the Image compares the capability ID with `0xc0` and tests
bit 31 in `xhci->quirks`. These map to
`XHCI_EXT_CAPS_VENDOR_INTEL` (`192`) and `XHCI_INTEL_USB_ROLE_SW`
(`BIT_ULL(31)`). When both gates pass, the Image performs the branch in active
`drivers/usb/host/xhci-ext-caps.c:19–61, 64–89`:

1. Allocate an `intel_xhci_usb_sw` platform device; return `-ENOMEM` if the
   allocation returns NULL.
2. Add one memory resource from `hcd->rsrc_start + cap_offset` through
   `start + 0x3ff`, with `IORESOURCE_MEM` (`0x200`) and the expected name.
3. Set the parent controller device, add the platform device, and release it
   with `platform_device_put()` if resource addition or device addition fails.
4. Register the unregister callback through
   `devm_add_action_or_reset()`. The Image's inlined behavior calls
   `devm_add_action()` and explicitly unregisters the pdev on error, matching
   `include/linux/device.h:730–739`.
5. Propagate helper errors; otherwise continue scanning the next capability
   and return zero at list end.

Factory KALLSYMS resolves the direct callees at the observed addresses to
`platform_device_alloc`, `platform_device_add_resources`,
`platform_device_add`, `devm_add_action`, `platform_device_put`,
`platform_device_unregister`, `_dev_err`, and `__stack_chk_fail`. No mismatch
was found in the allocation, resource, registration, cleanup or traversal
branches. Current active source hashes:

- `drivers/usb/host/xhci-ext-caps.c`:
  `32123eee0d63013012a995cceeec57f211e15901609031d97bd6f1a278d321fd`
- `drivers/usb/host/xhci-ext-caps.h`:
  `5ccf5f7aff02f997389e20448f6ede5bc4caf45c3bf7d8d3a4ad50bc0552392d`
- `include/linux/device.h`:
  `8d2513a1ee3e516a0702077a31104027ab92bb6f209f0d5a90a9a9071ba0efe9`

## Relevance and limits

This is the Intel vendor-capability/role-switch path. In the active source,
the explicit caller is `drivers/usb/host/xhci-pci.c:353`; the authenticated
BL8000 FDT xHCI node instead has compatible `mediatek,mtk-xhci` (see
`mtu3-host-of-platform-xhci-child-create-image-source-review-20261214.md`).
The active MTK platform driver does not call `xhci_ext_cap_init()`. This
bounded implementation comparison therefore does not establish that the
function runs for BL8000, or that its Intel capability branch is present in
the controller. It does not close the MTU3/xHCI startup row 66. No source
patch was made. No build, test, config generation, device access, boot, or
flash was performed.
