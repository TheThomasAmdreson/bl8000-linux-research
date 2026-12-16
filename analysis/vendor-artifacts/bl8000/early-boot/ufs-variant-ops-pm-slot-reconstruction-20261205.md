# UFS variant-ops PM callback slot reconstruction — 2026-12-05

## Factory call-site evidence

Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`,
SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

* `ufshcd_resume` loads the resume callback at `hba->vops + 0x90` and invokes
  it with `(hba, pm_op)`. The KALLSYMS inventory identifies the MediaTek
  callback `ufs_mtk_resume` at VA `0xffffff8008c53918`.
* The factory suspend path loads its callback at `hba->vops + 0x88` and
  invokes `(hba, pm_op)`. KALLSYMS identifies `ufs_mtk_suspend` at VA
  `0xffffff8008c537cc`.
* Successful resume calls the slot at `vops + 0x78` with `hba` (the listing
  also leaves `w1=1`); the target symbol inventory identifies
  `ufs_mtk_apply_dev_quirks` at VA `0xffffff8008c53710`. Its source signature
  accepts only `hba`, so the extra register argument is ignored by that C ABI.
* Independent source/Image evidence places the `program_key` callback slot at
  `vops + 0xb0`; the exact factory MTK object leaves that slot NULL.

Raw caller instructions are in
`ufshcd-pm-wrappers-stock-disassembly-20261205.s` and
`ufshcd-suspend-stock-disassembly-20261205.s`; function names are in
`ufs-stock-feature-kallsyms-20261204.txt`.

## Source correction

The active `struct ufs_hba_variant_ops` previously placed `suspend` at `+0x80`
and `resume` at `+0x88`, while its later `program_key` field already matched
the Image at `+0xb0`. The existing opaque pointer had been placed after
`phy_initialization`, which preserved later offsets but did not account for
the PM callback addresses. Moved that single opaque pointer to the slot after
`apply_dev_quirks`, before `suspend`. This predicts:

| Member | Source offset after correction | Factory evidence |
|---|---:|---|
| `apply_dev_quirks` | `+0x78` | resume callback call site and MTK symbol |
| opaque callback slot | `+0x80` | inferred unknown pointer slot |
| `suspend` | `+0x88` | factory suspend indirect call |
| `resume` | `+0x90` | factory resume indirect call |
| `dbg_register_dump` | `+0x98` | source sequence prediction |
| `phy_initialization` | `+0xa0` | source sequence prediction |
| `device_reset` | `+0xa8` | source sequence prediction |
| `program_key` | `+0xb0` | independent Image/source anchor |

The opaque slot remains unnamed. The offsets are arithmetic from the declared
pointer-sized members; no compiler record-layout probe or build has been run
for this correction. Named PM callbacks are now in their Image-observed
positions when assigned through the existing designated MTK initializer.
