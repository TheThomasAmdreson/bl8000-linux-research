# `__of_translate_address()` exact Image/source review

Date: 2026-12-11  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Evidence identity

- Image KALLSYMS: `__of_translate_address` at `0xffffff8008e770b8` (Image
  offset `0xdf70b8`); exact body ends at `0xffffff8008e776e3`.
- Saved read-only Ghidra export:
  `of-translate-address-image-export-20261211.txt`, SHA-256
  `0f9f8e0db283ead001381a3984f3e0aa7ac3ff6ce3fd98c2d53611aeefc4499f`.
- Active implementation: `drivers/of/address.c::
  __of_translate_address()` and its inlined `of_translate_one()`.
- Related exact-Image callbacks: ISA map `0xffffff8008e77ff4`, ISA translate
  `0xffffff8008e78100`, default map `0xffffff8008e78204`, default translate
  `0xffffff8008e782f0`.

## Bounded control-flow comparison

The Image sets `*host = NULL`, selects the current bus from the node's parent,
gets address/size cell counts and rejects address counts outside 1..4 or
nonpositive size counts. It copies the address into a four-cell local buffer,
then walks parents. At the root it converts the current big-endian cells to a
64-bit result. At each intermediate bus it first checks for a non-CPU-MMIO
logical-PIO range; that path returns the address excluding the bus type cell
and reports the host node. Otherwise it selects the parent bus, validates its
cell counts, reads the requested ranges property, and applies one of three
paths: missing `ranges` fails; empty `ranges` performs identity translation
with the parent-width conversion; nonempty `ranges` iterates complete
`na+pna+ns` tuples, calls the current bus map callback until one matches,
copies the parent address cells, then applies the parent bus translate
callback. Failure returns `OF_BAD_ADDR`. The Image has guarded indirect calls
for bus callbacks.

Active `drivers/of/address.c` has the same parent-walk, count validation,
logical-PIO special case, missing/empty/nonempty ranges branches, tuple stride,
map/translate dispatch, root conversion and `OF_BAD_ADDR` failure. The
captured config disables `CONFIG_PCI`, so the active bus table contains ISA
and default translators; the Image's two-entry bus selection agrees. The
captured architecture is ARM64, so the active PPC-only empty-ranges quirk is
inactive, agreeing with the Image's missing-ranges failure. `CONFIG_OF_DYNAMIC`
is absent from the captured generated config; active `of_node_get/put` inline
to the no-op path, consistent with the missing refcount calls in Image.

The inspected ISA/default map callbacks implement big-endian cell decoding,
ISA space-bit matching where applicable, range containment and `da-cp` offset;
their translate callbacks zero destination cells and add/store the offset.
Those bounded bodies agree with active `of_bus_isa_*` and `of_bus_default_*`
source semantics.

## Closure limit

The address-walk, ISA/default bus match/count/flags/map/translate behavior,
logical-PIO lookup/translation, and generic OF property/cell helpers are
source-closed at bounded scope (see the bus/PIO and tree-property reports).
Still open are exact #103 final-FDT attribution and runtime resource/range
validity, downstream MMIO mapping, and whether the resulting mapping succeeds
on the captured boot path. No kernel source/config change, build, test,
generated config, phone action or flash was performed during these comparisons.
