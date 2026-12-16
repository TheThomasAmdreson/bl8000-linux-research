# MTU3 compatible-node lookup target — Image/KALLSYMS/source cross-check

## Artifact identity and checked call edge

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved `mtu3-regs-init.s` listing records two calls from
`mtu3_regs_init()` at Image offsets `0xc25c18` and `0xc25c2c` (VA
`0xffffff8008ca5c18` and `0xffffff8008ca5c2c`) to Image offset `0xdf0524`
(VA `0xffffff8008e70524`). The calls pass `(NULL, NULL,
"mediatek,MT6893")`, then, only when the first result is NULL,
`(NULL, NULL, "mediatek,MT6853")`. The compatible strings and the branch
that tests each result are present in the retained raw listing.

## Exact factory symbol resolution

The complete Image KALLSYMS table was decoded and its marker table validated
against all 168,096 name offsets. Exact lookup resolves VA
`0xffffff8008e70524` to `of_find_compatible_node`; adjacent symbols are
`of_find_node_by_name` at `0xffffff8008e7046c` and
`of_find_node_with_property` at `0xffffff8008e705ec`. The focused saved lookup
is `mtu3-of-find-compatible-node-kallsyms-lookup-20261213.txt`, SHA-256
`8349868c9c65a527544ab404c0d81761f8c94f3e787efb2b50ab6c69e128591f`.
This changes the prior source note from a call-ABI inference to an exact
factory symbol identity.

## Active-source correspondence and limit

The active implementation is `drivers/of/base.c:1010–1025` and has SHA-256
`714fcb01b76383c5a157f7973372367abbd28f0cee06fc34cec3c80a5ec50440`.
It iterates the device-tree nodes from the supplied cursor, checks each
compatible string, acquires a reference to a match, drops the cursor
reference, and returns the matching node or NULL. For both BL8000 callsites
the cursor is NULL, so the active source's cursor release has no effect; the
factory caller then uses only the returned pointer as a boolean and does not
release a non-NULL reference, matching the behavior recorded in
`mtu3-start-register-sequence-20261201.md`.

The saved Ghidra project was not reopened for this identity lookup: the
existing callsite listing and validated factory KALLSYMS table supplied the
needed facets, so no additional disassembly export was necessary. The helper
body itself has not been newly compared instruction-for-instruction with
`base.c`; this report closes the exact callee identity and source mapping, not
the OF helper's full binary/source parity. The two compatible strings are
SoC-specific behavior directly observed in BL8000 and must not be replaced
with the Xiaomi donor's compatible strings. No source discrepancy or patch
was found. Static only; no build, test, config generation, device action,
boot, or flash.

## Follow-up correction — factory `device_node` layout

The focused callee body was subsequently exported from the retained Ghidra
12.2 project in read-only/no-analysis mode. Its accesses at
`node+0x68/+0x70/+0x78`, together with independent factory anchors for
`properties+0x58`, flags `+0xe0`, and `sizeof(device_node)=0xf0`, exposed a
32-byte layout gap missing from the prior active-source comparison. The
reconstruction now inserts four Android KABI reserve slots after
`device_node.fwnode`, restoring those Image offsets. Details, raw/pseudocode/
xrefs, hashes, source diff and limits are in
`device-node-fwnode-gap-image-source-review-20261213.md`. Therefore the
earlier statement that there was no source discrepancy is superseded for the
structure layout; the compatible-lookup control flow itself matches after
the layout correction. This is a source candidate only; it has not been
built.

## Follow-up — exact callee-body comparison

The saved Ghidra body at `0xffffff8008e70524` has now been compared with the
active traversal and compatibility helper. The Image's root/child/parent/
sibling walk, lock/unlock scope, match polarity, and return value match
`drivers/of/base.c`; the four-qword `device_node` layout correction makes its
observed child/parent/sibling offsets line up. Full focused evidence and
limits are in `of-find-compatible-node-image-source-review-20261213.md`.
This supersedes the earlier statement that helper-body parity remained open.
It does not close the custom MAC register identity or wider MTU3 startup row.
