# Factory `device_remove_properties()` — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS: `device_remove_properties` at `0xffffff800888e1a8`, called
from `device_del()` at `0xffffff800888e1c0`.  
Active source: `drivers/base/property.c`, SHA-256
`bc82c731e2aadd2d4e766495cd82a7e57f4fb9921283415379c1a5f6cfd77869`.

## Saved Ghidra evidence

The saved Ghidra 12.2 project was queried once with `-readOnly -noanalysis`
for the missing function at its exact KALLSYMS entry. No Image import or
reanalysis was performed. Export:
`device-remove-properties-image-evidence-20261214.json`, SHA-256
`e4de29a0f335012891230db4027c609580ae4dbeced2cc2858ef5a001aba094f`.
It contains 61 raw instructions, pseudocode, and eight recorded incoming
references. Ghidra names the function `FUN_ffffff800888e1a8`; KALLSYMS and the
`device_del()` callsite identify it as `device_remove_properties()`.

## Checked branches and source mapping

The Image first implements `dev_fwnode(dev)`: when `dev->of_node` is present,
it selects the embedded `of_node->fwnode`; otherwise it uses `dev->fwnode`.
The observed device offsets (`of_node +0x2f8`, `fwnode +0x300`) agree with the
factory-backed device layout references. This matches active
`drivers/base/property.c::dev_fwnode()`.

For a non-NULL firmware node, the Image compares its `ops` pointer with the
factory property-set fwnode-ops object. If it is a property-set node, it calls
the primary-fwnode setter with NULL and retains the property-set pointer for
the ownership check. Otherwise, it checks the secondary fwnode; only when
that node is a property set owned by this device does it clear the secondary
association. The common tail frees entries and the property-set allocation
only when `pset->dev == dev`; unrelated or differently owned nodes are left
alone. Raw instructions show the corresponding setter calls, owner comparison,
NULL-terminated entry loop, and two frees.

This matches active `drivers/base/property.c:21–42,251–256,886–918,956–980`:
`to_pset_node()` performs the ops identity check, `set_primary_fwnode()` and
`set_secondary_fwnode()` clear the selected association, and `pset_free_set()`
releases property entries and the set. No source discrepancy or patch was
found.

## Scope limits

This closes the Image function's main branch structure against active source.
It does not establish whether an MTU3 or xHCI device has a property-set
secondary node at runtime, whether removal occurs during boot, or whether any
property entry is freed on a particular run. The report does not infer a
runtime path from #103 or pstore. No build, test, config generation, device
access, boot, or flash was performed.
