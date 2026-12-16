# Factory IFRAO probe ignores clock-data and gate-registration errors

Date: 2026-12-15  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`  
Factory KALLSYMS symbol: `clk_mt6877_ifrao_probe`, Image offset
`0x641cb8`, VA `0xffffff80086c1cb8`, body through offset `0x641d57`.

## Evidence facets

- Exact Image raw instructions: `clock-evidence/clock-code.s`, SHA-256
  `84ae117e856c9022d2bd7425b9ad723ebda5d9ad85ae8c43dd405955fc694f8f`,
  offsets `0x641cb8..0x641d57`.
- Saved-project Ghidra pseudocode and raw body:
  `clock-evidence/mt6877-usb-provider-probes-pseudocode-20261211.c`,
  SHA-256
  `42694a7b10eeaaf520c10d41cf590f71d276cbe4aec32f595023e2906a8d1c1c`.
  The Ghidra Function body is `0xffffff80086c1cb8..0xffffff80086c1d57`;
  no new export or database mutation was needed. Direct call sequence is
  explicit in the listing; a complete xref inventory is not required for
  this bounded data/return-flow claim.
- Related exact Image functions already indexed: `mtk_alloc_clk_data`
  (`0xffffff80086be590`), `mtk_clk_register_gates`
  (`0xffffff80086be86c`), `of_clk_add_provider`
  (`0xffffff80086b5cfc`), `of_clk_src_onecell_get`
  (`0xffffff80086b5c6c`) and `syscon_node_to_regmap`
  (`0xffffff8008c04a10`). Their bounded branches are in
  `mt6877-ifrao-gate-onecell-slot-error-image-source-review-20261214.md`,
  `clock-of-provider-image-source-review-20261211.md`, and
  `syscon-node-regmap-image-source-review-20261211.md`.
- Current active source hashes: `clk-mt6877.c`
  `33baf331dbf65439e1900308aa87fa8742fd0db200846e8ac800555270235f98`,
  `clk-mtk.c`
  `b456c4d7ed69dc13510ce0d058dc4264cdfa468015882ca4fa7207c009fc2c5c`,
  `clk.c`
  `7a3699dda6d9a6dba34844ff8179055a7612cae51ba76b4281aee2171d87ec12`,
  and `syscon.c`
  `3a1142fabc4b840576d29dcbfe869e2ff211965f15d1a14ff6b374d789877946`.

## Factory call and return flow

The Image loads the provider node from `pdev+0x308`, calls
`mtk_alloc_clk_data(63)`, and saves the pointer in `x20`. It then calls
`mtk_clk_register_gates(node, ifrao_clks, 63, clk_data)`. The returned
integer is not tested or saved. The probe next calls
`of_clk_add_provider(node, of_clk_src_onecell_get, clk_data)`, checks only
that call's result to decide whether to log, and returns that result. Active
`clk_mt6877_ifrao_probe()` has the same statements at
`drivers/clk/mediatek/clk-mt6877.c:2436–2462`; no source discrepancy was
found.

Two distinct earlier failures are therefore masked by the factory caller:

1. If `mtk_alloc_clk_data(63)` returns NULL, the gate helper detects NULL
   and returns `-ENOMEM`, but the IFRAO probe ignores that result and still
   passes NULL as provider callback data. If `of_clk_add_provider()` can
   allocate its record, the saved factory FDT has no assigned-clock defaults
   to reject the registration, so the provider can be published with NULL
   data. A later onecell lookup dereferences `clk_data->clk_num` before
   returning an entry; this conditional low-memory path can fault in the
   consumer instead of returning a clean clock error.
2. With valid `clk_data` but a `syscon_node_to_regmap(node)` failure,
   `mtk_clk_register_gates()` returns that errno before constructing any
   gates. The caller ignores it and still tries provider registration. The
   allocated onecell array starts with `ERR_PTR(-ENOENT)` in every slot, so
   if provider publication succeeds, ID 51 lookup returns `-ENOENT`. This
   is distinct from an absent OF clock provider, which gives the consumer
   lookup's initial `-EPROBE_DEFER`.

`syscon_node_to_regmap()` itself first searches its cache and, on a miss,
attempts `of_syscon_register(node)` inline. Thus absence of a previously
cached syscon regmap is not by itself a defer; mapping, resource, compatible,
allocation or regmap initialization errors can still be returned. The
authenticated FDT node is compatible with both
`mediatek,mt6877-infracfg_ao` and `syscon`, and provides resource 0.

The IFRAO gate-loop behavior is separate: individual clock-constructor
errors are logged and leave the corresponding `ERR_PTR(-ENOENT)` sentinel;
the loop continues. The caller's unchecked return adds an earlier
whole-table failure path for the regmap setup. These static branches explain
why an IFRAO provider can exist while its USB clock request fails, without
asserting that any such failure happened.

## Limits

This establishes the factory Image's unchecked return flow and parity with
the active reconstruction. It does not show allocation failure, regmap
failure, provider publication or consumer fault at runtime. No source patch
is appropriate: these unchecked branches are present in the factory Image
and the active source matches them. No build, test, config generation,
device access, boot or flash was performed.
