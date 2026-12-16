# Factory xHCI `sys_ck` onecell slot error path — correction

Date: 2026-12-15  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`  
Active tree: `sources/linux-4.19.191-stock-reconstruction`

## Correction

The 2026-12-14 xHCI provider review described an in-range NULL slot for IFRAO
ID 51 if that gate's constructor failed. That was incorrect for the factory
MT6877 provider path: it applied a generic CCF possibility without following
the exact onecell allocator used by IFRAO.

Factory `clk_mt6877_ifrao_probe()` at Image offset `0x641cb8` passes count 63
to `mtk_alloc_clk_data()` at `0x63e590` (callsite `0x641ce0`) and passes the
same count plus the gate-table pointer and allocated data to
`mtk_clk_register_gates()` at `0x63e86c` (callsite `0x641cf0`). It then calls
`of_clk_add_provider()` at `0x635cfc` regardless of the gate-loop return.
The active source does the same at `clk-mt6877.c:2436–2455`; its
`CLK_IFRAO_NR_CLK` is 63 and `CLK_IFRAO_SSUSB_XHCI` is ID 51.

Factory `mtk_alloc_clk_data()` at `0xffffff80086be590` initializes every
allocated in-range slot to `ERR_PTR(-ENOENT)`. Factory
`mtk_clk_register_gates()` at `0xffffff80086be86c` stores a new clock pointer
only on constructor success. On an individual constructor error it logs and
continues, leaving the initialized sentinel in place. The active source
matches at `clk-mtk.c:27–54,104–151`; the constructor and error cleanup match
at `clk-gate.c:298–341`. Therefore:

- If provider phandle `0x45` is absent from the CCF provider list when xHCI
  requests `sys_ck=<0x45 0x33>`, lookup can return `-EPROBE_DEFER`.
- If the provider is present and the ID 51 gate constructor failed, the
  onecell getter returns `ERR_PTR(-ENOENT)`. The mandatory xHCI
  `devm_clk_get("sys_ck")` path sees an error and propagates `-ENOENT`; it
  does not receive a successful NULL clock.
- If registration succeeds, the slot contains the registered clock. Its
  later enable callback can still fail through the separately audited
  `clk_prepare_enable()` path.

Allocation failure is a separate edge: the factory probe ignores the NULL
return from `mtk_alloc_clk_data()` and the error return from
`mtk_clk_register_gates()`, then attempts provider registration with the
resulting pointer. The onecell getter dereferences its data argument and has
no NULL guard. Do not model this as an in-range NULL slot or infer that it
occurred.

## Evidence and bounds

The exact IFRAO probe call sequence and 63-entry count are retained in
`clock-evidence/clock-code.s`, bounded offsets `0x641cb8–0x641d57`, and
`mt6877-clock-init-and-usb-supplier-audit-20261201.md`. Exact helper
instructions/pseudocode and KALLSYMS identity are recorded in
`mt6877-ifrao-gate-onecell-slot-error-image-source-review-20261214.md`,
`mtk-clk-gate-register-batch-ghidra-readonly-20261214.txt`, and
`ifrao-usb-gate-registration-kallsyms-lookup-20261213.txt`. The exact
consumer property and mandatory error return are in
`xhci-sys-ck-provider-defer-image-source-fdt-review-20261214.md`.

This corrects the possible return value for a present provider with a failed
ID 51 gate registration. It does not show whether the IFRAO provider
registered, whether `clk_register()` succeeded for ID 51, what the slot
contained at any boot, or which branch was reached by xHCI. No source code
change, build, test, config generation, runtime operation, or #103 attribution
was performed.
