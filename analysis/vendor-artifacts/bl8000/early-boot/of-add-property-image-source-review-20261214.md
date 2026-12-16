# Factory `of_add_property()` vs active source

## Identity and evidence

- Factory Image SHA-256:
  `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
- Factory KALLSYMS identifies `of_add_property` at
  `0xffffff8008e71754`; body ends `0xffffff8008e7181b`.
- Saved-project Ghidra 12.2 read-only/no-analysis pseudocode and raw listing:
  `of-add-property-target-ghidra-readonly-20261214.txt`; entry references:
  `of-add-property-xrefs-ghidra-readonly-20261214.txt`.
- Same-Image KALLSYMS call/data target identities:
  `of-add-property-targets-kallsyms-20261214.txt`.
- Active implementation: `drivers/of/base.c:1730–1770`;
  factory-backed `device_node.properties` anchor is documented in
  `device-node-fwnode-gap-image-source-review-20261213.md`.

## Branch comparison

Factory and active source match in the reviewed paths:

1. Factory acquires `of_mutex` (`mutex_lock`,
   `0xffffff800923e594`), then `devtree_lock`
   (`_raw_spin_lock_irqsave`, `0xffffff8009242ba8`), clears
   `prop->next`, and begins at `np + 0x58`, matching the audited
   `np->properties` anchor and `__of_add_property()` setup.
2. It walks the property list, comparing the new property name to every
   existing property name with `strcmp` (`0xffffff800808c72c`). A duplicate
   unlocks the spinlock and produces `-EEXIST`; the common tail releases
   `of_mutex` and returns that error. This matches `__of_add_property()`'s
   duplicate return and `of_add_property()` lock/error flow.
3. If no duplicate exists, factory appends the property at the list tail,
   unlocks `devtree_lock`, calls `__of_add_property_sysfs()` at
   `0xffffff8008e75d90`, ignores that helper's return value, sets the
   `of_add_property()` result to zero, unlocks `of_mutex`, and returns zero.
   Active `base.c:1756–1770` has the same order and intentionally ignores the
   sysfs helper return value. The helper's detailed Image/source comparison is
   `of-add-property-sysfs-helper-image-source-review-20261214.md`.
4. Active source conditionally calls `of_property_notify()` after releasing
   `of_mutex`. No corresponding factory call appears in the saved function.
   The archived autoconf does not define `CONFIG_OF_DYNAMIC`, so active
   `of_property_notify()` compiles to an inline no-op in
   `drivers/of/of_private.h`; that is consistent with the Image. The archived
   config's provenance is not cryptographically bound to the Image, so this
   is supporting context rather than proof of the config that built it.

Factory call target addresses for mutex/spin lock and unlock are exact
KALLSYMS matches in the target map. Direct xrefs include the MTU3 gadget
pullup call at `0xffffff8008ca9fbc`; Ghidra also records one DATA ref at
`0xffffff80092d8790` whose role is not established.

No source discrepancy was found and no patch was made. Active source hashes:
`drivers/of/base.c`
`714fcb01b76383c5a157f7973372367abbd28f0cee06fc34cec3c80a5ec50440`,
`drivers/of/of_private.h`
`93baed70400705d60eb3bea035849e77428b6b24d7b5c56108fc4dda14c5b20d`, and
`include/linux/of.h`
`39b5782d3581064e7de3d211e5d7ee2c79e1c10340b6c5f6653068ce4107a446`.

This closes the list/lock portion of the gadget-ready property-add path at
bounded static scope; it does not establish that the call ran on a particular
boot or that sysfs/kernfs creation succeeded. The nested sysfs helper and
`safe_name()` have separate reports. Row 66 remains Partial for broader
MTU3/xHCI/USB startup and provider closure. Static only; no build, test,
config generation, device access, boot, or flash.
