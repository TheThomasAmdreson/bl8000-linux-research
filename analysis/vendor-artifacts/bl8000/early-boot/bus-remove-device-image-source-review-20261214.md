# Factory `bus_remove_device()` — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Exact factory KALLSYMS: `bus_remove_device`, VA `0xffffff8008883dd4`.  
Active source: `drivers/base/bus.c`, SHA-256 `69027f3878a9b8e382bd00d8df95fcfd4ff5b30eee18de90254cdfe2eaad4add`.

## Evidence

Before querying Ghidra, the address index had no `bus_remove_device()` entry
and no function export. Existing `device_add()` raw/pseudocode/xrefs already
showed the error caller at `0xffffff800887ff3c`; factory KALLSYMS extraction
from the Image resolved the helper at `0xffffff8008883dd4`. One bounded
read-only/no-analysis pass on the saved Ghidra 12.2 project exported raw
instructions, pseudocode and exact-entry references to
`bus-remove-device-image-evidence-20261214.json` (SHA-256
`d1d5b0fdfc9dec12ddd30851f3931f5c5c7f172b3854a9341b1f97f9c2049791`). The body is 89 instructions,
VA range `0xffffff8008883dd4..0xffffff8008883f37`; three references were
recorded: calls from `0xffffff80088809ac` and `0xffffff800887ff3c`, plus one
data reference from `0xffffff80092b31e8`. The second callsite's containing
function and the data reference's role are not attributed here. Factory helper
identity cross-checks are recorded in
`bus-remove-device-kallsyms-targets-20261214.txt`.

## Control-flow comparison

The Image returns immediately when `dev->bus` is NULL. Otherwise it locks the
bus-private mutex, walks the interface list and calls each non-NULL
`remove_dev` callback, then unlocks. It next removes the `subsystem` symlink
from the device kobject and the named device symlink from the bus devices kset,
removes the bus's device attribute groups, and calls the klist removal path
only when the bus node is attached. It emits the bus debug event, releases any
bound driver, and drops the bus reference. The `klist_del()` call resolves
through `klist_put`; helper identities for the selected direct targets are
checked against factory KALLSYMS.

This matches active `drivers/base/bus.c:543–568` in order and guards: null-bus
return; locked interface-removal callbacks; both sysfs-link removals;
`device_remove_groups()`; conditional `klist_del()`; debug;
`device_release_driver()`; `bus_put()`. No discrepancy or source patch was
found. For the `device_add()` error caller, this is the cleanup after a
successful earlier `bus_add_device()` when a later registration step fails; it
does not show that an error occurred at runtime.

## Limits

This closes the Image body against active-source control flow at bounded scope.
It does not establish runtime interface membership, driver binding, link/group
state, or callback outcomes. The other direct caller at
`0xffffff80088809ac` and the data reference remain unattributed; ReferenceManager
records do not exclude computed references. No #103 evidence was used. Static
only; no build, test, config generation, device access, boot, or flash.
