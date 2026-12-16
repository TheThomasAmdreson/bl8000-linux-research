# UFS resume clock-failure rollback — 2026-12-05

## Factory evidence

Factory authority is `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`,
SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The saved raw listing `ufshcd-pm-wrappers-stock-disassembly-20261205.s`
contains `ufshcd_resume` at VA `0xffffff8008c2a504` (Image offset `0xbaa504`).

At entry, stock sets HBA `pm_op_in_progress` at `+0xa0`, then calls
`__ufshcd_setup_clocks(hba, true, false)` at `0xffffff8008c2a550` (target
symbol inventory: `0xffffff8008c31d6c`). If this clock setup returns nonzero,
the failure branch calls `ufshcd_vreg_set_lpm(hba)` at `0xffffff8008c2a564`
(target symbol `0xffffff8008c31b04`), clears `pm_op_in_progress` at
`+0xa0`, and enters the shared resume error-exit path. It does not go through
the later IRQ-disable/clock-shutdown branch, because IRQ enable has not yet
run. The source wrapper `ufshcd_setup_clocks(hba, true)` delegates to this
same clock helper.

## Source correction

In `sources/linux-4.19.191-stock-reconstruction/drivers/scsi/ufs/ufshcd.c`,
`ufshcd_resume()` previously jumped straight to `out` on clock setup error.
It now routes this failure through `disable_vreg_and_out`, calls
`ufshcd_vreg_set_lpm(hba)`, then reaches `out`. This restores the confirmed
rail rollback without disabling an IRQ that has not been enabled.

## Remaining parity question

The shared error exits also write event-history entries and notify the
variant. Field arithmetic matches the primary `struct ufs_stats` model:
event[0] starts at HBA `+0x260`, each `struct ufs_event_hist` is `0x68` bytes,
so `UFS_EVT_RESUME_ERR` id 8 is at `+0x5a0` and
`UFS_EVT_SUSPEND_ERR` id 9 is at `+0x608`. The factory common exits call the
variant event callback with event id 8 or 9 and a pointer to the error value;
primary `ufshcd_update_evt_hist()` performs the ring write and forwards the
same event/value pointer through `ufshcd_vops_event_notify()`.

Restored `ufshcd_update_evt_hist(hba, UFS_EVT_RESUME_ERR, ret)` and the
corresponding `UFS_EVT_SUSPEND_ERR` call at the common exits, guarded by
`ret != 0`. This reproduces the nonzero-only event and callback flow seen in
the Image. The source `struct ufs_event_hist` comments and stride match the
observed offsets; global exact-config layout validation is still pending.

## Status

Confirmed source reconstructions in this report include resume rail rollback,
nonzero suspend/resume error-history callbacks, crypto suspend/resume hooks,
vendor-resume link recovery, device-active retries, and link-recovery symbol
visibility. None has been compiled or run on the device. UFS suspend/resume
and the wider boot audit remain incomplete.

## Additional PM-path recoveries — same audit session

The saved decompiler result
`early-boot/ufs-flag-offset-function-review-20261204.c` and wrapper listing
show more source mismatches inside these same functions:

* `ufshcd_suspend()` calls `ufshcd_crypto_suspend(hba, pm_op)` at Image
  `+0xba9b34`, before `ufshcd_hold()`. Added that call and route its failure
  to the common exit. The factory rollback path calls
  `ufshcd_crypto_resume(hba, pm_op)` after releasing the HBA; added the
  matching resume after failed suspend recovery when crypto suspend had
  succeeded. The existing dispatch wrappers in `ufshcd-crypto.c` confirm the
  HBA/PM-op arguments and nullable callback behavior.
* `ufshcd_resume()` calls the crypto resume wrapper at Image `+0xbaa764`,
  after the device reaches active mode and before BKOPS restart. Added it;
  failure restores the previous device power mode and link state before the
  vendor suspend/rail/clock cleanup path.
* If the vendor `resume` callback fails, Image logs `vender resume failed`,
  calls `ufshcd_link_recovery(hba)` at VA `0xffffff8008c26cd0`, and continues
  when recovery succeeds. Added this recovery. The recovery failure follows
  the confirmed LPM/error-exit branch.
* Stock retries `ufshcd_set_dev_pwr_mode(hba, UFS_ACTIVE_PWR_MODE)` up to
  three times. Between failed attempts it checks/cancels pending `eh_work`
  at HBA `+0x1b0` and `inv_resp_work` at `+0x1e0`; these match source members.
  Added that bounded retry and synchronization. The stock failure path restores
  the saved device mode and link state; source now saves both states.
* Factory exports `ufshcd_link_recovery` and the MediaTek source calls it
  from another translation unit. Primary source had it `static` and without
  the public declaration/export; changed it to global, declared it in
  `ufshcd.h`, and added `EXPORT_SYMBOL_GPL` to match cross-file use and the
  factory export table.
* The successful factory resume path loads the callback at variant-ops
  `+0x78` and calls it with HBA and `1` at VA `0xffffff8008c2a184`
  (Image `+0xbaa184`). The factory table's callback slot resolves to
  `ufs_mtk_apply_dev_quirks` (`0xffffff8008c53710`), matching the primary
  `.apply_dev_quirks` initializer. Added
  `ufshcd_vops_apply_dev_quirks(hba)` after crypto/BKOPS and delayed-work
  resume cleanup, before clock-gating resume. The callback refreshes vendor
  ref-clock wait configuration; its result is ignored in the Image path.
* Factory suspend gates HPB and Turbo Write worker suspension on feature state
  `== 1` before crypto suspend. The existing `ufsf_hpb_suspend()` and
  `ufsf_tw_suspend()` wrappers implement those state checks; added both calls
  under `CONFIG_SCSI_UFS_FEATURE`. Successful resume invokes their resume
  counterparts, and suspend rollback resumes both feature workers before
  releasing the HBA and restoring crypto state. Added those calls at the
  corresponding PM exits.

These additions are source reconstructions from the exact Image pseudocode
and call-target inventory, but remain uncompiled. Do not treat them as
validated until a future user-authorized build/layout pass. Broader Image
parity (including every PM wrapper and USB/LK boot handoff) remains open.

## IRQ-path correction — enable state, not registration

An initial reading treated the absence of `request_irq()`/`free_irq()` calls
in the PM functions as evidence that no IRQ gating occurred. That was
incorrect; this subsection supersedes the earlier IRQ conclusion and the
2026-12-05 SESSION_CONTEXT note.

The saved suspend disassembly has the guarded sequence at
`0xffffff8008c29cb4..0xffffff8008c29cc4`: load HBA byte `+0xfc`; if nonzero,
load IRQ number `+0xf8`, call `disable_irq()` at
`0xffffff80082ae6d4`, then clear `+0xfc`. It occurs after the variant suspend
callback and before `__ufshcd_setup_clocks(..., false, ...)`. The resume
disassembly has the
inverse at `0xffffff8008c2a5fc..0xffffff8008c2a610`: if `+0xfc` is zero, call
`enable_irq()` at `0xffffff80082ae8c8` with IRQ `+0xf8`, then set the byte.
This happens after clock setup and before `ufshcd_vreg_set_hpm()` at
`0xffffff8008c32238`. The resume HPM failure path checks `+0xfc` again,
conditionally calls `disable_irq()`, and clears it before regulator/clock
cleanup. The HBA layout probe confirms `irq` at `+0xf8` and
`is_irq_enabled` at `+0xfc`.

The handler is registered once in probe/init and remains registered across PM;
PM only gates the IRQ. The source now disables it before clock shutdown and
reenables it after clock setup, matching factory ordering. Replaced the
erroneous PM-time `free_irq()`/
`request_irq()` helpers with wrappers over `disable_irq()`/`enable_irq()`,
keeping the HBA boolean synchronized. Resume enables the IRQ before the HPM
call, matching the Image order. The HPM failure branch disables IRQ and
clocks and rolls HBA/device rails back to LPM. Source init still uses
`devm_request_irq()` and sets `is_irq_enabled` only on success.

This PM correction is based on exact Image disassembly, symbol identities,
and the AArch64 HBA record-layout probe. It has not been compiled or run.
Broader UFS and USB/LK audit remains open.

## Factory init IRQ-registration path

The saved `ufshcd_init` pseudocode at `0xffffff8008c2b328`
(`ufshcd-init-stock-pseudocode-20261204.c`, lines 591–603) calls
`0xffffff80082b4760` with `(dev, irq, ufshcd_intr, NULL, 0x80,
"ufshcd", hba)`. The equivalent disassembly call is saved at Image offset
`0xbac224` in `ufshcd-init-stock-disassembly-20261204.s`; the pseudocode
shows the seven-argument managed threaded-IRQ ABI, with `IRQF_SHARED` (`0x80`)
and NULL thread. Neighboring factory users identify this helper family as
`devm_request_threaded_irq`/`devm_request_irq`.

Only a zero result sets HBA byte `+0xfc` (the layout probe labels it
`is_irq_enabled`). A nonzero result takes the `request_irq_failed` log and
common `ufshcd_init` unwind. On success, the managed IRQ stays registered;
PM checks this state byte and calls `disable_irq(irq)` / `enable_irq(irq)` as
recorded above. The active source's `devm_request_irq()` is the NULL-thread
wrapper for this same registration contract and sets the boolean on success.
This closes the source/Image registration-lifetime question for the audited
init and PM paths; full `ufshcd_init` error-unwind parity and the wider boot
audit remain open.

## HBA regulator helper applicability for the factory DT

The source resume and HPM-error cleanup also call
`ufshcd_hba_vreg_set_hpm/lpm()`. The official embedded factory FDT
`analysis/vendor-artifacts/bl8000/lk-main-dtb-embedded-20261130.fdt` (SHA-256
`f98edb3ae5b5d973550e7736da13ade7b8dbbaa841d84e51dbd89c49f3b85882`) and the
LK overlay-0 result (`lk-main-dtb-overlay0-20261130.fdt`, SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`) both
identify `/ufshci@11270000` as `mediatek,mt8183-ufshci` and have no
`vdd-hba-supply` property. They expose `vcc-supply` instead. Active
`ufshcd_populate_vreg(dev, "vdd-hba", &info->vdd_hba)` therefore leaves
`info->vdd_hba` absent for the factory tree, and the HBA-Vreg helper calls are
no-ops on this target. This bounds their extra source-side presence: they do
not alter rails in the factory DT configuration. Device VCC/VCCQ/VCCQ2
operations are separately reconstructed and remain active.

## Resume rollback clock-scaling parity

The saved factory resume disassembly's `ufshcd_vreg_set_hpm()` error edge
disables IRQ when HBA `+0xfc` is set (`0xffffff8008c2a64c`), performs the
optional feature-side synchronization, then calls
`__ufshcd_setup_clocks(hba, false, false)` at `0xffffff8008c2a804`, calls
`ufshcd_vreg_set_lpm(hba)` at `0xffffff8008c2a80c`, and clears
`pm_op_in_progress`. The vendor/link-recovery rollback funnels through the
same clock shutdown path after its variant suspend callback. Neither path
calls `ufshcd_suspend_clkscaling()`; resume clock scaling is only resumed on
the success path.

Removed the source-only `ufshcd_suspend_clkscaling()` call from both resume
error cleanup labels. Scaling remains suspended from the preceding successful
suspend, because resume has not reached its success-only
`ufshcd_resume_clkscaling()` call. Current `ufshcd.c` SHA-256 after this
correction: `88d8c639e9ea74d5956c634bbc02e16b019b69f346f7f6509214546052e1a5d0`.
No build/test was run.

## Resume cleanup label cross-check

Re-read the full saved `ufshcd_resume` decompilation at
`ufs-flag-offset-function-review-20261204.c`, lines 533–800, against the
active source labels. A failed initial `__ufshcd_setup_clocks(hba, true, 0)`
reaches factory `LAB_ffffff8008c2a560`, which calls
`ufshcd_vreg_set_lpm()` (`0xffffff8008c31b04`), clears
`pm_op_in_progress`, and records the resume error; source label
`disable_vreg_and_out` performs the same effective cleanup. A failed
`ufshcd_vreg_set_hpm()` takes the shared factory rollback beginning around
`0xffffff8008c2a788`: conditional IRQ disable, optional feature-worker
synchronization, controller clocks off, device VRegs LPM, clear PM flag, then
error-history recording. The source `disable_vreg_and_vops_clks` has those
same target-relevant operations; its extra HBA-Vreg LPM helper is a no-op
because the factory DT has no `vdd-hba-supply`.

Vendor resume plus failed link recovery reaches the factory LPM error exit;
source `disable_vreg_and_out` likewise restores device rails. Failures after
link/device state transitions additionally restore the old state and invoke
the variant suspend callback before the same rail/clock rollback. The source
labels map those paths through `set_old_link_state`, `vendor_suspend`, and
the cleanup labels. This confirms the prior clock-scaling removal did not
leave an obvious extra resume-failure operation. Full instruction-by-
instruction PM exit and init-unwind review is still open; this is not boot
audit completion.

Current `ufshcd.c` SHA-256 remains
`88d8c639e9ea74d5956c634bbc02e16b019b69f346f7f6509214546052e1a5d0`.
No source change, build, test, flash, reboot, or device operation was made in
this cross-check.

## `ufshcd_init()` post-IRQ failure unwind checkpoint

Compared the saved factory function at
`ufshcd-init-stock-pseudocode-20261204.c`, lines 591–750, with active
`ufshcd_init()` at `ufshcd.c`, lines 8630–8718. Factory clears interrupt
status, masks controller interrupts, issues barriers, then requests the
shared IRQ; only success sets HBA `+0xfc`. The source has the same ordering
and sets `is_irq_enabled` only on success. A request failure skips SCSI host
creation and reaches the common cleanup, where the factory clears `+0xfc`
and calls `ufshcd_hba_exit()`; source `exit_gating`/`out_disable` clears the
flag, exits scaling/gating, and calls the same HBA exit helper.

After IRQ success, factory next adds the SCSI host, invokes the variant device
reset callback, initializes crypto, then enables HCE. On crypto or HCE error,
the pseudocode calls `0xffffff8008c0e934(param_1[7])` before scaling/gating
teardown and `ufshcd_hba_exit()`; HCE failure also prints host state/registers.
The call target is now resolved as `scsi_remove_host(hba->host)`, not a crypto
helper: `param_1[7]` is the HBA's `Scsi_Host *`, and factory accesses
`host + 0x40` as `scan_mutex` and `host + 0x1d0` as `shost_state`. Both offsets
match the exact source-tree Clang record layout
`ufs-hba-layout-clang11-after-kabi-reserves-20261205.txt` (scan_mutex at
64/0x40; shost_state at 464/0x1d0); the state transitions and cleanup call
shape also match `drivers/scsi/hosts.c:scsi_remove_host()`. Active
`ufshcd_init()` already has `out_remove_scsi_host: scsi_remove_host(hba->host)`
for crypto/HCE errors, so this discrepancy is closed. Earlier language
suggesting crypto cleanup was incorrect and is superseded by this resolution.
No source edit or build was needed.

### Follow-up: init cleanup callee resolved

Reopened the persistent Ghidra project read-only and exported the exact
callee at `0xffffff8008c0e934` to
`ufshcd-init-cleanup-callee-stock-pseudocode-20261205.c`. The body takes a
`Scsi_Host *`, locks at `host + 0x40`, inspects the state word at
`host + 0x1d0`, and in selected states calls helpers at
`0xffffff8008c20004`, `0xffffff800824ec14`, `0xffffff8008c1a63c`, and
`0xffffff8008c1e07c`, with state writes and unlocks. This is
`scsi_remove_host()`: exact `Scsi_Host` layout places `scan_mutex` at `+0x40`
and `shost_state` at `+0x1d0`, with the same state transitions and cleanup
helper sequence as `drivers/scsi/hosts.c`. Factory cleanup therefore matches
source label `out_remove_scsi_host`; the open discrepancy is closed. Project
reopened read-only (`-readOnly -noanalysis`); database was not changed. No
source edit or build.
## HBA exit decompilation checkpoint

Exported factory `ufshcd_hba_exit` at `0xffffff8008c2afc0` from the saved
Ghidra project, read-only, to
`ufshcd-hba-exit-stock-pseudocode-20261205.c`; also exported callee
`0xffffff8008ea4bac` to `ufs-feature-hbaexit-callee-stock-pseudocode-20261205.c`.
The main function confirms the `is_powered` guard, variant regulator/exit
callbacks, device-VReg shutdown, feature-region synchronization/cleanup,
controller clock shutdown, VReg state clear, and device-model free/null.
Active `ufshcd_hba_exit()` covers the variant callback, device VRegs, scaling,
controller clocks, HBA VRegs, `is_powered`, and model free/null. It does not
have explicit matching operations for the factory feature-region block (HBA
offsets `+0xb28`, `+0xb30`, `+0xc02`, `+0xb48` in this function). The called
helper `0xffffff8008ea4bac` accepts the feature subobject and dispatches a
feature operation through a callback at feature `+0x440`, then sets a state
byte at `+0x720`; its semantic name and relationship to source HPB/TW suspend
remain to be established. This is now a concrete possible source/Image
cleanup gap, not yet enough evidence to add a source call. Next map the
factory feature fields/callback and compare the full `ufsf_hpb_suspend`,
`ufsf_tw_suspend`, HPB/TW release lifecycle. No code change, build, or device
operation in this check.

### HBA-exit feature-region call resolved as clock-scaling suspend

The apparent feature-cleanup gap above was caused by reading the HBA offsets
as a feature object. Exact HBA layout instead maps `+0xb28` to `caps`,
`+0xb30` to `devfreq`, `+0xc02` to `clk_scaling.is_suspended`, and `+0xb48` to
`clk_scaling.window_start_t`. The bit test is
`UFSHCD_CAP_CLK_SCALING` (`1 << 2`); its source predicate is
`ufshcd_is_clkscaling_supported()`. Therefore the two guarded blocks in the
factory HBA-exit pseudocode are the two clock-scaling suspend attempts already
present in active `ufshcd_hba_exit()` (the second is idempotent after the
first marks `is_suspended`). Both reach `devfreq_suspend_device()` and clear
`window_start_t`, matching `__ufshcd_suspend_clkscaling()` in source.

The callee export at `0xffffff8008ea4bac` dispatches the devfreq governor
event with argument `4` (`DEVFREQ_GOV_SUSPEND`) and NULL data, confirming the
API behavior; its additional lock/latch operations are vendor implementation
details of that event path. It is not HPB/TW feature cleanup. This resolves the
candidate HBA-exit omission; no new source change is supported. Factory
decompilations and the callee export remain saved alongside this report.

## UFS PM wrapper source/Image cross-check

Cross-checked the active exported PM wrappers in `ufshcd.c` against the
factory wrapper listing `ufshcd-pm-wrappers-stock-disassembly-20261205.s`
(Image VA range `0xffffff8008c295f8..0xffffff8008c2ad77`). The bounded paths
match in these reviewed details:

* System suspend returns early for a null or unpowered HBA, synchronously
  cancels the delayed runtime-PM recheck before comparing requested/current
  device and link states, resumes runtime PM when the device is already
  runtime-suspended, then calls the system suspend helper. It sets
  `is_sys_suspended` only on success.
* System resume returns `-EINVAL` for a null HBA and skips the system resume
  helper when unpowered or runtime-suspended; it clears `is_sys_suspended`
  only on success.
* Runtime suspend/resume return `-EINVAL` on null HBA and skip their helper
  when unpowered. Shutdown skips when already off, otherwise obtains the
  runtime-PM reference and invokes shutdown suspend; it reports errors but
  returns zero to permit shutdown.

These are source/Image checks of wrapper control flow and state gates, not a
review of every tracepoint argument or all callees. No source change was
needed. Current source hashes at review time: `ufshcd.c`
`849704b94d0df214eef3b782c4a4eaac7e8a50f04a5ec1b89b44d9b95859bcbd`,
`ufshcd.h` `ec249feeb1f631de1be029e932ddf21d8fa3cab159eea03940ca2eb273d61e14`.
No build, test, flash, reboot, or device operation was performed.
