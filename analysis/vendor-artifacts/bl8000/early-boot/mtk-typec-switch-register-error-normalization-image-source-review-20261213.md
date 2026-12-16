# Factory `mtk_typec_switch_register()` error normalization — 2026-12-13

## Result

The factory wrapper does **not** propagate the error pointer returned by the
generic `typec_switch_register()`. On that error branch it frees its 0x20-byte
record and returns `ERR_PTR(-EINVAL)`. The active reconstructed source
previously returned the original `sw` error pointer. This is a confirmed source
parity defect; `mux_switch.c` was minimally corrected to return
`ERR_PTR(-EINVAL)` on this branch. No build or runtime check was performed.

## Artifact identity and evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory KALLSYMS identifies `mtk_typec_switch_register` at
  `0xffffff8008bd15c4` (Image offset `0x00b515c4`); exact lookup:
  `mtk-typec-switch-register-kallsyms-20261213.txt`, SHA-256
  `5c302d1712800acacbb313f5b8c906b3222680c6a8eb7539624d68a51b339919`.
- Saved read-only Ghidra function export covers
  `0xffffff8008bd15c4..0xffffff8008bd16bf`, including decompiler output and
  raw AArch64 instructions. Export SHA-256:
  `bd7dc99ab1a9026bc47c414bf7526661ca13be158c910f3319c20a8e9f396bb7`.
- The export log records direct callers at `0xffffff80080fcd9c` and
  `0xffffff80080fd424`, plus an unresolved function caller at
  `0xffffff80080fd0d0`; the CFI jump-table thunk is at
  `0xffffff8009251ed4`. The FUSB304 caller listing shows its probe calling
  `mtk_typec_switch_register` at `0xffffff80080fcd9c`. That listing's SHA-256
  is `c29b68d8e4ef35e7f35c2a14923a3c22c54386f3d9426fb7528a65acb200d008`.

## Branch comparison

At `0xffffff8008bd1638..0xffffff8008bd1640`, the wrapper passes its device and
descriptor to generic `typec_switch_register()`. The returned pointer is
tested at `0xffffff8008bd1644..0xffffff8008bd1648`. On an error pointer, the
branch at `0xffffff8008bd1648` calls `kfree(record)` at
`0xffffff8008bd1650`, loads `-0x16` (`-EINVAL`) into the return register at
`0xffffff8008bd1654`, unlocks and returns. Therefore every generic error value
on this branch is normalized to `-EINVAL`. By contrast, a failed record
allocation returns `-ENOMEM` (`0xffffff8008bd1664..0xffffff8008bd1668`).

Active source is
`sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/typec/switch/mux_switch.c`,
`mtk_typec_switch_register()`. Its prior `return sw` propagated the generic
errno and disagreed with the observed factory branch. It now frees the record,
unlocks, and returns `ERR_PTR(-EINVAL)`. The pre-edit file SHA-256 was
`2b4874bd3034cd4da57da9ef8acf606674204654022d2b3a53584c5886cb5ed8`; the
post-edit file SHA-256 is
`71cca5055993ce69a23be6a82353064cdda7e4f3e2da0e73789163c2d38f6a31`.

## Related duplicate-parent scan

The same exported switch-wrapper body compares the list record's first qword
(`ldur x9,[x8,#-0x10]`, corresponding to record offset `+0`) against `dev` at
`0xffffff8008bd1600..0xffffff8008bd1608`. The record is allocated with
`kzalloc(..., 0x20)`, and this wrapper stores the generic handle at `+8` and
the list links at `+0x10/+0x18`; it contains no store to record `+0`. The
active source has the same field comparison and omits assigning `entry->dev`.
Thus the scan's field remains zero for entries created through this wrapper,
so it cannot detect a non-NULL parent on those records. This oddity is
confirmed as factory behavior and intentionally remains unchanged in source.

## Limits

This verifies the selected switch-wrapper function and its recorded FUSB304
probe callsite. It does not establish that the generic registration call fails
at runtime, determine which generic errno occurs, prove successful Type-C
registration on the device, or close the broader USB role/provider chain.
Other wrapper branches and compiled-object parity were not newly audited.
Static audit only; no config generation, build, test, device operation, boot,
or flash.

The address-keyed evidence index now includes this function at the
Image-SHA/address key. Regenerated index contains 337 functions and 989 unique
artifacts; its entry marks raw instructions, pseudocode and KALLSYMS data as
present and xrefs as partial (the saved log is not a complete indirect-call
inventory).
