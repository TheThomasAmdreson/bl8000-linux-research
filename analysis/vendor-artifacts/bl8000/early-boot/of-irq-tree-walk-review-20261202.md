# OF interrupt-tree walk review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Raw listings:

* `of-irq-parse-one-stock-disassembly-20261202.s`
* `of-irq-find-parent-stock-disassembly-20261202.s`
* `of-irq-parse-raw-stock-disassembly-20261202.s`

## Function identities and ABIs

| Function | Exact Image range | ABI |
| --- | --- | --- |
| `of_irq_parse_one` | `0xffffff8008e783f0..0xffffff8008e78600` | `x0=device`, `w1=index`, `x2=out_irq` |
| `of_irq_find_parent` | `0xffffff8008e78600..0xffffff8008e786bc` | `x0=node` |
| `of_irq_parse_raw` | `0xffffff8008e786bc..0xffffff8008e78e38` | `x0=addr cells`, `x1=out_irq` |

## Reconstructed behavior

`of_irq_parse_one` checks the `OF_IMAP_OLDWORLD_MAC` workaround first. On the
normal path it reads the device's `reg` property, tries `interrupts-extended`
with `#interrupt-cells` at the requested index, and sends a successful parse
to `of_irq_parse_raw`. Otherwise it resolves the interrupt parent, reads
`#interrupt-cells`, copies the selected `interrupts` tuple into `out_irq`, and
calls the raw walker. Missing parent or malformed/missing tuple returns the
corresponding error.

`of_irq_find_parent` walks upward from the supplied node. At each step it uses
an explicit `interrupt-parent` phandle when present, or the structural parent
when absent; the no-phandle workaround substitutes the default PIC. It
returns the first node with `#interrupt-cells`, or NULL at the root.

`of_irq_parse_raw` retains the initial interrupt parent and finds the effective
`#interrupt-cells`, walking parents if necessary. It rejects mismatched
specifier length and address-plus-interrupt cell counts exceeding
`MAX_PHANDLE_ARGS`. It builds the initial match tuple from the optional
big-endian `reg` address cells plus interrupt arguments; absent `#address-cells`
uses the legacy default of two.

The tree walk succeeds when it reaches an `interrupt-controller`. Otherwise,
where address cells are required, missing `reg` fails. With no
`interrupt-map`, it advances to the next interrupt parent. With a map, it uses
`interrupt-map-mask` or an all-ones default, checks each address/interrupt
tuple, resolves the mapped parent (or default PIC under the workaround), reads
the new parent's cell counts, bounds-checks the mapped tuple, and updates the
specifier before continuing. Malformed map/cell counts produce the Image's
`-EFAULT`/`-EINVAL` paths; exhausted mapping returns `-ENOENT`. Node references
are released on failure and while advancing parents.

## Source comparison and limits

These control-flow stages match active `drivers/of/irq.c`; no source correction
was identified in the reviewed functions. The exact #103 `reg`, interrupt
properties, parent phandles, interrupt-map rows, workaround globals and final
controller node are not recovered here. Thus the review explains the stock
parser and error/defer preconditions, but does not prove which Linux IRQ was
created on attempt #103. No build/test/device/flash.
