# CCF consumer clock lookup: factory Image/source review

Factory Image: `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Candidate source files are active reconstruction
`drivers/clk/clkdev.c`, `drivers/clk/clk-devres.c`, and the OF-provider portion
of `drivers/clk/clk.c`.

## Exported functions and hashes

| Function identity | Image VA | Confidence/source correspondence | Export SHA-256 |
|---|---:|---|---|
| `clk_get` | `0xffffff80086aea40` | Exact KALLSYMS mapping in optional-clock report | `f4e197f017bc7c2c55b36feeb4db2e8232262cfe5291160a63dc282a8863a706` |
| `__of_clk_get_by_name` | `0xffffff80086ae7bc` | Inferred from `clkdev.c` flow, property strings and calls | `a107d19bad43943d5b742cc21c112d0476a6daecc5936f8115d956c15238e7e5` |
| `clk_get_sys` | `0xffffff80086ae910` | Inferred from lookup-list walk and source control flow | `bac189a33d27090dbb6128d722b408687eae5c5d46060a08c110924de5581538` |
| `__of_clk_get_from_provider` | `0xffffff80086b61f4` | Inferred from provider-list walk and callback dispatch | `fbdcda6900c8b1c07cbc4ef65fd983cce282da4bf2f56a3b34ce85b1f01dfbf7` |
| `__clk_create_clk` | `0xffffff80086b39d4` | Inferred handle allocation/list path | `ebb3fd61fbb202950fd1bebcdea7adace7280e6e197228c623fc6fb49cbc360a` |
| `__clk_get` | `0xffffff80086b56b8` | Inferred core-kref operation | `ed50453cb01ef7176a604f90ff473d3d6cc5d1d9fccab2d504444d9e42fe0661` |
| `__clk_free_clk` | `0xffffff80086b3b3c` | Inferred handle unlink/free path | `efaf6ed7f1ca24bf1daafb828399ed055af0c8538b7f19446d282cebbc3952d5` |

Corresponding raw exports are stored in this directory as
`clk-get-image-export-20261211.txt`,
`clk-get-provider-lookup-image-export-20261211.txt`,
`clk-get-sys-lookup-image-export-20261211.txt`,
`of-clk-get-provider-image-export-20261211.txt`,
`clk-create-handle-image-export-20261211.txt`,
`clk-ref-get-image-export-20261211.txt`, and
`clk-free-handle-image-export-20261211.txt`. The exact KALLSYMS entries for
the latter static helpers were not asserted; those labels above describe
source-corresponding bodies by their observed calls and control flow.

## Recovered path and parameters

`clk_get(dev, con_id)` receives the device in `x0` and connection name in
`x1`. The Image reads the device's OF node and name-related fields, and when
an OF node is present calls `0xffffff80086ae7bc` with `(node, dev_id, con_id)`.
If that result is valid, or is `-EPROBE_DEFER`, it returns it directly. For
other error pointers it falls back to `0xffffff80086ae910` (`clk_get_sys`)
using `(dev_id, con_id)`. Without a device/OF node it goes directly to that
fallback. This matches the active `clk_get()` and prioritizes firmware
description lookup over clkdev aliases.

`__of_clk_get_by_name()` receives `(np, dev_id, name)`. For a non-NULL name it
searches `clock-names`, obtains the index, then calls the Image OF parser for
`clocks` / `#clock-cells`. On a parsed specifier it calls
`0xffffff80086b61f4` (`__of_clk_get_from_provider`) with `(clkspec, dev_id,
name)`. A named clock with a valid index returns its provider error directly
(except that `-EPROBE_DEFER` is intentionally propagated); a missing name can
walk up to a parent that declares `clock-ranges`. A NULL node returns
`-ENOENT`. The Image property strings and bounded branch structure match
active `clkdev.c::__of_clk_get_by_name()` and `__of_clk_get()`.

`__of_clk_get_from_provider()` starts at `-EPROBE_DEFER`, takes the
`of_clk_mutex`, and walks the provider list for a matching provider node. It
dispatches to `get_hw` when set; otherwise calls `get`, preserves error
pointers, and converts a returned `struct clk *` through its hardware handle.
It then calls `__clk_create_clk(hw, dev_id, con_id)`, acquires the core
reference with `__clk_get()`, frees a handle whose core reference cannot be
acquired and returns `-ENOENT` in that case. No matching registered provider
leaves the initial `-EPROBE_DEFER`. The observed loop/callback/refcount order
matches active `drivers/clk/clk.c::__of_clk_get_from_provider()` and
`__of_clk_get_hw_from_provider()` at bounded scope. Existing
`clock-of-provider-image-source-review-20261211.md` separately covers the
factory onecell getter and provider registration/rollback.

`clk_get_sys()` takes its lookup mutex, scores clkdev entries by matching
device and connection names, creates a consumer handle from the selected
`clk_hw`, obtains a core reference, and returns `-ENOENT` when no entry or
usable core exists. Image list-field order and score/tie behavior match
active `clkdev.c::clk_find()`/`clk_get_sys()` at bounded control-flow scope.
`__clk_create_clk()` rejects error/NULL `hw`, allocates a `0x40`-byte handle,
stores `core`, `dev_id`, a duplicated connection name and `ULONG_MAX` as
`max_rate`, then inserts its list node under the prepare mutex. The matching
`__clk_get()` performs the core kref get-unless-zero; `__clk_free_clk()` removes
the handle from its core list and frees the duplicated name and handle. These
paths correspond to active `clk.c`; lock primitive and allocator internals
are covered separately and not re-audited here.

## USB optional-clock consequence

The saved `devm-clk-get-optional-stock-20261201.s` and
`mtu3-optional-clock-api-analysis-20261201.md` establish that the exact Image
`devm_clk_get_optional()` calls `clk_get()` and converts only `-ENOENT` to
NULL; it preserves `-EPROBE_DEFER` and other provider errors. Combined with
this lookup path and the separately captured live-DT tuple map, absent
`mcu_ck` can become NULL only when its named lookup and clkdev fallback end
in `-ENOENT`; the CCF consumer wrappers then tolerate that NULL. A registered
provider with a populated onecell slot can produce a handle; no provider
returns `-EPROBE_DEFER`. There is a second, materially different NULL path:
the factory onecell getter returns the slot verbatim for an in-range ID, even
when it is NULL; `__clk_get_hw(NULL)` and `__clk_create_clk(NULL, ...)` also
return NULL, and the Image `__clk_get(NULL)` path reports success. Thus a
registered provider with an in-range but unpopulated slot may return NULL
without an error. Because `get_ssusb_rscs()` tests `IS_ERR()` for mandatory
`sys_ck`, this state would pass that check; later NULL-tolerant clock calls
would also return success without gating hardware. This is a static failure
mode, not evidence that it occurred on #103. It reinforces that provider-add
success and resource-get success do not prove a populated or enabled USB
clock. An out-of-range onecell index returns `-EINVAL`, which optional-get
preserves rather than translating to absence.

These are source-path implications for the saved candidate tree, not proof of
the exact #103 final FDT or runtime provider-list contents.

## Scope and next work

MT6877 per-entry registration behavior is already covered at bounded scope in
`mt6877-clock-init-and-usb-supplier-audit-20261201.md`: the shared
`mtk_clk_register_gates()` logs and continues after an individual gate
constructor failure, returns zero after the loop, and the block probe ignores
that helper result before publishing the onecell provider. Combined with the
NULL-slot path above, the Image/source permits a registered provider whose
USB gate slot is NULL without a probe error. That is a possible static failure
mode only; whether it happened on #103 remains unknown.

This closes the exact-Image consumer lookup, provider-list dispatch, clkdev
fallback and handle-reference path at bounded source-flow scope. It does not
prove runtime provider registration/slot population, actual handle values on
#103, gate/parent/rate state, or LK watchdog servicing. Continue with the
remaining MTU3 instruction/helper parity and #103 FDT/bootargs/LK reset
attribution. Overall loading audit remains open. No build, test, config
generation, device operation or flash was performed.

## Selected MT6877 IFRAO provider slot correction (2026-12-14)

The generic CCF NULL-slot path above is not the selected IFRAO provider's
per-entry failure path. The exact factory bodies for `mtk_alloc_clk_data`,
`mtk_clk_register_gates`, and `mtk_clk_register_gate` match active source:
all onecell slots start as `ERR_PTR(-ENOENT)`, a failed gate constructor logs
and continues without changing that sentinel, and the onecell getter returns
the entry verbatim. With a matching IFRAO provider and failed ID 36, the CCF
path propagates `-ENOENT`; without a matching provider, the lookup's initial
`-EPROBE_DEFER` remains. Details and hashes:
`mt6877-ifrao-gate-onecell-slot-error-image-source-review-20261214.md`.
This narrows the applicability of the NULL-slot hypothesis; it does not
resolve runtime provider/slot state or #103 attribution. No source patch.
