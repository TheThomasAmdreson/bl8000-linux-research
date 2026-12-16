# Factory `sysfs_remove_groups()` — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS: `sysfs_remove_groups` at `0xffffff80084b39b4`; next helper
`sysfs_remove_group` at `0xffffff80084b38a4`.  
Active source: `fs/sysfs/group.c:279–289`, SHA-256
`4376262afa60ec1084ecca0034da9851280478855c4651a20c87f5e240a97ff2`.

## Saved Ghidra evidence

The saved Ghidra 12.2 project was queried once for the missing function at its
exact KALLSYMS entry using `-readOnly -noanalysis`; no import or reanalysis.
Export: `sysfs-remove-groups-image-evidence-20261214.json`, SHA-256
`b63823d79aaaf51ebf01e0cd4fe3b95388ef8c03d40b6bbac75e6fa5ce6a4c64`.
It contains 19 instructions, pseudocode, and 21 recorded incoming references.
Ghidra labels the function `FUN_ffffff80084b39b4`.

## Loop and call comparison

The Image returns immediately when `groups` is NULL or `groups[0]` is NULL.
Otherwise it initializes index 1, calls `sysfs_remove_group(kobj, groups[0])`,
loads subsequent pointers by index, and repeats until a NULL entry. The raw
instructions show `x0=kobj`, `x1=groups[i]`, the direct branch to
`0xffffff80084b38a4`, and the NULL termination test. The pseudocode expresses
the same loop but omits the second call argument in its rendered call; raw
register setup and the callee ABI establish that argument.

This matches active `sysfs_remove_groups()` exactly: NULL array guard, forward
iteration over the NULL-terminated group array, and one
`sysfs_remove_group(kobj, groups[i])` per entry. The callee's group/file removal
body is separately compared in `device-add-groups-image-source-review-20261213.md`.
No source discrepancy or patch was found.

## Scope limits

This closes the list wrapper at bounded control-flow scope; it does not claim
that each group exists or that kernfs removal succeeds at runtime. No #103 or
pstore inference. No build, test, config generation, device access, boot, or
flash was performed.
