# MT6877 IFRAO gate registration and USB `sys_ck` onecell slot error path

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`  
Active reconstruction tree: `sources/linux-4.19.191-stock-reconstruction`

## Evidence and identities

The saved `bl8000-vendor-4.19-corrected` Ghidra project was queried with
Ghidra 12.2 in `-readOnly -noanalysis` mode. One batched export contains
pseudocode and raw Listing instructions for three exact factory entries:

| Factory KALLSYMS symbol | VA | Ghidra Function body |
|---|---:|---|
| `mtk_alloc_clk_data` | `0xffffff80086be590` | `0xffffff80086be590–0xffffff80086be63f` |
| `mtk_clk_register_gates` | `0xffffff80086be86c` | `0xffffff80086be86c–0xffffff80086be9a7` |
| `mtk_clk_register_gate` | `0xffffff80086c000c` | `0xffffff80086c000c–0xffffff80086c0137` |

The read-only batch is `mtk-clk-gate-register-batch-ghidra-readonly-20261214.txt`
(SHA-256 `c4d085969cf26acae57fd15c011e8c3489661cfc15117c42abc05c8f158919b7`).
Direct recorded body references are in
`mtk-clk-gate-registration-xrefs-ghidra-readonly-20261214.txt` (SHA-256
`cfe417c33decc7f47c515e222af8efcef35a7c6597e983e938ddc2b2d4367752`). The
ReferenceManager inventory is not a complete indirect-reference proof. The
factory symbol extraction is retained in
`ifrao-usb-gate-registration-kallsyms-lookup-20261213.txt`.

Active source hashes at review time:

- `drivers/clk/mediatek/clk-mtk.c`: `b456c4d7ed69dc13510ce0d058dc4264cdfa468015882ca4fa7207c009fc2c5c`
- `drivers/clk/mediatek/clk-gate.c`: `c4f7cb871fe9808724ea07422fd45f59e380d3f4b1aade5feb11adc784e9e303`
- `drivers/clk/mediatek/clk-mt6877.c`: `33baf331dbf65439e1900308aa87fa8742fd0db200846e8ac800555270235f98`
- `drivers/clk/clk.c`: `a0ad9404dd6fcd1a3639f0f29bc3cd2f1b703ac1c3b65916b59961524f7d0c75`

## Checked registration branches

1. `mtk_alloc_clk_data()` allocates the onecell structure and pointer array,
   sets `clk_num`, and fills every in-range entry with `ERR_PTR(-ENOENT)`.
   The factory pseudocode stores `0xfffffffffffffffe` (`-2`) into each slot;
   this matches active `clk-mtk.c:27–54`.
2. `mtk_clk_register_gates()` rejects a null onecell pointer with `-ENOMEM`,
   aborts on `syscon_node_to_regmap()` error, and treats a failed optional
   `pwr-regmap` lookup as a null power-regmap. It iterates 0x40-byte gate
   records, skips already populated non-error slots, and passes the name,
   parent, gate register offsets, bit, ops, flags, power status and power
   regmap to `mtk_clk_register_gate()`. This matches active
   `clk-mtk.c:104–151`.
3. If an individual gate constructor returns an error, the Image logs the gate
   name and continues the loop. It does not write NULL into that descriptor's
   onecell slot. A successful result is stored at `clk_data->clks[gate->id]`;
   after the loop the helper returns zero. This matches the active source.
4. `mtk_clk_register_gate()` allocates the gate object, fills
   `clk_init_data` and the `mtk_clk_gate` fields, calls `clk_register()`, frees
   the object only when registration returns an error, and returns that result.
   Factory field/argument flow matches `clk-gate.c:298–341`.

## Consequence for factory USB `sys_ck` and defer analysis

The factory IFRAO USB table maps `sys_ck` to ID 36 (`ifrao_ssusb`); the exact
descriptor and gate callbacks are in
`mt6877-ifrao-usb-gate-callbacks-image-source-review-20261211.md`. Active
`clk_mt6877_ifrao_probe()` allocates the onecell data, registers the gate
table, then calls `of_clk_add_provider()` (`clk-mt6877.c:2436–2455`). As
previously reviewed, an individual gate-entry error is not returned by the
gate-table loop and does not by itself prevent this provider publication.

This new helper-body evidence narrows the prior generic NULL-slot discussion:
for the selected IFRAO table, the standard `mtk_alloc_clk_data()` path leaves
an unregistered ID 36 as `ERR_PTR(-ENOENT)`, not NULL. The factory onecell
getter returns that entry verbatim. The reviewed CCF path propagates an error
pointer through `__of_clk_get_hw_from_provider()` and `__clk_create_clk()`;
thus this registered-provider/failed-ID branch yields `-ENOENT` to the
consumer, rather than a successful NULL clock or `-EPROBE_DEFER`. By contrast,
when no provider matches the phandle, `__of_clk_get_from_provider()` retains
its initial `-EPROBE_DEFER`. Active locations are `clk.c:4271–4315` and
`clk.c:3483–3500`.

The prior CCF report's NULL-slot behavior remains a valid generic CCF
possibility for a provider that actually supplies a NULL entry; this report
does not apply that generic possibility to the IFRAO table built through
`mtk_alloc_clk_data()`. It does not establish whether the factory provider
bound, whether its gate constructor succeeded, or what state existed in the
historical #103 attempt. No exact #103 runtime errno is inferred.

## Finding and limits

The three exact factory helper bodies match the active MediaTek source at the
checked bounded control-flow and field/argument scope. No source discrepancy
or kernel patch was found. The IFRAO provider registration, clock parent
chain, selected runtime slot/gate state and wider clock-provider closure
remain open; checklist row 42 remains Partial. This is static only: no build,
test, config generation, device access, boot or flash was performed.

## 2026-12-15 xHCI ID 51 application

The same 63-entry IFRAO allocation covers xHCI `sys_ck` ID 51
(`ifrao_ssusb_xhci`), not only the MTU3 ID 36 example described above. The
factory IFRAO probe's raw listing passes count 63 to both
`mtk_alloc_clk_data()` and `mtk_clk_register_gates()`, then attempts provider
publication. Therefore an individual ID 51 gate-constructor error also leaves
the initialized `ERR_PTR(-ENOENT)` sentinel in place; it cannot produce an
in-range NULL slot. The exact xHCI consumer/error consequence and the separate
allocator-failure caveat are recorded in
`xhci-sys-ck-onecell-slot-image-source-correction-20261215.md`. This is a
static branch update, not a claim about a provider or slot on a particular
boot.
