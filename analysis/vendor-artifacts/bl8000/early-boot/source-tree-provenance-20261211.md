# Provenance of the `bl8000-linux-4.19` worktree — 2026-12-11

## Verified Git identity

`sources/bl8000-linux-4.19/.git` points to the Xiaomi repository's linked
worktree metadata at
`sources/xiaomi-kernel-ruby/.git/worktrees/bl8000-linux-4.19`. The worktree
remote is `https://github.com/MiCode/Xiaomi_Kernel_OpenSource.git`; the
checked-out branch is `bl8000-4.19`, but its HEAD is commit
`914ba8403bb3a957ed37b99dcecdbafce9d16121` (2023-02-23,
`Kernel: Xiaomi kernel changes for Redmi Note 12 Pro Android S`). The
worktree has 28 tracked modified paths overall, so some files contain local
changes; the directory name and branch name alone do not establish device
provenance.

## Checked boot-critical files

Read-only Git status for these paths is clean relative to that Xiaomi HEAD:

- `arch/arm64/boot/dts/mediatek/mt6877.dts`
- `drivers/usb/mtu3/`
- `drivers/phy/mediatek/phy-mtk-tphy.c`
- `drivers/clk/mediatek/clk-mt6877.c` and `clk-mt6877.h`
- `drivers/watchdog/mtk_wdt.c`

The MT6877 USB node in that DTS describes two PHY consumers (`u2port0` and
`u3port0`), `dr_mode = "otg"`, and `maximum-speed = "high-speed"`. This is
not the #103 USB2-only candidate DTB, and the final LK FDT for #103 remains
unattributed. Do not copy these values into a BL8000 DT reconstruction on the
basis of this worktree.

## Audit rule

Treat the clean Xiaomi-base files above as structural/architectural comparison
material only. A source-level claim about BL8000 must be supported by the
factory Image, captured factory config/DT, or a separately authenticated
BL8000-specific artifact. Local modifications in the 28 other paths must be
checked individually before calling any of them BL8000 source. The active
reconstruction remains
`sources/linux-4.19.191-stock-reconstruction`; this note does not change it.

Evidence collected with read-only `git remote -v`, `branch --show-current`,
`rev-parse`, `log -1`, and path-limited `status`; no source files were changed
in the donor worktree.
