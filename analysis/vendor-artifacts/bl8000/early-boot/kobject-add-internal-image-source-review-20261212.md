# `kobject_add_internal()` — factory Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Image VA: `0xffffff800922d2fc` (Image offset `0x11ad2fc`). The call from
`kobject_add()` at `0xffffff800922c690` reaches this entry; device registration
comes from the wrapper call in `device_add()` at `0xffffff800887fcb0`.  
Active source: `sources/linux-4.19.191-stock-reconstruction/lib/kobject.c:217–264`.

## Evidence and checked paths

The saved Ghidra 12.2 project was exported read-only/no-analysis for this
function because the prior index contained no body evidence. The export has
279 instructions over four body ranges, five incoming references, and
pseudocode. The JSON SHA-256 is recorded alongside the export. There is no
separate data table needed for this function (`data_tables: not_required`).
Export JSON SHA-256: `f9c49996546cb6b5debdd25645375260aa095ade3bc658a23cb12cd8b899b28f`.

The following paths correspond to active source semantics:

* Null `kobj` returns `-ENOENT`; null/empty name enters the warning/fatal
  diagnostic path. This matches the early checks at source lines 223–231.
* Parent selection takes a reference to the existing parent. If absent and a
  kset exists, it selects the kset kobject as parent, joins the kset list, and
  stores the parent. The list insertion and lock/unlock calls in the Image are
  consistent with `kobj_kset_join()` and the parent/kset setup at lines
  233–244.
* The Image then performs sysfs directory creation and the ktype/default
  attribute/group population path. Failure unwinds created sysfs state and
  kset membership, drops the parent reference, clears `kobj->parent`, and
  returns the failure; success sets bit 1 at `kobj+0x3c` (`state_in_sysfs`)
  and returns zero. This matches `create_dir()` at lines 83–134 and the
  success/error handling at lines 247–262 at bounded control-flow level.
* The duplicate-name (`-EEXIST`) branch returns `-EEXIST` after its specific
  diagnostic; other failures use the generic diagnostic and preserve the
  underlying error. Image cleanup is reached before either return.

## Limits

This establishes semantic agreement for the registration and rollback paths,
not compiled-object parity. The binary inlines or expands portions of
`create_dir()` and sysfs helpers, and this review does not close the internals
of every sysfs helper or prove exact lock/refcount implementation details.
The Ghidra pseudocode has generic names and inferred structure offsets;
addresses and branch edges are the primary evidence. No confirmed source
discrepancy was found, so no kernel source patch was made. No build, test,
configuration generation, device action, boot, or flash was performed.
