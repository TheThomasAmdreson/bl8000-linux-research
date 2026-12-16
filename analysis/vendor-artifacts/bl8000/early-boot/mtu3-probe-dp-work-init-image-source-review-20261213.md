# Factory MTU3 probe success: DP-pullup work initialization

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS function: `mtu3_probe`, VA `0xffffff8008ca2b8c`.  
Active sources: `drivers/usb/mtu3/mtu3_plat.c`, SHA-256
`abac69288916e15ac206dcea05d79d06d0b79ddcfbf9175145e36e90e063c489`;
`drivers/usb/mtu3/mtu3.h`, SHA-256
`a9c4796b2c580c3da8de534aebcf713c8b8347c33a78fee958d69c4cc5a6560b`;
`include/linux/workqueue.h`, SHA-256
`a85687ac43a25b9df615fa22b007c1b12c2f442bb9f99473d640775f9582b0dc`.

## Retained evidence

Reused the full `mtu3_probe()` raw listing `mtu3-probe.s` (SHA-256
`f993ea37dc75de5623361ac4fb948022a6acc7f039c2eea7e15b1dc6b43df07d`), the
saved pseudocode `mtu3-probe-image-pseudocode-20261213.c` (SHA-256
`700c165e36078e5dbaf9ac9610ea2897a257d4cefcece853105cf94be0375df`), and
the retained direct-entry xrefs. Raw instructions, pseudocode and entry xrefs
are present; no standalone xref specific to this interior branch is needed
because its conditional targets and the success block are explicit in the
same function listing. No data-table export is needed. The worker body and
CFI identity are separately reviewed in `mtu3-usb3-dp-pullup-analysis-20261201.md`.
No Ghidra export was requested.

## Factory success branch

The saved listing's shared successful-probe block begins at Image offset
`0xc23358` (VA `0xffffff8008ca3358`). For the authenticated factory merged
FDT's `dr_mode="otg"`, entry to this block follows successful gadget init,
host init and `ssusb_otg_switch_init()`; the earlier probe review records the
branch chain. The block initializes `ssusb->dp_work` at `ssusb+0x168`:

* `0xc23360` loads `WORK_DATA_INIT`'s Image value into `x8`, stored at
  `ssusb+0x168` by `0xc2336c`;
* `0xc23364` forms the self-linked list-head address `ssusb+0x170`;
  `0xc23370` stores it as `entry.next` and `0xc23374` stores it as
  `entry.prev`;
* `0xc23358/0xc2335c` form the callback CFI target at Image offset
  `0x11e842c`, stored as `work.func` at `ssusb+0x180` by `0xc23374`;
* the branch at `0xc23378` rejoins the successful return block, returning
  zero. Failure labels do not pass through this initialization block.

These are the four semantic components of `INIT_WORK(&ssusb->dp_work,
ssusb_dp_pullup_work)` for the captured non-LOCKDEP work layout. The work
object placement and 0x30-byte `work_struct` ABI reserves are separately
checked in `ssusb-otg-gap-work-layout-review-20261211.md`; the callback body
and later SuperSpeed queueing route are in
`mtu3-usb3-dp-pullup-analysis-20261201.md`.

## Active-source comparison and limits

Active `mtu3_plat.c:562–564` runs `INIT_WORK(&ssusb->dp_work,
ssusb_dp_pullup_work)` only after the mode-specific init succeeds, then returns
0. `mtu3.h:301` places `dp_work` in `struct ssusb_mtk`; active
`workqueue.h:103–115,235–255` defines the work layout and initialization
macro. The Image's data/list/function writes and ordering agree with this
source expansion; no discrepancy or source patch was found.

This verifies work-item initialization on the probe-success edge only. It
does not prove that the branch was reached at runtime, that work was ever
queued/executed, that the PHY mode change succeeded, or that USB ACM
enumerated. Static only; no build, test, config generation, device action,
boot, or flash.
