# `xhci_mem_init` failure unwind: factory Image / source review

Date: 2026-12-14  
Scope: one bounded startup-critical branch in `xhci_mem_init`; static review only.

## Identity and evidence

- Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`
- Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- KALLSYMS symbol: `xhci_mem_init`, VA `0xffffff8008cbb31c`; next symbol `xhci_segment_alloc` at `0xffffff8008cbc98c`.
- Reviewed factory body: split Ghidra ranges `0xffffff8008cbb31c..0xffffff8008cbb533`, `0xffffff8008cbb538..0xffffff8008cbbb7b`, `0xffffff8008cbbb80..0xffffff8008cbbcb7`, `0xffffff8008cbbcbc..0xffffff8008cbc613`, `0xffffff8008cbc61c..0xffffff8008cbc943`, `0xffffff8008cbc94c..0xffffff8008cbc98b`.
- Relevant call-site tail: `0xffffff8008cbbb84..0xffffff8008cbbb9c`.
- Saved proof: `xhci-mem-init-stock-disassembly-20261214.s`, `xhci-mem-init-ghidra-pseudocode-20261214.c`, `xhci-mem-init-xrefs-out-20261214.txt`, and `xhci-mem-init-kallsyms-lookup-20261214.txt` in this directory. The binary and all exports are read-only evidence.

## Checked branch

At `0xffffff8008cbbb84`, the Image converges on a shared failure tail, calls:

1. `0xffffff8008cae108` — KALLSYMS resolves to `xhci_halt`;
2. `0xffffff8008cae4e0` — KALLSYMS resolves to `xhci_reset`;
3. `0xffffff8008cba930` — KALLSYMS resolves to `xhci_mem_cleanup`;
4. returns `0xfffffff4` (`-ENOMEM`), subject to the function's stack-canary check.

The saved outgoing-reference list records all three calls from `0xffffff8008cbbb88`, `0xffffff8008cbbb90`, and `0xffffff8008cbbb98`. The factory assembly explicitly materializes `-ENOMEM` at `0xffffff8008cbbb9c`.

Active source `sources/linux-4.19.191-stock-reconstruction/drivers/usb/host/xhci-mem.c:2595-2599` has the same ordered `fail:` sequence: `xhci_halt(xhci)`, `xhci_reset(xhci)`, `xhci_mem_cleanup(xhci)`, then `return -ENOMEM;`. The failure gotos in the reviewed source allocation/setup body converge on this label. This confirms parity for the common failure-unwind tail; it does not prove that every factory allocation branch or helper has source-equivalent semantics.

## Limits / next evidence

This is not a full-function equivalence claim. Factory `xhci_mem_init` contains extra vendor-specific branches and helper calls beyond the familiar source path. Their identities, data structures and control-flow semantics need separate Image/KALLSYMS/source reviews before attributing them. This review does not establish which failure occurred at runtime or explain any attempt-103 behavior. No code change is justified by this bounded comparison.

Next: take one additional bounded branch in the same factory function, identify its direct callees from the saved exports and KALLSYMS, and compare only against the corresponding source implementation. Keep vendor-specific paths separate from upstream/Xiaomi analogies.
