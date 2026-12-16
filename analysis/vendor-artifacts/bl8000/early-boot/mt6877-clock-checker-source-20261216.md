# MT6877 clock and power-domain integration, 2026-12-16

Restored clkchk.c, clkchk-mt6877.c, clkchk.h, clkchk-mt6877.h and clkdbg.h, connected to the separately restored SCPSYS PG driver and frequency meter. clkdbg runtime objects are not enabled because the factory configuration disables DEBUG_FS. Shared fmeter types are centralized in clk-fmeter-types.h.

Factory get_mt6877_all_reg_bases (0xffffff80086cadc0) returns 0xffffff8009e07c10, and get_mt6877_all_reg_names (0xffffff80086cadcc) returns 0xffffff8009e08050. All 33 source regbase physical addresses, names and power-domain strings agree with the factory table, stride 32. Factory clkchk_platform_init (0xffffff8009c5b214) calls init_regbase, processes the subsystem SWCG list with stride24, then passes cfg at 0xffffff8009e09118 to clkchk_init. The source follows that initialization order. Individual checker and power transitions are comparator-based candidates, not fully proven instruction-equivalent.

Also restored clk-bringup.c and its Kbuild route. Captured DT contains mediatek,clk-bring-up. Factory bring_up_probe at 0xffffff80080bde30..0xffffff80080bdf74 counts phandle clocks, gets them by index, prepares/enables available clocks, logs missing/deferred handles and returns the last enable error. Its behavior and lifetime-held clock references are retained.

Deliberate checker integration differences: explicit kernel headers, shared guarded types, allocation failure checks, ignoring absent clocks when attaching notifiers, and rejecting dumps of an unmapped selected subsystem. No build, compilation, configuration generation or phone operation was performed.
