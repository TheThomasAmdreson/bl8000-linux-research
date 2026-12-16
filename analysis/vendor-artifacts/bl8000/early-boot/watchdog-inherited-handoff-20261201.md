# Inherited LK watchdog handoff to Linux core — 2026-12-01

## Authority

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Relevant instruction export: `watchdog-core-registration-and-ping.s`; driver export: `../watchdog-driver.s`; exact factory config: `../../../../diagnostics/android-stock-boot-20261130/kernel-config.txt`; symbol map: `../vendor-kallsyms-watchdog-20261130.txt`.
Address-selected Ghidra pseudocode export: `watchdog-function-pseudocode-20261201.c` (read-only extraction from the saved Image project; routines were selected by runtime VA because KALLSYMS names are not Ghidra labels).

## Static path and ABI

1. Stock `mtk_wdt_probe` is Image offset `0x000bfbf4`, input `x0=&pdev->dev`. It maps the watchdog resource, places `watchdog_device` in the private object, sets stock defaults (`timeout=31`, `max_hw_heartbeat_ms=31000`), and initializes watchdog ops/info/parent and driver data. The object offsets are documented in `mtk-wdt-reset-controller-source-review-20261201.md`.
2. Before registration, probe reads `WDT_MODE` (`wdt_base+0`). If `MODE.EN` is set, it atomically ORs mask `8` into `watchdog_device.status` at `wdd+0x90`, marking `WDOG_HW_RUNNING`, then programs the 31-second length and reloads WDT. If MODE.EN is clear, it marks `WDOG_STOP_ON_REBOOT` (mask `4`). The exact stores/calls are at Image offsets `0xbfcc0..0xbfd60` in `watchdog-driver.s`.
3. Probe calls `devm_watchdog_register_device` at `0xbfd6c`, which reaches `watchdog_dev_register` at `0xd7e51c`. Its exact code tests the hardware-running status bit at `wdd+0x90`. For a running device it pins the ops owner and core-data device, then checks the `handle_boot_enabled` byte. With the factory option enabled it starts the watchdog hrtimer immediately (`timer` at core-data `+0x478`, delay 0, mode 1); otherwise the stock diagnostic says that pre-userspace kernel handling is disabled.
4. The timer callback `watchdog_timer_expired` (`0xd7e8ac`) queues `watchdog_ping_work` (`0xd7e860`) on the watchdog worker. The worker locks the per-device mutex and calls `__watchdog_ping` (`0xd7e8d4`) while `WDOG_HW_RUNNING` or `WDOG_ACTIVE` is set. `__watchdog_ping` dispatches the registered driver's `.ping` callback (`mtk_wdt_ping`, `0x000c012c`) and updates/rearms the worker timer. These callback addresses and arguments are in `vendor-kallsyms-watchdog-20261130.txt` and the raw instruction export.
5. The factory config sets `WATCHDOG=y`, `WATCHDOG_HANDLE_BOOT_ENABLED=y`, and `MEDIATEK_WATCHDOG=y`. The driver's maximum hardware heartbeat is 31,000 ms; the watchdog core's source formula picks `min(timeout_ms,max_hw_heartbeat_ms)/2`, yielding a nominal ~15,500 ms interval while the hardware is running but userspace has not activated the watchdog.

The address-selected decompilation of `watchdog_dev_register` confirms its input is the `watchdog_device *`, its `wd_data` association is stored at `wdd+0x88`, and it branches on `wdd.status` bit 3 before holding the ops/device references and conditionally starting the hrtimer. The decompiled `watchdog_ping_work` checks status bits 0 and 3 under the core-data mutex. `__watchdog_ping` at runtime VA `0xffffff8008dfe8d4` performs the minimum-hardware-heartbeat gate, then calls the callback pointer from `wdd->ops` with CFI type ID `0xbe274fca2d8b1887`, and schedules/cancels the timer according to active/hardware-running state and timeout values. Raw instructions remain authoritative for exact offsets where Ghidra's generic pointer types are imprecise.

## Reconstruction and consequence

The active reconstruction contains the inherited-running detection, `WDOG_HW_RUNNING` update, initial timeout/reload, MTK ping callback, watchdog core worker path, and all three stock config selectors. The `mtk_wdt_start` mismatch corrected earlier is separately recorded in `mtk-wdt-start-source-review-20261201.md`. This static path explains how the reconstructed kernel is intended to keep an LK-started 30-second watchdog serviced before userspace starts; it does not require assuming that userspace opened `/dev/watchdog`.

## Necessary conditions for repeated Linux pings

| Gate | Exact behavior when true | Failure/disabled result |
|---|---|---|
| `CONFIG_WATCHDOG=y` | Builds watchdog core and MTK platform driver. | The saved #103 `.config` says `# CONFIG_WATCHDOG is not set`: neither code path exists, so Linux cannot perform the initial MTK probe kick or periodic pings. |
| `WDT_MODE.EN=1` at MTK probe | `mtk_wdt_init()` marks `WDOG_HW_RUNNING`, sets the 31-second timeout and reloads once before core registration. | With EN clear, probe sets `WDOG_STOP_ON_REBOOT`; the inherited-running timer is not started. |
| Watchdog core/worker and device registration succeed | `watchdog_cdev_register()` installs timer/work state and retains references for a running device. | Core init, worker, misc/cdev or registration failure prevents the normal scheduled worker path; the probe's earlier hardware interaction does not establish continued pinging. |
| `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y` and runtime parameter true | The stock core starts a relative hrtimer with zero delay; expiry queues `watchdog_ping_work`, which checks `WDOG_ACTIVE || WDOG_HW_RUNNING` and invokes `__watchdog_ping()`/MTK `.ping`. | With the option false, stock prints the pre-userspace handler-disabled message and does not start this timer. |

The reconstructed BL8000 defconfig has `WATCHDOG`,
`WATCHDOG_HANDLE_BOOT_ENABLED`, and `MEDIATEK_WATCHDOG` enabled. This proves
the intended source/config path, not a generated config or successful
candidate build. The retained #103 config conclusively excludes the watchdog
code from that attempt, so its ACM runtime cannot validate or refute the
reconstructed watchdog handoff.

## Limits

This closes the source/control-flow explanation for the pre-userspace service path in the reviewed Image spans. It does not prove a candidate build contains the exact same code, that probe found `MODE.EN` in attempt #103, that `handle_boot_enabled` was true in #103, or that a specific later reset was caused by watchdog expiry. #103 explicitly had `CONFIG_WATCHDOG` off and therefore cannot validate this handoff. Its retained console ends at 28.92 seconds without a reset cause; the LK dump has no matching log sequence. No build, test, flash, reboot, or device operation was performed.

## Initcall ordering cross-check — 2026-12-02

The exact factory initcall descriptor inventory places `watchdog_init` at
descriptor Image offset `0x1cb86a8`, level `4s`, with callback thunk
`watchdog_init$3078029db85d01dac02c4a0541bd620b.cfi_jt` at VA
`0xffffff8009272448`. It places `mtk_wdt_driver_init` at descriptor
`0x1cb9578`, level `6`, with callback thunk VA `0xffffff8009271514` (the
descriptor inventory resolves it as an interior CFI-thunk address). The
driver body is separately identified at Image offset `0x1ba7180` and calls
`__platform_driver_register` for `mtk_wdt_driver`.

The candidate `watchdog_core.c` declares `subsys_initcall_sync(watchdog_init)`;
the driver uses the level-6 platform-driver registration macro. Therefore the
static ordering is: watchdog core creates its worker/class and drains deferred
watchdog registrations at level 4s, then the MTK platform-driver registration
runs at level 6. If probe sees the inherited `WDT_MODE.EN` bit, it marks
`WDOG_HW_RUNNING`, programs the watchdog and registers it; the core's
`handle_boot_enabled` branch can then start its zero-delay hrtimer. The exact
factory and reconstruction configs both enable `WATCHDOG`,
`WATCHDOG_HANDLE_BOOT_ENABLED`, and `MEDIATEK_WATCHDOG`.

This removes an initcall-order ambiguity from the static handoff explanation.
It does not establish that either initcall completed successfully in #103,
that its watchdog mode bit was set, or that a later reset was caused by WDT.
The candidate #103 kernel specifically had `CONFIG_WATCHDOG` disabled, so its
28.92-second run cannot validate this stock-configured service path.

## Pretimeout registration gate cross-check — 2026-12-04

The final `watchdog_dev_register()` wrapper calls
`watchdog_cdev_register(wdd)` first and then `watchdog_register_pretimeout(wdd)`;
only a nonzero pretimeout result causes cdev rollback. The BL8000 MTK
`watchdog_info.options` contains `WDIOF_SETTIMEOUT`, `WDIOF_KEEPALIVEPING`, and
`WDIOF_MAGICCLOSE`, and does not contain `WDIOF_PRETIMEOUT`. The active
`watchdog_register_pretimeout()` therefore returns 0 at its initial options
check, before allocating a pretimeout object or entering its error path. This
closes the possible pretimeout-allocation failure as a blocker to watchdog
registration for this driver. The cdev registration and inherited-running
timer analysis above remains conditional on the ordinary core/driver
registration gates and runtime `WDT_MODE.EN`/`handle_boot_enabled` values.

This is source/control-flow corroboration for the current reconstruction,
paired with the exact Image `watchdog_dev_register()` call sequence and the
driver options already recovered in `watchdog-driver.s`; it is not a runtime
observation of candidate #103. No build, test, or device operation was run.

## Retained runtime cross-check from candidate #108 (not #103/#109)

The pstore file recovered during the later #109 session identifies itself as
`4.19.191-bl8000-usb108-backlight-reboot-fix` (`#108`); the companion
recovery note explicitly says these records are stale relative to #109. This
is useful as a separate historical runtime check for the candidate watchdog
handoff, but must not be attributed to #109 or #103. The retained #108 build
configuration at `build/independent-kernel108-backlight-reboot-fix/.config`
has `CONFIG_WATCHDOG=y`, `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y`, and
`CONFIG_MEDIATEK_WATCHDOG=y`.

In the #108 console, `watchdog_init` returns at uptime `0.044558`; MTK driver
init begins at `0.672701`, detects the inherited watchdog at `0.673405`, and
logs reloads at `0.674457` and `0.676659`. Periodic `[wdtk] kick watchdog`
records then appear at `16.180654`, `31.684655`, `47.188655`,
`62.692654`, `78.196655`, `93.700654`, and `109.204654`—about 15.504 seconds
apart, consistent with the 31-second hardware timeout and half-timeout core
worker interval. At uptime `124.219076` the driver reports shutdown, followed
by `reboot: Power down` at `124.227446`. This confirms that one retained
candidate run serviced the inherited watchdog well beyond 30 seconds and
ended through an orderly power-down. It corroborates the static code path; it
does not establish that the latest reconstruction has identical bytes or
change the unproven reset cause for #103.

## #103 timeout-window comparison (2026-12-03)

The exact LK loader slice at `0x46029f66..0x46029f70` calls the WDT length
helper with argument 30 immediately before the conditional secure handoff
sequence. The helper writes `(30 << 11) | 8` to `WDT_LENGTH` and the next
helper writes reload key `0x1971` to `WDT_RST`. The surrounding exact Thumb
listing shows both architecture-selector paths converge at `0x46029f66`:
selector zero branches there directly, while nonzero goes through the
`32Bit`/`64Bit` diagnostic and falls through to the same sequence. Thus this
is a shared K32/K64 loop refresh, not a K64-only watchdog setup. The #103
`bootopt` parser selects K64, but does not prove that the state loop reached
this callsite in #103. See `lk-bootopt-arch-log-branch-20261205.s` and
`lk-smc-boot-abi-review-20261205.md` for the register/dataflow reconciliation.

The retained #103 console's latest periodic marker is
`BL8000_USB103 heartbeat 28.92` at kernel time `28.921430 s`; the next expected
one-second heartbeat is absent. If (and only if) the LK state loop reached
this common 30-second refresh and `WDT_MODE.EN` remained set, a reset around
30 seconds from this
pre-handoff reload would be temporally consistent with the last saved marker,
with roughly 1.08 seconds between it and a nominal 30-second expiry. However,
the retained console is not a reset-cause register, the post-run PLLK dump has
no matching LK log and restores an unattributed retained tuple
`0x6/0x44/0x6`, and no #103 timer-mode/last-reload sample exists. Thus the
timing strengthens watchdog expiry as a hypothesis but does not attribute the
reset. It must not be upgraded to a confirmed cause.

The later candidate #108 pstore has periodic `[wdtk] kick watchdog` lines
roughly every 15.504 seconds and remains alive through 124.2 seconds; this is
independent evidence for the Linux service interval, not evidence about #103.
The short `diagnostics/usb103-watchdog-reboot-capture.txt` contains only host
capture start/end timestamps and no serial/reset marker, so it cannot close
the attribution gap.

## Captured stock boot-parameter default cross-check — 2026-12-04

The captured factory config sets `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y`.
Active 4.19 `drivers/watchdog/watchdog_dev.c` initializes the built-in
`handle_boot_enabled` parameter to `IS_ENABLED(CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED)`;
with this config its compiled-in default is true. The retained stock boot
command line at `diagnostics/android-stock-boot-20261130/cmdline.txt` contains
neither `watchdog.handle_boot_enabled=` nor `handle_boot_enabled=`, and the
paired `bootconfig.txt` has no watchdog override. The active reconstruction
defconfig also selects the same watchdog core, boot-enabled option and MTK
driver. Thus the parameter-default gate is statically aligned for the captured
factory configuration/command line; it is no longer an open source question.

This does not show that #103 used the same config or effective command line:
its preserved `.config` has `CONFIG_WATCHDOG` disabled, so the watchdog core
and MTK driver were absent regardless. Nor does the captured stock cmdline
prove the transient `WDT_MODE.EN` bit at Linux probe or a reset cause. That
runtime state remains unresolved. Evidence hashes: stock config
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`, command
line `f23691d3982d449d01184ec8ae046d1547b3691ab89a84061c20d6d21bc63701`, and
active `watchdog_dev.c`
`c54775ee708cfcb68ce06d8146df9570c4accb72f32bc76a91ae8bb614190834`.

## Same-capture stock PL/LK and Linux runtime cross-check — 2026-12-04

The rooted stock boot capture attributes `pl_lk.txt`, `dmesg.txt`, and the
factory config to one live Android 13 boot (`diagnostics/android-stock-boot-
20261130/README.md`, capture-index SHA-256s). Its retained PL/LK RGU snapshot
reports `MODE: 0x4D` (`pl_lk.txt`, line 23). The active MTK driver defines
`WDT_MODE_EN` as bit 0
(`sources/linux-4.19.191-stock-reconstruction/drivers/watchdog/mtk_wdt.c:43`),
so this captured
register value has EN set. Later in the same boot's dmesg, the stock
`watchdogd` thread logs kicks at 63.278721, 78.780183, 94.280277, and
109.780372 seconds, consistent with a running 31-second watchdog being
serviced at roughly half-timeout intervals. Factory config has
`WATCHDOG=y`, `WATCHDOG_HANDLE_BOOT_ENABLED=y`, and `MEDIATEK_WATCHDOG=y`.

Together these are direct same-capture evidence that the factory boot had an
enabled WDT mode in the retained LK RGU snapshot and that Android later serviced
the watchdog. They do not expose the exact Linux probe read or early pre-userspace
ping trace because the captured dmesg ring starts after that point. The source
and built-in parameter default make inherited service the expected path, but
the precise early runtime callback sequence is not directly logged. This stock
run must remain separate from #103: #103's preserved candidate config has
`CONFIG_WATCHDOG` disabled, and its reset cause is still unproven.

Evidence hashes: `pl_lk.txt` SHA-256
`c107290c702557da73778609480a4cf3ed74af09737b997330fd702960e10ee2`;
`dmesg.txt` SHA-256
`08821825d8baebae5b55e0e79eb6888abe0beab61116473e40405bda7fe2c6ea`;
config SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.

## #103 ACM runtime boundary recheck — 2026-12-05

Re-read the candidate's direct live capture and retained ramoops, rather than
relying only on the earlier timeout-window summary. `usb103-acm-live-capture.txt`
shows deferred probe successfully binding MTU3 `11201000.usb0`, the Type-C
sink transition to USB device role, configfs composite bind, `/dev/ttyGS0`, and
an interactive shell. Both the direct capture and `pstore-after-reboot-current.txt`
contain one-second heartbeats through `28.921430 s`; the pstore capture ends
after that heartbeat without a kernel panic or orderly reboot trace. The exact
#103 config at `build/independent-kernel103-force-vbus/.config` has
`# CONFIG_WATCHDOG is not set`, so neither the Linux watchdog core nor MTK WDT
service driver can account for a Linux ping during this attempt.

This confirms the limited runtime milestone: Linux reached `/init`, successfully
enumerated the device gadget path, and remained alive at least through 28.92 s.
Together with the separate LK disassembly showing a shared 30-second WDT
refresh after the K32/K64 selector paths converge, timeout is temporally
plausible after the last captured heartbeat. The #103 bootopt parser selects
K64, but it does not prove that the LK state loop reached the common refresh
callsite. It is **not proven** that this LK path ran in #103, that EN remained
set, or that a WDT reset caused the observed restart;
the host capture file has only start/end timestamps, and the later PLLK/pstore
artifacts do not provide an attributable reset-cause record. Do not describe
the #103 ACM run as validation of the factory watchdog handoff: it explicitly
omitted watchdog support.

Artifact SHA-256: live ACM capture
`8ee49dd4ed0a62f6cc59c41db2a2fb3798a766f477f7a0dc644170dd844eeeb7`, retained
pstore `42ac3c204b35a23d80c5422c9c55d3eaec37f35b19b9d10f94bf6aaa68acb747`,
host watchdog-window capture
`9184071c629df1a31c739c9c013efb357a993a9c456ab4e6d39e102abeb8967b`. Static
factory service-source review above remains distinct from this candidate
runtime result. No device action, build, test or flash was run for this review.

## Candidate #104 watchdog-on differential cross-check — 2026-12-05

The archived #104 report and direct ACM capture provide a useful differential
for #103, with strict candidate-only scope. #104 reports the same
`linux-4.19.191-kernel70-usb` source base, same USB2 DTB, same base ramdisk,
and saved modified-source snapshots matching #103 after normalizing only the
USB103/USB104 log labels; the packaged DTBO SHA was also recorded as identical.
The resolved configs, when watchdog-related entries are excluded, differ only
by `LOCALVERSION`; #103 has `CONFIG_WATCHDOG` off, while #104 enables
`CONFIG_WATCHDOG`, `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED`, and
`CONFIG_MEDIATEK_WATCHDOG`.

In #104, kernel identity and uptime were read over ACM at 140.85 s. The raw
capture contains heartbeat through `140.369536 s` and `[wdtk] kick watchdog`
at `124.692603 s` and `140.196602 s`, with earlier periodic kicks as well.
Thus a closely controlled candidate run with the Linux watchdog path enabled
kept ACM and Linux alive far beyond #103's last heartbeat at 28.921430 s, and
directly observed Linux watchdog kick logging. Image SHA-256:
`4a67d81ac62f41e7a9b65552dd6b2a5071b347035500b0337423c3df9ef534d8`; config
SHA-256 `75d7e2d9386e05090bde8dd51d961dacff5715f9b4193954481ac6038f0ce744`;
ACM capture SHA-256
`289c2176eed48c12fdd790acf8b2e7d8bd6bd160105d9579d756a096d7418d23`.

This strengthens the inference that the missing Linux watchdog service in
#103 explains its ~29-second cutoff, because the recorded primary configuration
difference is the watchdog feature set. It still does not prove #103 reset
cause, isolate the contribution of each of the three config switches, establish
byte-for-byte equality of every unrecorded input, or show parity with the
factory Image. #104 is a historical candidate test; no new build/device action
was performed for this audit pass.

## LK pre-refresh helper at `0x460598d8` — 2026-12-05

Decoded the previously unidentified helper immediately before the 30-second
watchdog length/reload writes. At LK payload VA `0x460598d8` (Thumb), caller
`0x46029f66` enters with no required argument because the helper overwrites
`r0`; it saves `{r3,lr}`, calls `0x46036430(316)`, then
`0x46036480(316)`, writes `1` to MMIO `0x10017078`, restores registers, and
tail-branches to `0x460598c4`. The tail target writes `0x11`, then `0`, to the
same MMIO register and returns. This bounds the helper's observable
operations. The address lies at offset `+0x78` within the active
`sys_timer@10017000` resource (`compatible = "mediatek,mt6765-timer"` in the
effective DT inventory); its specific register purpose is still unresolved.

The first callee `0x46036430(r0)` bounds `r0` against the maximum ID from a
global, then computes distributor address
`0x0c000000 + 0x180 + 4*(r0>>5)` and writes `1 << (r0&31)`. Offset `0x180` is
`GICD_ICENABLERn`; for ID 316 the target is `GICD_ICENABLER9` at
`0x0c0001a4`, bit 28, so this disables that interrupt. The second callee
`0x46036480(r0)` bounds the ID and executes
`mcr p15,0,r0,c12,c12,1`, the AArch32 GICv3 `ICC_EOIR1` write; with r0=316 it
EOIs interrupt 316. The exact instruction encodings are shipped-LK evidence;
register names come from the ARM GIC architecture mapping and distributor
register layout. Tail helper `0x46071a28` and the maximum-ID global remain to
be resolved.

Instruction listing is saved at
`early-boot/lk-watchdog-pre-refresh-helper-20261205.s`; source artifact
`analysis/lk-a-core.bin` SHA-256 is
`be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`. This
helper disables and EOIs IRQ 316, then writes `1`, `0x11`, and `0` to the
register at offset `+0x78` of the `sys_timer@10017000` resource, before the
established LK WDT_LENGTH/WDT_RST sequence in the state-loop candidate. The
meaning of this timer-register sequence, helper reachability in #103, and
attempt-specific execution are still unresolved.

### Timer-register offset cross-check — 2026-12-05

The active 4.19 `drivers/clocksource/timer-mediatek.c` defines generic GPT
registers as `GPT_CTRL_REG(n)=0x10*n`, `GPT_CLK_REG(n)=0x04+0x10*n`,
`GPT_CNT_REG(n)=0x08+0x10*n`, and `GPT_CMP_REG(n)=0x0c+0x10*n`. Under that
layout, offset `+0x78` is `GPT_CNT_REG(7)`. However, the active DT compatible
for this address is `mediatek,mt6765-timer` (SYST), and `mtk_syst_init()` uses
only `SYST_CON=+0x40` and `SYST_VAL=+0x44`; the source does not establish that
the generic GPT7 layout is present/usable in this SoC's SYST resource. The
LK's writes `1 -> 0x11 -> 0` therefore suggest, but do not prove, a GPT7
counter-related operation. This remains a named hypothesis pending
chip-specific register documentation or matching shipped-kernel evidence.

The stock Android `/proc/interrupts` snapshot labels the System Timer as GICv3
hardware IRQ 309, while LK helper receives ID 316. This argues against casually
calling 316 the Linux SYST interrupt, but does not identify LK's IRQ source;
the captures are separate execution contexts and need not use the same active
timer channel. No source or runtime behavior was changed.

Inputs for this bounded cross-check: active `timer-mediatek.c` SHA-256
`70fad6e99e4dab0b50b7797e71e5d9f9d51b95bcb8bc96dbeea9d10ddca3c61d`;
effective-DT inventory SHA-256
`7684992740f8e20ee93e57c8bc4c5ca8c4862163cc53ee24b6a3c88fd2e5280c`;
stock interrupts snapshot SHA-256
`037687fc39d701d94980938d3572cae1d8a9e48d5f7c566e22437573a85c9050`.

### Cross-chip register-map corroboration: SYST channel 7 — 2026-12-05

A public MediaTek MT7986 reference manual identifies `0x10017078` as
`CNTTVAL7_CON` (System Counter Timer 7 control) and `0x1001707c` as
`CNTTVAL7` (its down-counter value). It assigns control bits 0/1/4 to timer
enable, IRQ enable and IRQ status. This is an unrelated MediaTek SoC, so it is
architecture corroboration only; it cannot establish the exact MT6877
register naming/semantics. Nevertheless, it matches the shipped LK address
exactly and is a closer interpretation than the earlier generic-GPT7-counter
guess: LK's `0x10017078` writes target a plausible system-timer-7 control
register, while the neighboring value register at `+0x7c` is untouched in
this helper.

Combined evidence: LK code masks GIC ID 316, writes the ID to `ICC_EOIR1`, then
executes control values `0x01 -> 0x11 -> 0x00` at `0x10017078`; the stock
Android capture reports the Linux SYST interrupt as hwirq 309. Consecutive
IDs 309..316 could correspond to SYST channels 0..7, but this sequence is an
inference because no BL8000 DT mapping or MT6877 reference confirms that IRQ
assignment. The observed values turn timer 7 on, set the documented bit 4,
then write zero on the cross-chip map; exact bit-4 write behavior and why LK
performs this sequence remain unverified for BL8000. Do not convert this into
a source-function name or change the Linux driver based on the donor manual.

### Exact stock SYST next-event callback — 2026-12-05

Used the persistent corrected Ghidra project read-only (`-noanalysis`) to
export the exact stock callback, not only compare against Linux C. KALLSYMS
identifies `mtk_syst_clkevt_next_event` at VA `0xffffff8008e5b848` (Image
offset `0x00ddb848`) and `mtk_syst_init` at `0xffffff8009c80c60` (offset
`0x01c00c60`). The pseudocode export
`early-boot/stock-timer-syst-callbacks-export-20261205.c` (SHA-256
`bfb50de8e5015081a7b32cd9048664da3c8203f6114f0d0f3ead053e33995683`)
confirms the callback ABI is `(ticks, clock_event_device *)`; its
`timer_of` base is loaded from the enclosing object and the code writes `1`
to base `+0x40`, writes `ticks` to base `+0x44`, then writes `3` to base
`+0x40`, with `DSB SY` barriers between the operations. This is the exact
stock SYST event-start sequence and agrees with active source definitions
`SYST_CON=+0x40`, `SYST_VAL=+0x44`, `SYST_CON_EN=1`,
`SYST_CON_EN|SYST_CON_IRQ_EN=3`.

The independent stock callback evidence confirms that LK's `+0x78` writes
are not the SYST CON/VAL accesses used by Linux. It does **not**, by itself,
name the LK register. The active generic GPT macro also happens to map
`GPT_CNT_REG(7)` to `+0x78`, but that is not evidence that this is a GPT
counter on the selected SYST block. The cross-chip SYST channel-7 control
register comparison below is a better-matching hypothesis, still unconfirmed
for MT6877. Saved stock Image SHA-256 remains
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`; no
Ghidra database mutation or build/test/device/flash was performed.

### BL8000 DT interrupt-number correction — 2026-12-05

The earlier observation that `/proc/interrupts` shows `GICv3 309` while LK
passes interrupt ID 316 is not evidence against a shared SYST channel block.
The retained factory base-plus-overlay FDT
`lk-main-dtb-overlay0-20261130.fdt` (SHA-256
`16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`) gives
`sys_timer@10017000` compatible `mediatek,sys_timer mediatek,mt6765-timer`,
`reg = <0x0 0x10017000 0x0 0x1000>`, and `interrupts = <0 0x115 4>`. The
GIC interrupt specifier's SPI number 277 plus the GIC INTID base of 32 equals
309, matching the stock `/proc/interrupts` label. The independently retained
#103 base-plus-DTBO candidate FDT has the same interrupt tuple (SHA-256
`f2b49f548f5e9bc904424f0378d08cd54cee071f5fd80e0079468d321d3eaeb1`).

LK's helper passes ID 316 to the GIC mask/EOI helpers, exactly seven above the
Linux SYST INTID 309. Together with LK MMIO offset `+0x78` and the unrelated
MediaTek reference map's channel-7 control register at that offset, this
supports the hypothesis that LK is handling SYST channel 7 in the same
interrupt block. It remains a derived cross-artifact correlation: the BL8000
FDT exposes only the SYST device IRQ tuple, not a per-channel 309..316 map;
the MT6877 register/IRQ mapping and LK helper reachability in #103 are not
directly observed. Preserve that distinction from the DT-proven SPI→INTID
calculation.

### LK GIC helper tail closure — 2026-12-05

The remaining tail at `0x46071a28` in `lk-watchdog-pre-refresh-helper` is a
Thumb-to-ARM interworking thunk: `bx pc` at `0x46071a28`, alignment `nop` at
`+2`, then unconditional ARM branch to `0x46025140`, whose sole instruction
is `bx lr`. The branch at the end of each GIC helper is unconditional, so this
tail simply returns to the helper's caller after the ICENABLER write or
`ICC_EOIR1` instruction. It does not add another register operation or change
the IRQ value. Exact excerpt is
`early-boot/lk-gic-tail-thunk-stock-disassembly-20261205.s`; source payload
SHA-256 remains `be91c7c1827e84b7937f0c1d6e92786cb7a068bc72d13e605e532d801f486564`.
This closes the local call-tail uncertainty only; it does not identify the
MT6877 timer IRQ map or prove attempt-specific reachability.

### Linux timer binding boundary — 2026-12-05

The saved BL8000 node's compatible list includes `mediatek,mt6765-timer`,
which selects the stock `mtk_syst_init` declaration. That path uses the SYST
registers at base `+0x40/+0x44`, requests the node's single DT IRQ (GIC INTID
309), and is confirmed by the exact stock `mtk_syst_clkevt_next_event`
disassembly. The separate generic GPT init is selected by
`mediatek,mt6577-timer`; that compatible is absent from this node. Although
the Linux source's generic arithmetic maps `GPT_CNT_REG(7)` to `+0x78`, it
does not establish that the BL8000 `mt6765-timer` node binds the generic GPT
driver or that Linux uses that register.

This sharpens the remaining LK interpretation: LK's writes at `+0x78` and
IRQ 316 do not match the one Linux SYST event path represented by this DT node
(registers `+0x40/+0x44`, IRQ 309). The SYST-channel-7 hypothesis remains
plausible from the cross-chip map and the seven-ID difference, but no current
BL8000 evidence maps IRQ 316 or names the register at `+0x78`. Do not infer
Linux GPT binding from the `GPT_CNT_REG(7)` arithmetic.

### GIC SPI-specifier vs LK INTID correction (2026-12-05)

The preceding SYST-channel-7 argument used incompatible IRQ number domains
and is superseded. LK helper `0x460598d8` passes `316` to a routine that
directly computes `GICD_ICENABLERn` from `id >> 5` and writes the ID to
`ICC_EOIR1`; that value is a GIC interrupt ID (INTID). Linux DT `GIC_SPI N`
stores SPI number `N`, and this tree's `drivers/irqchip/irq-gic-v3.c` maps it
to hwirq/INTID `N + 32` (`gic_irq_domain_translate`). Therefore the BL8000
`iommu0` DT tuple `<0 0x13c 4>` (`GIC_SPI 316`) maps to INTID 348, not LK's
INTID 316. The SYST tuple `<0 0x115 4>` maps to INTID 309. Their raw SPI
numbers and LK's INTID must not be compared as if they shared a domain; the
seven-ID difference provides no channel-number evidence. LK INTID 316 would
correspond to SPI specifier 284 if represented by a GIC SPI node, but no
source attribution for this LK disable/EOI has been established.

Consequently, do not claim LK is servicing SYST channel 7 from IRQ proximity.
The MMIO operation remains direct evidence: LK writes `1`, `0x11`, `0` to
`0x10017078`. Generic MTK GPT layout defines `GPT_CNT_REG(7)` at offset
`0x78`, while the exact factory BL8000 timer binding selects the SYST path at
`+0x40/+0x44`; neither fact alone identifies what LK writes there. Register
semantics, IRQ 316 source, and runtime reachability of this state-loop branch
remain open. The earlier cross-chip SYST channel-7 material is retained as
historical hypothesis only and is not target evidence.

### Active reconstructed-kernel feed path cross-check — 2026-12-05

Rechecked the current target source tree
`sources/linux-4.19.191-stock-reconstruction`, rather than the historical
#103 image config. Its BL8000 defconfig explicitly enables
`CONFIG_WATCHDOG=y`, `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y`, and
`CONFIG_MEDIATEK_WATCHDOG=y` at lines 202–204. This closes the configuration
gate for the intended inherited-WDT path in the current reconstruction.

The reviewed MTK probe marks `WDOG_HW_RUNNING` only when `WDT_MODE.EN` is
already set, programs timeout 31 seconds and reloads the WDT. The reviewed
watchdog cdev registration then starts an immediate hrtimer when
`handle_boot_enabled` is enabled. Its worker pings the MTK callback and
rearms itself: because the MTK descriptor advertises both timeout and
`max_hw_heartbeat_ms` as 31 seconds, the inactive-but-hardware-running path
uses a half-timeout interval of 15.5 seconds. The stock Image/source chain
and the active source expressions agree; this is static scheduling logic,
not an observed timing guarantee under scheduler stalls.

This gives the reconstructed kernel a concrete source/config path to service
an inherited enabled LK watchdog before userspace. It does not show whether
the exact LK handoff left `WDT_MODE.EN` set in historical #103, whose config
had the watchdog disabled, nor prove the cause of #103's reset. The #104
watchdog-enabled capture with repeated MTK ping logs remains corroborating
runtime evidence, not proof for the current unbuilt source tree. No build,
test, boot, device, or flash operation was performed.

## Current stock-reconstruction timer/config gate correction — 2026-12-11

The earlier timer/scheduler delta noted in `diagnostics/watchdog-stock-logic-reconstruction-20261126.md` applies to the separate #91 candidate, whose saved config had `HIGH_RES_TIMERS`, `NO_HZ`, and `PREEMPT` disabled. It must not be generalized to the current `stock-reconstruction` source tree. Its `bl8000_initramfs_defconfig` sets `HIGH_RES_TIMERS=y`, `NO_HZ=y`, `PREEMPT=y`, and `HZ_250=y`, matching the captured factory config. It also sets `WATCHDOG=y`, `WATCHDOG_HANDLE_BOOT_ENABLED=y`, and `MEDIATEK_WATCHDOG=y`, all matching factory. The saved `build/stock-reconstruction-usb-bringup-20261208/.config` contains the same seven values as the current defconfig and factory config. This closes those selected config-intent gates for the current tree; the Dec 8 saved config is not evidence that a kernel built from the later current source state exists, and the defconfig has not been freshly resolved/built here. #103 still had `CONFIG_WATCHDOG` disabled; #104's historical runtime remains corroboration only. No build/test/device/flash action was performed.
