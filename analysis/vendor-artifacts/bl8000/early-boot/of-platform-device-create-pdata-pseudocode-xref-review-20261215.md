# Factory `of_platform_device_create_pdata()` missing facets and source check

## Identity and evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
- KALLSYMS function: `of_platform_device_create_pdata`, entry `0xffffff8008e72bb8`, Ghidra body `0xffffff8008e72bb8..0xffffff8008e72ca3`.
- Existing raw listing `of-platform-device-create-pdata-stock-disassembly-20261202.s`, SHA-256 `7398b96f065571db181385a288b88e2c5b9d2bea95d16159547a0e1524858dbd`, was present. The missing pseudocode and ReferenceManager refs were exported from the saved `bl8000-vendor-4.19-corrected` project using Ghidra 12.2 DEV `-readOnly -noanalysis`: `of-platform-device-create-pdata-missing-facets-ghidra-evidence-20261215.txt`, SHA-256 `fc73d3fc929ce2139df67ed4dcc6cb87b6e03f9bd4050271731d38d02e96c2d8`.
- Active source: `drivers/of/platform.c:173–210`, SHA-256 `78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`.

## Control flow and links

Ghidra records four incoming references: three direct calls and one data reference. The direct calls include the xHCI-child creation call from `of_platform_bus_create()` at `0xffffff8008e730c8`; the remaining callsites are `0xffffff8008e72bac` and `0xffffff8009c81c04`. The data reference is at `0xffffff80092d8880`; its owner/use is not assigned here. Outgoing references include the availability and `OF_POPULATED` gates, `of_device_alloc()`, MSI and reserved-memory setup, `of_device_add()`, and the failure cleanup helpers. Computed or unresolved references are not excluded by this ReferenceManager view.

The saved pseudocode and existing raw listing/source comparison agree: unavailable or already-populated nodes return NULL before this invocation claims the populated flag; allocation failure clears the flag; `of_device_add()` failure releases the platform device, then clears the flag and returns NULL; successful `of_device_add()` returns the device and leaves the flag set. The Image ignores the return of `of_reserved_mem_device_init_by_idx()` before `of_device_add()`, matching active source.

This distinguishes registration failure from a child driver's deferred probe. A nonzero `of_device_add()` result takes this helper's NULL/cleanup branch. If `of_device_add()` succeeds, it returns the device even though `bus_probe_device()` dispatches probing through a `void` interface; a driver's `-EPROBE_DEFER` therefore does not become this helper's registration error. The caller-level propagation and deferred-probe behavior are separately documented in `of-platform-device-create-add-failure-image-source-review-20261214.md` and `mtu3-host-of-platform-xhci-child-create-image-source-review-20261214.md`.

No source discrepancy or patch was found. This is static Image/source control flow only: it does not prove child registration, xHCI binding, probe execution, defer/retry, or controller operation on a boot. No #103 runtime attribution was used.
