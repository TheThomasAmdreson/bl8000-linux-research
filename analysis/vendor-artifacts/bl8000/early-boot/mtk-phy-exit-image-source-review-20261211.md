# MTK T-PHY `mtk_phy_exit()` raw Image recheck

Factory `vendor-4.19.Image` SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
`mtk_phy_exit` spans Image offset `0x00606944..0x00606a1c` (VA
`0xffffff8008686944`, size `0xd8`). Raw AArch64 bytes decoded with LLVM
objdump are saved in `mtk-phy-exit-image-disassembly-20261211.s`, SHA-256
`60e49ff8834ebada6e6882b15fce01d120524ec9face8c7dc141245e2538361c`.

The direct raw disassembly confirms the existing semantic reconstruction in
`mtk-tphy-exit-source-review-20261202.md`:

- Resolve `instance` from `phy->drvdata`, `tphy` from the parent device, and
  read instance type at `instance+0x3c`.
- For USB2 type 3, run the indexed `avoid_rx_sen_degradation` register cleanup
  only if both its guards are true, then remove `instance->phy_root`.
- For USB3 type 4, remove `instance->phy_root`; other types skip proc cleanup.
- For every type, disable then unprepare `instance->ref_clk`, then disable and
  unprepare `tphy->u3phya_ref`; return zero.

Call targets resolve to `proc_remove` and the already reviewed `clk_disable`
and `clk_unprepare` wrappers. Active `phy-mtk-tphy.c` matches this bounded
control flow. This is a raw-byte corroboration of the earlier review, not a
compiler-byte comparison or runtime claim. The wider T-PHY probe/xlate,
provider/defer and USB runtime edges remain open. No source change, build,
test or device action was made.
