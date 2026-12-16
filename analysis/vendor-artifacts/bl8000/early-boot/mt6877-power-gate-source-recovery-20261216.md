# MT6877 SCPSYS power gate source recovery

Restored clk-mt6877-pg.c, shared spinlock getters clk-mtk-v1.c/.h, and COMMON_CLK_MT6877 object linkage. Source comparator is Xiaomi Ruby; existing pg.h retained. Companion clkchk source/header restoration belongs to parent.

Factory probe VA 0xffffff80086ca5f0 maps four resources indices 0..3, stores SPM/infracfg/infra/infra_pdn bases and checks mappings before allocating the clock table. Factory init 0xffffff8009c5b1f4 is arch init; source uses arch_initcall_sync. Added an allocation-failure check before init_clk_scpsys (explicit integration improvement).

Factory scp_clks Image offset 0x1d867a8 has 21 entries, stride 48. Names/IDs/subsystem IDs/parent relationships were decoded: MD6/0, CONN7/1, DISP13/7, MFG0..5 ids0..5/sys15..20 (MFG1..5 parent MFG0), ISP0 8/2, ISP1 9/3, IPE10/4, VDEC11/5, VENC12/6 (all parent DISP), AUDIO14/8, ADSP15/9, CAM16/11 parent DISP, RAWA17/12 RAWB18/13 CSI19/14 parent CAM, APU20/10. These match the comparator table and existing dt-binding/subsys enums.

Bounded raw mtcmos MD1 power sequence at 0xffffff80086c2530 shows the on path clearing low isolation bits at SPM+0xee8 and using SPM+0xe00, consistent with source definitions. Whole-driver parity of all thousands of register operations and polling paths remains unverified. No build, config generation or device operations.

## Focused factory control-flow restoration

Decoded complete enable_subsys interval 0xffffff80086c7ae4..0xffffff80086c7cd8 and disable_subsys 0xffffff80086c8770..0xffffff80086c8950. Verified allow[] early exit; action0 prepare/unprepare and action1 enable/disable dispatch; warning of nonzero callback result; clock-lock boundaries; after_on forward callback walk after releasing clock lock; before_off reverse walk before acquiring clock lock; subsystem SWCG check before power disable. These candidate branches matched; no invented semantic edits were made.

One real correction reverses an earlier reconstruction change: removed the probe ENOMEM early return after alloc_clk_data. Factory 0xffffff80086ca6ac and 0xffffff80086ca70c..718 both join the individual-gate registration loop even when table allocation failed (table pointer NULL). init_clk_scpsys registers all individual clocks and conditionally publishes table entries. Restored that permissive factory flow, retaining its limitations rather than claiming the previous guard was stock. Source comments identify callback lock separation and allocation path. Probe mapping/registration/APU initialization remain bounded static coverage; all low-level polling functions are not thereby proven.

## MD1/CONN/DISP/AUDIO/ADSP MMIO and polling

Decoded both power and bus-protection paths for all five assigned domains, not just table metadata. MD1 bus @86c1ef8 uses infra+2a0 mask80 and +b84 mask1010004 with status+228/+b90; release +b88 then +2a4, no release ack wait. MD1 power @86c2530 uses SPM+e00 and buck+ee8; only primary status+ef0 bit0, and the power-on loop intentionally has no ram_console_update call.

CONN bus @86c2734 uses masks42000 then84000 at infra+2a0, polls+228, reverses clear order at+2a4; extra debug step retained. CONN power @86c28dc uses SPM+e04, paired primary/secondary status+ef0/+ef4 bit1 with short-circuit order, clears clock-disable and isolation only after both on acknowledgements.

DISP bus @86c40e4 sets MM protect+2d4 mask5015405, base protect+2a0 mask40, MM protect+2d4 maska02800a, then SPM+e48 SRAM PDN bit8 and ACK bit12. Release clears SRAM PDN and waits ACK clear before +2a4 mask40, +2d8 maska02800a, +2d8 mask5015405. DISP power @86c43b0 uses paired status bit18.

AUDIO bus @86c4608 uses infra+714 mask10, status+724 bit4, SPM+e54 SRAM PDN8/ACK12; release waits SRAM ACK clear before infra+718. AUDIO power @86c47dc uses paired status bit21.

ADSP dormant bus @86c4a34 uses infra+714 mask8, status+724 bit3; SPM+e58 SRAM_SLEEP_B9/ACK13 with inverse down polarity, and on waits ACK set before release+718. Power @86c4c08 sets SRAM_CKISO5, clears ISOINT_B6, delays 1us before generic down; paired power status bit22; SOC buck isolation+eec bit0 after down and before on; on restores reset before 1us/ISOINT_B6/1us/CKISO5 clear. All these MMIO masks, ordering and polling loop conditions already matched the restored candidate. No behavioral discrepancy was found in the ten assigned functions, so no artificial behavioral patch was made; factory address annotations now mark the examined source routines. Shared ram_console_update diagnostics and other domains remain outside this coverage. No builds.
