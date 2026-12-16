# Factory `usb_add_hcd()` Image/source review

Date: 2026-12-14  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Active source:
`sources/linux-4.19.191-stock-reconstruction/drivers/usb/core/hcd.c`  
Active source SHA-256:
`70513370e94785e09fde53ee0952d267a463d1083ed8c1286c5d3c31963d320d`

## Factory identity and retained evidence

Factory KALLSYMS resolves `usb_add_hcd` to VA `0xffffff8008c8ab44`, between
`usb_hcd_find_raw_port_number` (`0xffffff8008c8aad0`) and
`usb_remove_hcd` (`0xffffff8008c8b430`). The body is
`0xffffff8008c8ab44–0xffffff8008c8b42f`. Focused read-only Ghidra export from
the saved project is retained as:

- `usb-add-hcd-ghidra-evidence-20261214.s` — 571 raw instructions;
- `usb-add-hcd-ghidra-evidence-20261214.c` — decompiler output;
- `usb-add-hcd-ghidra-evidence-20261214-xrefs.tsv` and `.json` — recorded
  references and export metadata;
- `usb-add-hcd-kallsyms-boundary-20261214.txt` and
  `xhci-mtk-probe-hcd-add-target-kallsyms-20261214.txt` — exact symbol/target.

Ghidra reports four incoming references: the two direct calls from factory
`xhci_mtk_probe` at `0xffffff8008117c48` and `0xffffff8008117c90`, plus two
other recorded references. The `.tsv` is the saved-project reference result,
not a proof that computed or indirect references do not exist. The probe
pseudocode shows both HCD-add calls receive the same IRQ argument and
`0x80` (`IRQF_SHARED`); runtime IRQ value and callback outcomes are not
established here.

## Compared factory branches

The saved raw listing and pseudocode were checked against active
`hcd.c::usb_add_hcd()` (lines 2803–2996) and its local IRQ helper at
2745–2772:

| Factory Image VA | Checked behavior | Active source correspondence |
|---|---|---|
| `0xffffff8008c8ab78–0xffffff8008c8ac20` | Primary-HCD and `skip_phy_initialization` gates; root-hub PHY allocation/init/power-on; PHY setup errors leave through the matching cleanup/return paths. | `hcd.c:2809–2822` |
| `0xffffff8008c8ac30–0xffffff8008c8ad74` | Set up HCD authorization/access flags, create buffers and register bus; allocate root hub; store it under peer mutex; initialize lane defaults and select root-hub speed; invalid speed converges on cleanup with `-EINVAL`. | `hcd.c:2824–2897` |
| `0xffffff8008c8adbc–0xffffff8008c8adec` | Optional HCD `reset()` callback; negative return logs setup failure and unwinds. | `hcd.c:2904–2916` |
| `0xffffff8008c8ae64–0xffffff8008c8af68` | Primary-HCD/nonzero-IRQ gate; if driver IRQ callback exists, construct descriptor and call `request_threaded_irq(irqnum, usb_hcd_irq, NULL, irqflags, desc, hcd)`. On failure return its error; on success save IRQ. With no IRQ callback, store zero and only log a present resource. | `usb_hcd_request_irqs()` and call site `hcd.c:2745–2772,2931–2935`; the Image's direct request helper call is compiler inlining/wrapper resolution of the same request sequence. |
| `0xffffff8008c8afa8–0xffffff8008c8b10c` | Mark HCD running; indirect driver `start()` callback; negative result takes startup-error path. On success initialize root-hub descriptor/state and call root-hub registration. | `hcd.c:2937–2946`, then `register_root_hub()` at 2945 |
| `0xffffff8008c8b110–0xffffff8008c8b190` | Calls root-hub registration; nonzero result logs and falls through stop/timer/IRQ/resource unwind. Zero branches to the success continuation at `0xffffff8008c8b298`. | `hcd.c:2945–2975` |
| `0xffffff8008c8b1b0–0xffffff8008c8b294` | Shared error unwind: for a primary HCD with recorded IRQ, free IRQ; clear root hub under peer mutex and put it; deregister USB bus, destroy buffers, then release root-hub PHY and return the saved error. | `hcd.c:2974–2996` |
| `0xffffff8008c8b298–0xffffff8008c8b390` | Root-hub registration success path sets running/registered state, runs optional polling and creates the USB bus sysfs group; sysfs error clears registration, disconnects root hub under bus-ID mutex, then enters the common stop/timer/IRQ/resource unwind. | `hcd.c:2945–2996` |

The raw Image shows the `reset`/`start` function-pointer loads at HCD-driver
table offsets `+0x28` / `+0x30`; the exact factory table identity and concrete
callback bodies are a separate next edge. The call target at
`0xffffff8008c8b110` is the root-hub registration helper. This review does
not assert that any indirect callback ran successfully on a device.

## Difference checked; no source patch

At the failed-start cleanup tail, Image `0xffffff8008c8b1c0–0xffffff8008c8b1d0`
tests the saved IRQ field for nonzero before freeing it. Active source uses
`hcd->irq > 0` at `hcd.c:2983`. The only nonzero assignment in the reviewed
path occurs after successful `request_threaded_irq()`; IRQ zero bypasses the
request branch, and an invalid negative IRQ cannot reach the assignment after
the request failure. Thus the predicates agree for values reachable through
this function's checked path; no behavior-changing source correction is
justified by this difference.

## Limits and result

The bounded registration and rollback logic matches active source; no patch
was made. This says nothing about whether the factory FDT child was created,
which supplier was present at probe time, the resolved Linux IRQ number,
success of the indirect xHCI callbacks, root-hub enumeration, USB ACM response,
or any #103 runtime observation. The recorded xHCI caller arguments are
static call-site facts only. Row 66 stays Partial because wider MTU3 startup,
factory callback-table mapping and runtime supplier/controller states remain
open. Static audit only; no build, test, config generation, device access,
boot, or flash.

## Follow-up

The callback table and concrete `reset`/`start` targets have since been
resolved in `xhci-hcd-callback-table-run-image-source-review-20261214.md`.
The next adjacent edge is the factory IRQ callback slot and
`usb_hcd_irq()` → `xhci_irq()` dispatch path.
