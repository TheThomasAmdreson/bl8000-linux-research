# Factory `of_fixed_clk_setup()` Image/source review

Date: 2026-12-11  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2fabb33f5432ab4df801059c35`  
Active source:
`sources/linux-4.19.191-stock-reconstruction/drivers/clk/clk-fixed-rate.c`,
SHA-256 `c3377fe2d7ab51059276de814720a7dd33b2af245e8e2aeeb9cc7e27c6dcc508`.

## Factory identities and ABI

Exact KALLSYMS excerpt `diagnostics/vendor-cpu-start-clock-symbols-20261126.txt`
(SHA-256
`ba31458882eb84798bcf6472d58e259ea8770bd21b2cee8d3dc9a9cb28143b7a`)
identifies:

| Factory function | Image VA | Image offset | Observed input |
|---|---:|---:|---|
| `_of_fixed_clk_setup` | `0xffffff80086bbb78` | `0x0063bb78` | `x0 = struct device_node *` |
| public `of_fixed_clk_setup` | `0xffffff8009c5b030` | `0x01bdb030` | `x0 = struct device_node *`; void init callback |
| `clk_hw_register` | `0xffffff80086b4bb4` | `0x00634bb4` | `x0 = NULL`, `x1 = struct clk_hw *` |
| `of_clk_src_simple_get` | `0xffffff80086b5c5c` | `0x00635c5c` | provider callback |
| `of_clk_add_provider` | `0xffffff80086b5cfc` | `0x00635cfc` | `(node, get, data)` |
| `clk_unregister` | `0xffffff80086b4bd0` | `0x00634bd0` | `struct clk *` on provider-add error |

The public wrapper is a five-instruction ARM64 body: save frame, direct `BL`
from `0x01bdb038` to `_of_fixed_clk_setup` at `0x0063bb78`, restore frame,
return. It discards the helper's pointer/error result, matching active
`of_fixed_clk_setup()`.

The helper instruction range `0x0063bb78..0x0063bcff` was disassembled from
the exact Image bytes with LLVM MC 23.1.5 (`aarch64-linux-gnu`). Address-bearing
instructions and direct-call targets are summarized below; the complete input
is retained in `vendor-4.19.Image`, so the byte evidence is reproducible.

## Reconstructed factory control flow

The private helper defaults `name` to `node->name`, initializes
`accuracy=0`, and then performs these operations:

1. The call at `0x0063bbc0` receives `node`, the literal
   `"clock-frequency"`, and an output pointer. Its negative result returns
   `ERR_PTR(-EIO)`. Target VA is `0xffffff8008e73970`; the property-reader
   identity is inferred from arguments/literal and active-source flow, not
   independently claimed as a KALLSYMS name.
2. The call at `0x0063bbe0` reads `"clock-accuracy"` into the zeroed local;
   its result is ignored (same inferred property-reader target VA
   `0xffffff8008e73970`). The call at `0x0063bbf4` targets
   `0xffffff8008e73b4c`, reads `"clock-output-names"` into the name pointer,
   and also ignores a missing property. These argument/literal-based helper
   identities are source correlations, not exact KALLSYMS labels.
3. At `0x0063bc24`, call target `0xffffff80083ecddc` receives a `0x30`-byte
   size and zeroing GFP flags. The Image requests a zeroed fixed-rate object.
   The object receives `fixed_rate` and `fixed_accuracy` at `+0x18/+0x20`, and
   a pointer to stack `clk_init_data` at `hw.init`. The stack data carries
   `clk_fixed_rate_ops`, the selected name, NULL parent names, zero parents,
   `CLK_IS_BASIC`, and zero VDD/rate-max extension fields.
4. It calls exact KALLSYMS `clk_hw_register(NULL, &fixed->hw)` at
   `0x0063bc60`. On nonzero return, it frees the allocated object and returns
   the error pointer; the free call at `0x0063bc70` targets
   `0xffffff80083eee54`. On success it loads `fixed->hw.clk` from `hw+8`.
5. It calls `of_clk_add_provider(node, of_clk_src_simple_get, clk)` at
   `0x0063bcb4`. Failure calls `clk_unregister(clk)` at `0x0063bcc4` and
   returns the provider error pointer. Success returns the `struct clk *`.

On that provider-add error branch, the Image/source unregisters the CCF handle
but does not call `clk_unregister_fixed_rate()` or otherwise free the
`0x30`-byte provider object after successful `clk_hw_register()`. This is a
failure-only retained allocation in the factory path; the public void wrapper
also discards the returned error. It does not affect the successful path, but
it is part of the recovered error behavior.

This matches active `_of_fixed_clk_setup()` and the inlined
`clk_hw_register_fixed_rate_with_accuracy()` constructor in
`clk-fixed-rate.c`, including ignored optional-property errors, root-clock
parentlessness, fixed-field offsets, CCF registration and OF-provider error
handling. The source path is static parity; it does not prove that the helper
ran or succeeded on attempt #103.

## Application to the USB `clk26m` root

The provenance-verified official boot-base + factory-DTBO FDT has
`/clocks/clk26m` with `compatible="fixed-clock"`,
`clock-frequency=0x018cba80` (26 MHz), and no `clock-output-names` property.
Merged FDT SHA-256:
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`.
Therefore this helper uses the default node name `clk26m`, matching the NULL
`parent_name` fallback used when registering factory `usbpll`. Combined with
the exact `clk_fixed_rate_ops` pointer table reviewed in
`mt6877-pll-ops-image-source-review-20261211.md`, the static CCF ancestry for
the USB PLL is: `usbpll` → fixed 26 MHz `clk26m`; the root has rate/accuracy
callbacks only and no prepare/enable gate callbacks. Exact `of_clk_init()`
ordering before platform-device initcalls is documented in
`usb-clock-phy-init-order-review-20261202.md`.

Open: whether LK passed this exact FDT (including all fixups) on #103; whether
`of_clk_init()` matched this node and the helper returned successfully; whether
the AP-MIXED provider, PLL entry and consumer lookup succeeded; and the
runtime CCF parent/state at that attempt. These static findings do not
attribute the historical ACM response to this exact clock path.

No source change, build, test, config generation, phone operation, boot or
flash was performed.
