# Factory xHCI HCD callback table and `xhci_run()` review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active sources: `drivers/usb/host/xhci-mtk.c`, `xhci.c`, `xhci.h` in
`sources/linux-4.19.191-stock-reconstruction`.

## Evidence

The saved-project batch export contains three functions from one read-only,
no-analysis request:

- `xhci_init_driver`, VA `0xffffff8008cb0e6c` through `0xffffff8008cb0ecb`,
  24 instructions;
- `xhci_mtk_init`, VA `0xffffff8009c26c44` through `0xffffff8009c26c77`,
  13 instructions;
- `xhci_run`, VA `0xffffff8008cae6d8` through `0xffffff8008cae93f`,
  154 instructions.

The batch raw instructions, pseudocode and saved-project entry refs are in
`xhci-callback-chain-ghidra-evidence-20261214.json`. Factory symbol ranges and
the Image SHA are in `xhci-callback-chain-kallsyms-20261214.txt`. The relevant
data bytes and CFI branch targets are independently recorded in
`xhci-mtk-hc-driver-callback-table-image-bytes-20261214.txt`.

## Factory callback-table construction

At `0xffffff8009c26c44`, factory `xhci_mtk_init` calls
`xhci_init_driver(&DAT_ffffff8009d6e190, &DAT_ffffff8009d30dc8)`, then calls
`platform_driver_register`. Factory `xhci_mtk_probe` passes the same
`0xffffff8009d6e190` address to primary/shared HCD creation (see
`xhci-mtk-probe-ghidra-pseudocode-20261214.c`, calls at
`0xffffff8008117c48/0xffffff8008117c90`).

The exact factory `xhci_init_driver` body copies `0x1b8` bytes from
`xhci_hc_driver` at `0xffffff8009b149b0` into the destination, adds the
override's `extra_priv_size` to destination field `+0x10`, then stores
non-NULL override fields into callback slots `+0x28` and `+0x30`. This matches
active `xhci.c:5410–5425` (`*drv = xhci_hc_driver`, extra private size, reset
override, start override). The factory override object at
`0xffffff8009d30dc8` is `{ extra_priv_size = 0, reset = 0xffffff800925bb04,
start = NULL }`. The generic table's static reset slot at
`0xffffff8009b149d8` is NULL; its start slot at `0xffffff8009b149e0` contains
`0xffffff800925bb08`.

The reset pointer target at `0xffffff800925bb04` is a short AArch64 branch to
`0xffffff8008118950`, the exact KALLSYMS body `xhci_mtk_setup`. The start
pointer is the KALLSYMS `xhci_run.cfi_jt` entry at `0xffffff800925bb08`; its
branch reaches `xhci_run` at `0xffffff8008cae6d8`. Thus the callback table
installed by the factory init function selects MTK setup as reset and generic
`xhci_run` as start. This is static construction evidence; it does not prove
the initcall ran or HCD callback success at runtime.

`xhci_mtk_setup()` and its call to `xhci_gen_setup()` already have separate
bounded Image/source reviews:
`xhci-mtk-setup-image-source-fdt-review-20261214.md` and
`xhci-gen-setup-image-source-review-20261214.md`. Those reviews found matching
primary/secondary, IPPC, halt/reset/init and error propagation behavior for
the inspected paths.

## Factory `xhci_run()` comparison

Compared the 154-instruction factory body at
`0xffffff8008cae6d8–0xffffff8008cae93f` against active `xhci.c:608–704` and
`xhci_start()` at `xhci.c:131–157`:

| Factory branch or call | Image behavior | Active source |
|---|---|---|
| `0xffffff8008cae6ec–0xffffff8008cae714` | Uses `usb_hcd_is_primary_hcd`; sets the HCD new-polling flag; primary and secondary routes diverge. | `xhci.c:642–650` |
| `0xffffff8008cae8d0–0xffffff8008cae920` | Secondary route calls `xhci_start` at `0xffffff8008cae384`; on failure calls `xhci_halt` at `0xffffff8008cae108` and returns `-ENODEV`; on success marks shared HCD and command ring running, optionally rings the NEC command doorbell, and reports USB3 root-hub completion. | `xhci_run_finished()` at `xhci.c:608–623` |
| `0xffffff8008cae718–0xffffff8008cae868` | Primary route reads/logs ERST dequeue, programs interrupt moderation from the cached interval divided by 250, sets command interrupt-enable and event-ring enable bits with barriers. | `xhci.c:652–681` |
| `0xffffff8008cae86c–0xffffff8008cae8bc` | NEC quirk gate optionally allocates a command, queues the NEC firmware command, and frees the command on queue error; the queue error is not returned from `xhci_run`. Allocation failure returns `-ENOMEM`. | `xhci.c:683–694` |
| `0xffffff8008cae8bc–0xffffff8008cae93c` | Reports USB2 root-hub completion and returns zero. | `xhci.c:695–704` |

The Image branch structure and caller-visible errors match the active source
for this bounded function. No source discrepancy or patch was found.

## Configuration and runtime limits

The active source has optional `xhci_try_enable_msi()`, `xhci_dbc_init()` and
`xhci_debugfs_init()` calls. The retained factory `xhci_run` body has no
corresponding direct calls. These facilities have compile-time alternatives
or stubs. The exact gzip IKCONFIG extracted from this Image is retained as
`factory-image-ikconfig-embedded-20261215.config` (SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`); it is
byte-identical to the active tree's `scripts/extract-ikconfig` output for the
same Image. It sets `CONFIG_PCI=n`, `CONFIG_USB_XHCI_DBGCAP=n`, and
`CONFIG_DEBUG_FS=n`. In active `xhci.c`, the non-PCI `xhci_try_enable_msi()`
inline stub returns zero; `xhci-dbgcap.h` supplies the zero-returning
`xhci_dbc_init()` stub, and `xhci-debugfs.h` supplies the no-op debugfs stub.
Those disabled branches explain why the Image's `xhci_run` body contains no
corresponding calls or failure branches at config/source-semantic scope. This
authenticates the config input, not the exact compiled object or instruction
provenance.

This establishes callback selection and bounded start control flow only. It
does not establish the xHCI child probe result, actual IRQ/PHY/provider state,
controller register values, root-hub enumeration, ACM response, initcall
execution, or any #103 runtime attribution. Checklist row 66 remains Partial.
Static only; no build, test, config generation, device access, boot, or flash.
