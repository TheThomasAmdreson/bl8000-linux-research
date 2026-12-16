# Factory `device_add()` private initialization and name gate — Image/source review

## Identity and retained evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact KALLSYMS symbol: `device_add`, VA `0xffffff800887fad0`, Image offset `0x7ffad0`.
- Saved Ghidra 12.2 read-only/no-analysis evidence: `device-add-image-evidence-20261213.json`, SHA-256 `32e5f5f74686c830da2f2c0ec81be204866242a9b0eace90a1465d23b787ba25`. It contains the 651-instruction defined body, pseudocode, and exact-entry references (61 call refs and one data ref). This direct xref inventory does not rule out computed references.
- Existing full Image listing: `device-add-stock-disassembly-20261201.s`, SHA-256 `0e0660dac4f3978d29053a1689690c053a35b3c2bdb70e27202dc800634dbe6c`.
- KALLSYMS helper lookup: `device-add-private-name-kallsyms-lookup-20261213.txt`, SHA-256 `428202bf1d5ad1b6ee47dd57211479c9705d3d4fbc450a44291f12f3c8e7ba5f`.
- Active source: `drivers/base/core.c`, SHA-256 `eb1ee88663ebe01a35ca9b14ba7ce3220a912e948e86aed64c683658eb822f71`; `drivers/of/platform.c` SHA-256 `78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`.

## Factory branch and source mapping

At Image offsets `0x7ffaf8..0x7ffb08`, a null device or a failed device-reference acquisition returns `-EINVAL`. For a valid device, `0x7ffb0c..0x7ffb10` checks `dev->p`. When null, the inlined private initializer calls `kmem_cache_alloc_trace` at `0xffffff80083ecddc` with size `0xa8`; a null result takes the `-ENOMEM` path (`0x7ffbf8`). On success, the Image stores the device backpointer at `p+0x98`, calls exact KALLSYMS `klist_init` at `0xffffff800922b84c`, and initializes the deferred-probe list head at `p+0x88/+0x90`. These operations match `device_private_init()` at active `drivers/base/core.c:2479–2488`.

The next name path loads `dev->init_name` from `dev+0x70` (`0x7ffb14`). If non-null, it calls exact KALLSYMS `dev_set_name` at `0xffffff800887fa58` with `"%s"`, then clears `init_name` (`0x7ffb18..0x7ffb2c`). Otherwise it keeps the existing kobject name; only an absent name reaches bus-name-plus-ID fallback, and a still-empty name returns `-EINVAL` through the `name_error` cleanup. This matches `device_add()` at `drivers/base/core.c:2513–2548`; the private-init and name-error exits converge on the corresponding device-reference cleanup.

For the factory MTU3 creation route, the already reviewed `of_device_alloc()` calls `platform_device_alloc()`, which zero-allocates the platform object and invokes `device_initialize()`; that path leaves `dev->p` and `init_name` zero. `of_device_alloc()` then assigns a kobject name through `dev_set_name()` for the supplied bus ID or `of_device_make_bus_id()`. The factory device therefore takes the private-init branch, skips `init_name` conversion, and arrives at the parent-selection code with a name already set. This follows the active `drivers/of/platform.c:150–157` flow and the retained factory allocator review; it is static source-path evidence, not a claim about a particular runtime registration.

## Result and limits

The factory private allocation, initialization order, name conversion/fallback checks, and early error exits match active source at bounded scope. No source discrepancy or patch is indicated. The active `device_add()` function still has broader registration and unwind branches outside this review, including the later class/error paths tracked by the checklist. No compiled-object parity, #103 event attribution, build, test, config generation, device action, boot, or flash is inferred or performed.
