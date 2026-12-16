# Factory UFS error-worker latched-response recovery — 2026-12-05

## Evidence

Authority: factory `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved pseudocode is `ufs-error-work-stock-pseudocode-20261204.c`,
`ufshcd_err_handler` at `0xffffff8008c2c81c`. Its work argument maps to
`hba = work - 0x1b0`. The same byte at HBA `+0x1030` is independently
identified by the completion writer and `ufshcd_inv_resp_handler` guard as the
fatal invalid-response recovery latch.

At entry, the Image also downs `eh_sem` at HBA `+0x198` before acquiring the
runtime-PM reference and HBA hold. At the single worker exit it releases the
HBA, drops the PM reference, then ups `eh_sem`. The separate invalid-response
worker uses this same semaphore, serializing both recovery paths.

When `ufshcd_reset_and_restore(hba)` succeeds, the Image tests this latch. If
set, it performs this additional transition while temporarily dropping
`host_lock`:

1. `ufs_mtk_pltfrm_host_sw_rst(hba, 1)` (factory target
   `0xffffff8008c51a10`).
2. `ufshcd_hba_enable(hba)` (`0xffffff8008c27e6c`). Its return is not used in
   the decompiled path.
3. UIC DME_SET via `ufshcd_send_uic_cmd(hba, &cmd)` (`0xffffff8008c24024`)
   for attribute `0xd0a8`, index 0, selector 0, value 0. Failure is logged as
   failure to clear UniPro power-down; recovery continues.
4. Store `UIC_LINK_ACTIVE_STATE` (1) at HBA `+0x54`, then call
   `ufshcd_make_hba_operational(hba)` (`0xffffff8008c27bb8`). Its return is
   not used in the decompiled path.
5. Reacquire `host_lock` and clear the latch at HBA `+0x1030`.

This branch is separate from the main `ufshcd_inv_resp_handler` callback at
HBA `+0x1e0`: it runs inside the ordinary error worker after its
reset-and-restore succeeds. The separate worker has an additional wait,
power-down entry, HBA stop, task-doorbell reconciliation, and fatal cleanup
sequence, so one path does not replace the other.

## Source correction

Primary `drivers/scsi/ufs/ufshcd.c` now checks the factory latch immediately
after a successful `ufshcd_reset_and_restore()`. It drops `host_lock`, performs
the MediaTek host software reset, re-enables the HBA, clears DME attribute
`0xd0a8`, marks the link active, makes the HBA operational, reacquires the
lock, and clears the latch. This was absent from the previous source even
though the separate invalid-response worker was present. The regular error
worker also downs `eh_sem` before PM-runtime acquisition and ups it after
releasing the PM reference, matching Image order and serializing with
`ufshcd_inv_resp_handler()`.

The call return handling follows the recovered control flow: the MTK reset is
void; HBA-enable and make-operational return values are not checked; only the
DME_SET error is logged and execution continues. The branch is guarded by
`CONFIG_SCSI_UFS_MEDIATEK`, matching the BL8000 MediaTek target.

## Remaining work

This closes one missing error-worker recovery branch. The broader error
handling state machine, runtime-PM suspend/resume parity, and boot audit remain
open. No build, test, flash, reboot, or device operation was performed.

## DL NAC retry predicate cross-check

Compared the ordinary `ufshcd_err_handler` source helper
`ufshcd_quirk_dl_nac_errors()` with the exact branch in the saved factory
pseudocode. The Image condition is `dev_quirks` bit 2 at HBA `+0x108`, which
matches `UFS_DEVICE_QUIRK_RECOVERY_FROM_DL_NAC_ERRORS` (`1 << 2`) in the local
BL8000 candidate and active primary `ufs_quirks.h`. The factory then accepts
only UIC_ERROR plus DL_NAC (`saved_err & 0x30804 == 4`,
`saved_uic_err & 6 == 2`), waits 50 ms, rejects newly observed fatal or
non-NAC UIC bits (`saved_err & 0x70800`, or the remaining UIC mask), and calls
`ufshcd_verify_dev_init()` to confirm the link. If the sole NAC error is
confirmed transient, it clears UIC_ERROR and the NAC saved bit; if any other
UIC error remains, normal EH continues. Active `ufshcd_quirk_dl_nac_errors()`
has the same quirk gate, 50-ms unlock/sleep/relock, fatal/other-UIC rejection,
device-init query, bit-clearing cases, and boolean result consumed by
`ufshcd_err_handler`. This branch is source/Image-aligned in the reviewed
behavior; no source change is indicated. This does not close the whole error
worker or boot audit. No build/test/device operation was performed.

## Stock ISR completion-bit mask cross-check (2026-12-05)

Read-only Ghidra export of `ufshcd_intr` is saved as
`ufshcd-intr-stock-pseudocode-20261205.c`; entry VA
`0xffffff8008c2d4e4`, Image offset `0xbad4e4`, `x0=irq`, `x1=hba`.
Factory reads `REG_INTERRUPT_STATUS` (`hba->mmio+0x20`) and
`REG_INTERRUPT_ENABLE` (`+0x24`), W1C-clears the observed enabled status, then
passes it to the error checker before the ordinary completion dispatch.

The stock ISR normally saves `status & 0x70804`. Under an additional predicate
it instead saves `status & 0x70864`, adding bits `0x60` (UIC hibern8 exit/enter
interrupts). Predicate evidence in the decompilation is:

- HBA byte `+0xca`, sign bit set (same capability byte/bit as Auto-Hibern8
  support, capability bit 23);
- nonzero `hba+0xa4` masked by `0x3ff` (the AHIT field established in the
  Auto-Hibern8 reconstruction note);
- a further host/controller condition through pointer `hba+0x150` (null or
  integer at pointer+0 is greater than `0x17`). The pointer's exact member and
  whether the comparison represents a controller revision threshold remain
  unresolved.

This means the factory handler can receive 0x60 in `hba->errors` when the
Auto-Hibern8-related condition is active. The primary-source `ufshcd_sl_intr()`
currently uses only `UFSHCD_ERROR_MASK` (`0x70804`), and
`ufshcd_check_errors()` queues EH based on fatal/UIC errors. Therefore the
previous assumption that bits 0x60 were impossible in `saved_err` was too
strong: the factory ISR explicitly adds them in the predicate above. The
separate EH branch testing `saved_err & 0x60` must be reconstructed in context;
we should not blindly make all Hibern8 entry/exit completions fatal because the
predicate is conditional and regular completion handling also runs afterward.

Next: identify HBA `+0x150` from the exact-config factory structure or its
setter/caller; confirm the target UFS controller meets this predicate from the
factory init/discovery path; then compare the affected EH branches and model the
same conditional mask/source semantics. No source change, build, test, flash, or
device action was made.

### `active_uic_cmd` gate resolved

The exact-config Clang HBA layout records `active_uic_cmd` at `hba+0x150`
(`ufs-hba-layout-clang11-after-kabi-reserves-20261205.txt`, `struct ufs_hba`
member offset 336). `struct uic_command.command` is the first `u32`, so the
factory check reads its opcode. The pseudocode condition
`1 < command - 0x17U` is unsigned and equivalent to `command > 0x18`; thus
factory adds `0x60` when Auto-Hibern8 is supported, AHIT timer bits are
nonzero, and either no UIC command is active or the active opcode is above
`UIC_CMD_DME_HIBER_EXIT (0x18)`. For active `UIC_CMD_DME_HIBER_ENTER (0x17)`
or `UIC_CMD_DME_HIBER_EXIT (0x18)`, those status bits remain ordinary command
completion indications and are not included in the error mask. Source enum
values are in `drivers/scsi/ufs/ufshci.h` and the member is in
`drivers/scsi/ufs/ufshcd.h`.

This explains the exception gate but not yet whether the factory BL8000
controller advertises Auto-Hibern8 at runtime. The reconstructed init path
sets a nonzero 150 ms AHIT when the capability exists; confirm the target
capability from factory HBA init/discovery or captured stock register evidence
before treating the conditional branch as unconditionally active on this unit.

### ISR source reconstruction applied

Updated `sources/linux-4.19.191-stock-reconstruction/drivers/scsi/ufs/ufshcd.c`
`ufshcd_sl_intr()` to extend the error mask with `UIC_HIBERNATE_EXIT` and
`UIC_HIBERNATE_ENTER` only when all factory conditions hold: Auto-Hibern8
capability, nonzero timer bits (`ahit & 0x3ff`), and either no active UIC
command or `active_uic_cmd->command > UIC_CMD_DME_HIBER_EXIT`. The factory init
pseudocode independently confirms it initializes AHIT to `0xc96` (150 ms)
when capability bit 23 is present (`ufshcd-init-stock-pseudocode-20261204.c`,
near its `hba+0xca` test and `hba+0xa4` store). Whether the controller's
hardware capability bit is set on this exact phone still depends on the
controller capability register at runtime; the code preserves the factory's
conditional behavior.

This is a static source reconstruction only. No build, test, flash, reboot, or
device action was performed; full UFS/error-path and boot audit remain open.

### Auto-Hibern8 status handling restored

The factory `ufshcd_check_errors` body (`0xffffff8008c35ad0`, decompilation
above) handles any `saved/current errors & 0x60` as an Auto-Hibern8 event: it
selects “Enter” when bit `0x40` is present and “Exit” otherwise, logs the
controller power mode from `REG_CONTROLLER_STATUS[10:8]`, records the error
word in event-history ID 5 (`UFS_EVT_AUTO_HIBERN8_ERR`), and invokes the variant
event callback. A pure `0x60` event returns without queueing the general error
worker; if another UIC/fatal error is also present, that error continues
through normal handling. The active source already had the right event-history
helper and enum, but did not call them from `ufshcd_check_errors`.

Restored this behavior in primary `ufshcd.c`: event logging/history now runs
before fatal/UIC queue decisions. The new conditional ISR mask plus this
handler path preserve the factory distinction between Auto-Hibern8 status and
fatal recovery. Static review only; no build/test/device action. Full audit is
still open.

### `0x60` propagation through EH and NAC retry

Factory error-worker pseudocode `ufs-error-work-stock-pseudocode-20261204.c`
shows the pending-request clear branch only when
`(saved_err & 0x70860) == 0` and either UIC_ERROR is absent or
`(saved_uic_err & 7) == 0`. Therefore `0x60` forces the reset/recovery side
once another condition has queued the worker. This is equivalent to the
primary source fatal/recoverable predicate with
`INT_FATAL_ERRORS | UIC_HIBERNATE_EXIT | UIC_HIBERNATE_ENTER` (combined mask
`0x70860`) plus UIC suberrors `& 7`; added the two Auto-Hibern8 bits to
`needs_reset`.

The factory NAC fast-recovery gate also requires
`(saved_err & 0x30804) == 4`, so extra `0x60` status prevents treating the
incident as an isolated DL NAC. Added the same two bits to the early exit of
`ufshcd_quirk_dl_nac_errors()` so the helper cannot clear the UIC NAC and
silently skip recovery when Auto-Hibern8 status was latched too. Combined with
the prior ISR and event-history corrections, the source now follows all
identified `0x60` paths: direct event, no standalone EH queue, reset when
co-latched into EH, and no NAC-only suppression. These are source edits based
on static pseudocode comparison; no compile or runtime verification.

### UIC register validity predicates

The same factory `ufshcd_update_uic_error` pseudocode (`0xffffff8008c35ad0`)
checks the hardware error-valid bit (bit 31) and a nonzero layer-code mask
before recording layer events or setting NL/TL/DME software error flags:

- PHY: valid bit plus lane bits `& 0xf` (already matched by source).
- DL history: valid bit plus low 16 bits nonzero; source previously recorded
  any nonzero register value.
- NL: valid bit plus code `& 7`; TL: valid bit plus `& 0x7f`.
- DME: both valid bit and code bit 0.

Changed the primary `ufshcd_update_uic_error()` predicates to match those
factory gates. DL PA_INIT/NAC/replay interpretation remains a separate check,
matching the Image's subsequent classification path. This avoids turning
stale/non-valid register contents into event-history records or retry-triggering
UIC flags. No build/test/runtime validation.

### Duplicate worker state cleanup

Factory `ufshcd_err_handler` clears `eh_flags & 1` unconditionally after its
state/reset handling, including the early branch where HBA state is already
`RESET` (`ufs-error-work-stock-pseudocode-20261204.c`, initial state check and
common epilogue). The reconstruction previously jumped directly to `out` on
that branch, bypassing `ufshcd_clear_eh_in_progress()`. Updated the branch to
clear the flag before resource cleanup, matching the common factory epilogue.
This covers duplicate/coalesced work that observes the HBA already in reset.
Static comparison only.

### Interrupt aggregation placement checked

The factory worker's `0x80010000` write targets UTP interrupt aggregation
control (`mmio+0x4c`), and its gate is capability `UFSHCD_CAP_INTR_AGGR` set
with `UFSHCD_QUIRK_BROKEN_INTR_AGGR` clear. This matches
`ufshcd_is_intr_aggr_allowed()`. It occurs immediately before the initial
transfer/task completion processing and again after pending request clearing;
source reaches the same reset through `ufshcd_complete_requests()` →
`ufshcd_transfer_req_compl()` at those two points. No extra write is missing.

### Full worker tail cross-check (2026-12-05)

Re-read the complete factory worker body against current `ufshcd_err_handler()`
after the `0x60` and early cleanup corrections:

- Initial state guard, EH semaphore, PM reference, hold/release order, and
  `eh_flags` common clear now follow factory entry/exit behavior.
- Initial completion pass and post-software-clear completion pass both flow
  through `ufshcd_complete_requests()`; its transfer completion resets
  interrupt aggregation when the factory capability/quirk gate allows it.
- Factory's all-doorbells-occupied special handling frees the final transfer
  slot before host reset; source does the same when outstanding requests equal
  `(1UL << nutrs) - 1`.
- Reset decision is equivalent to factory `(saved_err & 0x70860) != 0` or
  UIC_ERROR with relevant `saved_uic_err & 7`; this includes the newly restored
  Hibern8 bits.
- After reset, source reports the bus reset and clears saved error words;
  successful reset additionally executes the recovered latched-response branch.
  Failed reset moves state to ERROR; no-reset/transient-NAC path restores
  OPERATIONAL and logs residual saved bits.

No additional tail discrepancy found in this static pass. This does not verify
helper internals outside the reviewed worker, runtime state values on the phone,
or full UFS/boot parity. No build/test/device action.
