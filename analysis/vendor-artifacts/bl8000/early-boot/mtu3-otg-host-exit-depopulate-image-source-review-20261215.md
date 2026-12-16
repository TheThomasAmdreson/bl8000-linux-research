# Factory MTU3 OTG HOST-exit child depopulation — Image/source review

Date: 2026-12-15  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`  
Authenticated merged base+DTBO FDT SHA-256: `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.

## Evidence and identities

- `of_platform_depopulate`, VA `0xffffff8008e734f0`, exact KALLSYMS mapping
  is retained in `of-platform-depopulate-kallsyms-lookup-20261215.txt`.
  Ghidra 12.2 saved-project read-only/no-analysis export has raw instructions
  and pseudocode in `of-platform-depopulate-ghidra-evidence-20261215.txt`
  (SHA-256 `37fc360deb60f463c8e753a2e5dd15056caaeb4e09de9ec8ebb021dfa4e71b27`)
  and four incoming references in
  `of-platform-depopulate-xrefs-20261215.txt`
  (SHA-256 `5a73c9e72a4aca73d2ab7184a3de7908ef45af5f4d0032f1aa4a24d3974e2f60`).
- Its direct callee `device_for_each_child`, VA `0xffffff8008880dc4`, was
  exported with raw instructions/pseudocode in
  `of-platform-depopulate-callees-ghidra-evidence-20261215.txt`.
- The callback value passed by the Image is VA `0xffffff8009267cb0`, whose
  exact factory KALLSYMS name is
  `of_platform_device_destroy.cfi_jt`. Its bounded raw entry listing in
  `of-platform-depopulate-cfi-entry-image-disassembly-20261215.s` branches
  directly to the regular body at `0xffffff8008e7344c`.
- `of_platform_device_destroy`, VA `0xffffff8008e7344c`, has saved-project
  raw instructions and pseudocode in
  `of-platform-device-destroy-ghidra-evidence-20261215.txt`
  (SHA-256 `1b253f91ac827d79205f5fff7821910cc1195093038c2a6c93e7da514edff06d`)
  and three recorded incoming refs in
  `of-platform-device-destroy-xrefs-20261215.txt`
  (SHA-256 `472b9dd5133f22b8a5b1ba81ae88c97a806b422843d133ed4efc67c5a1c63151`).
- Adjacent xHCI driver remove function `xhci_mtk_remove` is at
  `0xffffff8008117e04`; raw instructions/pseudocode and incoming refs are in
  `xhci-mtk-remove-ghidra-evidence-20261215.txt` and
  `xhci-mtk-remove-xrefs-20261215.txt`.
- Active-source hashes: `drivers/of/platform.c`
  `78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`;
  `drivers/base/core.c`
  `6d6d986d5c6cc92e1cbdc39d9a7e53bd28e85680a9633753802c5e3d7d24c21a`;
  `drivers/usb/host/xhci-mtk.c`
  `46a7714e938b06022327b4aaec8f2fa1c2f26ad7f9209986c5ad616740b97fb0`.

No saved-export body or xref was repeated unless it was the missing facet for
this chain. The exports used the saved project with `-readOnly -noanalysis`;
no Image import, analysis, or project mutation was performed.

## Checked factory branches and active-source comparison

At `ssusb_role_sw_set()` VA `0xffffff8008cad9cc`, the factory calls
`of_platform_depopulate(dev)` only on HOST exit and only under the FDT-selected
`clk_mgr` condition. Its body checks `parent->of_node` and
`OF_POPULATED_BUS`; if both are true it calls
`device_for_each_child(parent, NULL, of_platform_device_destroy)` and then
clears the parent's populated-bus flag. Active `drivers/of/platform.c:584–590`
matches this order and gate semantics.

The callback CFI entry maps to the factory `of_platform_device_destroy()`
body. That body checks the child's `of_node` and `OF_POPULATED` flag, recurses
through `device_for_each_child()` when `OF_POPULATED_BUS` is set, clears both
OF population flags, and unregisters a platform device (or an AMBA device
when configured). Active `drivers/of/platform.c:536–569` matches the checked
branch. Factory `device_for_each_child()` iterates the parent's child klist,
calls the supplied callback, and stops on a nonzero result; the destroy
callback returns zero on every reviewed path, matching active
`drivers/base/core.c:2929–2945`. Thus the callback does not abort this walk.

For a platform child that exists in the parent's child list and has the OF
population flag, the selected source path requests recursive OF depopulation
and platform-device unregister. If the xHCI driver is bound at that point,
driver removal is a subsequent device-model consequence. Factory
`xhci_mtk_remove()` at `0xffffff8008117e04` also matches active
`drivers/usb/host/xhci-mtk.c:592–613` in the checked order: runtime-PM stop,
shared then primary HCD removal, wakeup disable, HCD puts, scheduler cleanup,
clock disable, regulator disable, and zero return.

## Limits

The initial `USB_ROLE_NONE`/HOST-exit composition establishes that this call
is selected after a successful OTG probe and role-switch registration on the
authenticated FDT. It does not establish that the call ran at runtime, that
the xHCI platform child had been created or bound, that it was present in the
parent klist, or that its remove callback ran. It does not explain the earlier
probe-time `failed to initialize host` branch: factory
`of_platform_populate()` returns zero for MTU3's non-NULL root while ignoring
individual child-create results. No first #103 errno or runtime/pstore state
is inferred. No Image/source mismatch or source patch was found. Static only;
no build, test, config generation, device access, boot, or flash.
