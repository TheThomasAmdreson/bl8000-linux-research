# Factory xHCI command-with-context allocation — Image/source review

## Evidence identity

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Exact KALLSYMS `xhci_alloc_command_with_ctx`: `0xffffff8008cb84e0`
- Exact KALLSYMS `xhci_alloc_command`: `0xffffff8008cba05c`
- Caller: `xhci_mem_init` at `0xffffff8008cbb31c`, callsite `0xffffff8008cbb798`, arguments `(xhci, 1, flags)`
- Ghidra project archive SHA-256: `034185c5f592c2c725ea13e6ab8e2929ed0e91c38d6211cbdf6c169ada3e495a`
- Active `drivers/usb/host/xhci-mem.c` SHA-256: `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`
- Exact embedded factory config has `CONFIG_NUMA` unset and `CONFIG_SLUB=y`.

## Ghidra evidence

The saved Ghidra 12.2 DEV project was queried with `-readOnly -noanalysis`.
One pass exported raw instructions and pseudocode for both addresses and their
ReferenceManager incoming/outgoing references. A second bounded pass exported
the 0xe0-byte Image window beginning at `kmalloc_caches+0x38`, which covers the
cache slots used by the function. The cache-pointer bytes in this Image window
are zero because the table is BSS; the Image cannot establish the cache
pointers after allocator initialization.

The exact KALLSYMS files identify the two function entries. The saved xrefs
record five direct incoming calls plus a DATA reference to
`xhci_alloc_command_with_ctx`, and fifteen direct calls plus a DATA reference
to `xhci_alloc_command`. This is the ReferenceManager inventory, not proof
that arbitrary computed or indirect callers do not exist.

Exports and hashes:

- `xhci-alloc-command-with-ctx-ghidra-evidence-20261215.s` — SHA-256 `8cabe1f8ab344cb3c287ca9d9b47c06b21bf23d9906de0df9ca519e0f7e575c0`
- `xhci-alloc-command-with-ctx-ghidra-evidence-20261215.c` — SHA-256 `d2c6de8c567a533e37642bdcbe5f39e4feccec30e1fd0f24be180c2eeca895d6`
- `xhci-alloc-command-with-ctx-ghidra-evidence-20261215-xrefs-20261215.tsv` — SHA-256 `9694e1fb24e7d65c63a5b67cf6e4ed17b3610366f7b22a8a2746e4f4a08aa6e6`
- `xhci-alloc-command-ghidra-evidence-20261215.s` — SHA-256 `f88909fbfb054e5aca70bd1884f7086458ce378c5f76f5420994a298c135f55a`
- `xhci-alloc-command-ghidra-evidence-20261215.c` — SHA-256 `2a98f4e3ffc80805be0647121332d47bd28def52047ddd2c160d8c0cbdff3907`
- `xhci-alloc-command-ghidra-evidence-20261215-xrefs-20261215.tsv` — SHA-256 `bdc56ff2ad19a6f844d171df52816825efcfe93c7e5395203a1b008b81babb96`
- `xhci-kmalloc-cache-table-ghidra-evidence-20261215.txt` — SHA-256 `e451b5d5b73f3945c600951ee21181255105dc19c31c4b27089db7b176de77e1`
- Combined Ghidra export: `xhci-command-alloc-ghidra-export-20261215.txt` — SHA-256 `0f034eef847384ef9d3ff1178e662210696f1cadffc494722e23f953e7566229`
- Exact caller/KALLSYMS map: `xhci-mem-init-kallsyms-targets-20261214.txt`

## Checked behavior

For the LPM callsite's `allocate_completion=true`, the Image allocates a
zeroed 0x30-byte command, then a zeroed 0x20-byte completion and initializes
its wait queue. It clears `status`, self-links the command list, and allocates
a zeroed 0x18-byte input-context descriptor. The descriptor gets type 2
(`XHCI_CTX_TYPE_INPUT`) and a size selected from the observed HCC bit: `0x420`
for 32-byte contexts or `0x840` for 64-byte contexts. It then allocates the
context bytes from the xHCI device DMA pool and stores the DMA address. The
Image's `flags | 0x8000` is the zero-allocation flag used by the active
`kzalloc_node()` and `dma_pool_zalloc()` source paths.

The active source at `xhci-mem.c:460–480,1738–1779` expresses this as
`xhci_alloc_command()` followed by `xhci_alloc_container_ctx()`. The factory
Image has inlined/specialized those helpers in the KALLSYMS
`xhci_alloc_command_with_ctx` body. The fixed input-context type removes the
generic helper's invalid-type branch. Allocation order, command fields,
completion setup, context sizing, DMA-pool allocation, NULL returns, and
unwind ownership match: a failed context-byte allocation frees the context
descriptor, and the caller path then frees completion and command; earlier
failures release only the objects already allocated. This is source-semantic
correspondence for the checked call path, not proof of compiler or object
identity.

## Limits

No cache pointer is inferred from the zero-valued static BSS snapshot; runtime
SLUB cache initialization is outside this function comparison. The report does
not establish allocation success, LPM command execution, xHCI startup, or USB
operation. No source discrepancy or patch was found. No build, test, config
generation, device access, boot, or flash was performed.
