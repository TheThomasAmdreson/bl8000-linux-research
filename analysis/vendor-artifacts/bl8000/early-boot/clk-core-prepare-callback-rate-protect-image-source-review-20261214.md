# Factory `clk_core_prepare()` VDD-level, callback and rate-protection branches

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`  
Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/clk/clk.c`  
Active source SHA-256: `a0ad9404dd6fcd1a3639f0f29bc3cd2f1b703ac1c3b65916b59961524f7d0c75`

## Evidence used

- Factory KALLSYMS names `clk_core_prepare` at VA `0xffffff80086b6bdc`; parameter `x0` is the core pointer. Its full saved raw listing is `clk-core-prepare-unprepare-stock-disassembly-20261202.s` (SHA-256 `5ee605fe6a3d809acdb0bc4f96849a1c3e751d89dbfdd9b407d15fa2fd816c1a`). The existing Ghidra pseudocode and instruction export is `clk-core-prepare-image-export-20261211.txt` (SHA-256 `2e4c2b5843c8f36e902a08183e023874ce263912c496b90f6ee24079c8376a3b`).
- The already-reviewed VDD-vote failure slice and comparison are `clk-core-prepare-vdd-unwind-image-instructions-20261214.s` and `clk-core-prepare-vdd-unwind-image-source-review-20261214.md`.
- The rate-protection call target was the only missing body. A focused export was made from the saved `bl8000-vendor-4.19-corrected` project using Ghidra 12.2 `analyzeHeadless -readOnly -noanalysis`; no Image import, analysis pass or project write was requested. Script: `ExportClkCoreRateProtect.java`. Combined raw instructions, recorded incoming references and pseudocode: `clk-core-rate-protect-ghidra-readonly-20261214.txt` (SHA-256 `c5be12dc9dbf78d159a803d064271624f06aa169496c76b35188c9e8878563b9`). The Function object is auto-named `FUN_ffffff80086b0d84`; the source-level name below is a behavior-based match, not a factory KALLSYMS label.
- An earlier REA `analyze_function` request for a wrong candidate address and a subsequent exact-address `read_function_instructions` request each reached the client 450-second timeout with no Evidence. These failed calls supplied no audit evidence; the saved-project export above is the evidence used here.

## Checked factory branches

### VDD-level selection

After the successful `clk_vote_rate_vdd(core, core->rate)` call at `0xffffff80086b6d98`, the Image checks the VDD-class pointer at core `+0xe0`. If present, it iterates `num_rate_max` at `+0x108` and the `rate_max[]` table at `+0x100`, skips zero table entries, and chooses the first index where the rounded-to-kHz core rate is no greater than the rounded-to-kHz table rate. The optimized instructions implement the same `DIV_ROUND_CLOSEST(value, 1000)` comparison seen in Ghidra's retained pseudocode. Exhaustion logs the greater-than-highest-Fmax diagnostic, produces `-EINVAL`, and writes the result to both adjacent vote fields (`+0xe8/+0xec`); this branch is also represented in active `clk_find_vdd_level()` at `clk.c:236–250`, called from `clk_core_prepare()` at `:936–938`. No factory/source discrepancy was found in the bounded lookup logic.

### Optional provider prepare callback and unwind

At Image `0xffffff80086b6e48`, the function loads `core->ops->prepare`; a null pointer leaves the return value zero and skips the callback. For a non-null pointer, the emitted indirect-call/CFI sequence validates the pointer against the compiled type range and invokes it with `core->hw` (core `+0x10`). This corresponds to active `clk.c:940–944`. The export shows stock trace-complete callbacks around this operation; their internal tracepoint implementation is outside this comparison.

On nonzero callback status, Image calls exact KALLSYMS `clk_unvote_rate_vdd()` at `0xffffff80086b0a0c`, clears the adjacent `+0xe8/+0xec` vote fields with a single 64-bit zero store, unprepares the parent, conditionally releases runtime PM when `rpm_enabled` is set, and returns the original callback status. Active `clk.c:946–956` does the same (`clk_unvote_rate_vdd`, zero both vote fields, then `unprepare`/`runtime_put`). The separate VDD-vote failure edge at `0xffffff80086b6d9c` was already reviewed and preserves the vote errno while taking its distinct direct-parent-unprepare return path.

### Prepare count and `CLK_SET_RATE_GATE`

The first-prepare success path rejoins the existing-count path. Image increments `prepare_count` at core `+0x80`; flags at `+0x70`, bit 0, gate the call at `0xffffff80086b6c18` to `0xffffff80086b0d84`. Ghidra's exact-entry body at that target checks NULL, recursively protects the parent only when this core's `protect_count` at `+0x84` is zero, then increments the count. Its raw body and pseudocode match active static `clk_core_rate_protect()` at `clk.c:783–795`; active `CLK_SET_RATE_GATE` is `BIT(0)` in `include/linux/clk-provider.h:28`, and the caller is `clk_core_prepare()` at `clk.c:958–965`. The target lacks a factory KALLSYMS name in the retained symbol extracts, so `clk_core_rate_protect` is a source-correlated identification, not an asserted binary symbol name.

## Conclusion and limits

The reviewed Image branches match the active source at bounded function/branch scope. No confirmed source discrepancy or patch resulted. This is generic CCF behavior: it does not identify which concrete MT6877 provider callback a particular USB clock invokes, establish that a USB clock has VDD-class metadata, or claim any branch ran at runtime. Checklist row 42 (MT6877 USB clock suppliers) remains Partial for remaining provider/helper coverage, inner parent/rate algorithms, runtime supplier state and factory LK/FDT/bootargs/source closure. The Image and Ghidra findings are static; no build, test, config generation, device access, boot or flash was performed.
