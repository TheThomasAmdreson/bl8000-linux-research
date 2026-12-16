# Factory `device_node` layout correction — Image/Ghidra/source review

## Factory evidence

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved Ghidra 12.2 project was opened in `-readOnly -noanalysis` mode; no
Image import or reanalysis was performed. The exact
`of_find_compatible_node` body at VA `0xffffff8008e70524` (Image offset
`0xdf0524`) is Ghidra auto-named `FUN_ffffff8008e70524`; it spans
`0xffffff8008e70524..0xffffff8008e705eb` and has 50 instructions and 169
recorded incoming references. It was exported in one targeted pass with raw
instructions, pseudocode and direct xrefs to
`of-find-compatible-node-ghidra-readonly-export-20261213.txt`, SHA-256
`01a0ffdaf3e95bbc4831892cc91aedef9005a2a5a0b3959d8f11e3dcf5bacc06`.
Exact factory KALLSYMS independently names this entry
`of_find_compatible_node`.

In its non-NULL cursor path, the Image reads child at `node+0x70`, parent at
`node+0x68`, and sibling at `node+0x78`; the same fields drive its depth-first
next-node traversal after an incompatible node. The exact calls are
`_raw_spin_lock_irqsave` at `0xffffff8009242ba8`,
`__of_device_is_compatible.llvm.6531931754691008069` at
`0xffffff8008e6fae4`, and `_raw_spin_unlock_irqrestore` at
`0xffffff8009242cec`. The caller arguments and compatibility branch match
`of_find_compatible_node(from, type, compatible)`.

Independent factory Image layout anchors already in the audit are:

- `unflatten_dt_nodes` allocates `0xf0` bytes per `device_node`, and writes
  `child` at `+0x70`. Its raw listing also computes `node+0x80` and passes it
  to the node-initialization call; with factory `CONFIG_OF_KOBJ=y`, active
  `of_node_init()` initializes `node->kobj` there
  (`unflatten-dt-nodes-review-20261202.md`, `unflatten-dt-nodes-stock-disassembly-20261202.s`).
- `populate_properties` initializes the property-list head at `np+0x58`
  (`populate-properties-review-20261202.md`).
- OF supplier-link code reads embedded `fwnode.dev` at `node+0x30` and the
  populated flags word at `node+0xe0`
  (`android-sync-state-driver-core-source-gap-20261201.md`).

These independent offsets fix the missing area at exactly `+0x38..+0x57`,
after the three-pointer embedded `fwnode` and before `properties`.

## Confirmed active-tree mismatch and correction

Before this change, active `include/linux/of.h` (SHA-256
`3bec7eeffd71459cddd18b5ba03355a657cacfd9f7889e4b9c5ce3d9a3145aa6`)
placed `properties` at
`+0x38`, `parent` at `+0x48`, `child` at `+0x50`, `sibling` at `+0x58`, and
the node flags at `+0xc0` for the captured `CONFIG_OF_KOBJ=y` layout. That
does not match the factory accesses and allocation size. Added four 64-bit
`ANDROID_KABI_RESERVE(1..4)` slots immediately after `fwnode` in
`sources/linux-4.19.191-stock-reconstruction/include/linux/of.h`.

With the existing 4.19 structure definitions and captured `CONFIG_OF_KOBJ=y`,
the corrected arithmetic is: `properties +0x58`, `parent +0x68`, `child
+0x70`, `sibling +0x78`, embedded kobject `+0x80`, flags `+0xe0`, data `+0xe8`,
and total node size `0xf0`. This matches the Image's independent field and
allocation anchors. The Image proves a 32-byte gap; assigning the four slots
the Android KABI reserve names is the reconstruction choice consistent with
this tree's existing KABI convention. Their original vendor member names and
semantics remain unknown.

The Image has no `of_node_get`/`of_node_put` KALLSYMS entries, and the captured
stock config omits `CONFIG_OF_DYNAMIC`; the matching source header makes
those reference operations no-ops for this configuration. This accounts for
the absence of refcount calls in the exported body and is consistent with
the existing OF source reviews. The config capture is not cryptographically
bound to the Image; the compiled Image behavior is the primary evidence.

## Source state and limits

Updated `include/linux/of.h` SHA-256:
`39b5782d3581064e7de3d211e5d7ee2c79e1c10340b6c5f6653068ce4107a446`.
The full source-level traversal is now aligned with the exact field offsets
used by the factory function. No build, test, config generation, device
operation, boot or flash was performed, so no compiler-generated object
parity is claimed. The checksum/layout arithmetic and source diff were
reviewed statically.
