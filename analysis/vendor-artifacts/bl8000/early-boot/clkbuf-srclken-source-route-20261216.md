# MT6877 clock-buffer route

Factory Image SHA256 d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35.
The embedded factory config has CONFIG_MTK_SRCLKEN_RC unset. Do not enable srclken_rc_v1 merely because MACH_MT6877 is enabled.
CONFIG_MTK_PLATFORM is mt6853; clkbuf_v1/Makefile already routes to the existing mt6853 implementation and its existing headers. No platform source was absent in this bounded route.

Factory mtk_clk_buf_probe at 0xffffff8008917bc0 was disassembled through its complete return at 0xffffff8008917c74. Its bringup branch, initialized guard, DT map, dump, fs init, PMIC legacy-versus-regmap dispatch, swctrl/wrap/post-init calls and final flag correspond to the existing mtk_clkbuf_ctl.c sequence. The factory optimizes the is_clk_buf_from_pmic() predicate to true in this image. This is entry-flow evidence, not full subsystem parity.

Required integration in base/power/Makefile: add obj-$(CONFIG_MACH_MT6877) += clkbuf_v1/ within the existing non-FPGA block. The parent owns that file. No source body changes were necessary in this bounded task. No build, compile or device operations were run.
