# Factory TCPC consumer check: MT6370 vs MT6360 — 2026-12-10

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. The existing KALLSYMS decoder validates
all 168,096 symbols and recomputed marker offsets before applying its name
filter. Query `--match mt6370` returned no symbol name containing `mt6370`;
the filtered output contains only the decoder's unrelated default PWM matches.
Byte-string count in the same Image: `mt6370`/`MT6370` = 0;
`mt6360`/`MT6360` = 420.

Positive MT6360 evidence already established: factory KALLSYMS names
`mt6360_regmap_fops` at `0xffffff8009e852b0`; the exact factory caller passes
that table to `rt_regmap_device_register_ex`, and the caller probes VID `0x29cf`,
PID `0x6360`. Its register map also matches the active MT6360 descriptor table.

The active target defconfig sets `CONFIG_TCPC_MT6360=y` (line 316) and does not
set `CONFIG_TCPC_MT6370`. The active TCPC Kconfig explicitly gives MT6370
`default n`. Therefore do not treat the donor `tcpc_mt6370.c` as a factory
consumer or transfer its callbacks into the MT6360 audit. Current factory
symbol and string evidence strongly supports MT6370 not being built into this
Image. This check cannot prove the absence of an unnamed or differently named
consumer, but no such evidence has been found; there is no positive basis for
an MT6370 callback-table comparison in the current boot-audit scope.

No Image or active kernel source was changed. No build, test, or device
operation was performed.
