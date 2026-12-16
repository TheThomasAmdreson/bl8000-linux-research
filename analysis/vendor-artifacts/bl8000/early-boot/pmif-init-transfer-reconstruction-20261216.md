# PMIF init and transaction reconstruction follow-up

Factory Image SHA256 d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35.

Read 0xffffff8008c5a7a8 and write 0xffffff8008c5a9b4: bounded command disassembly confirms SWINF/PMIF ID bounds <=3, SID <=15, command-class decode, four-byte data-window copy ((len-1)&3)+1 and SWINF stride0x40. Existing command implementation retains those operations. Reconstruction wrappers deliberately split commands at four bytes; added validation of the original SPMI transaction prevents invalid opcode/length/address series. This is a safe adaptation, not factory behavior. Write does not wait for final completion, matching factory command behavior.

Factory pmif_spmi_enable_m_v1 0xffffff8008c5b2e4 writes INF_EN/ARB_EN=0x2f6, TIMER_CTRL=3, INIT_DONE=1; active function matches. Factory calibration 0xffffff8008c5b3a0 writes SPMI_MST_SAMPL=0x11, matching dly0/pol1. Factory master init 0xffffff8008c5b3c0..b464 writes keyed reset0x85000018, clock clear0x9700, update BIT30, reset release0x85000000, RCS=0x14|mstid, request enable. Active function matches; source comments now identify those exact entries.

Factory probe at 0xffffff8008c59a24 selects shared match data; reconstructed source deliberately allocates per-controller arb state. Probe function configures clocks, SWINF and PMIF before wakeup/mutex/controller callbacks. Active ordering: PMIF/providers mapping → clocks → PMIF init → wakeup/mutex → master mapping/group/calibration → IRQ lookup → spmi_pmif_dbg_init → managed debug cleanup → IRQ requests → controller add → attributes. Debug context exists before IRQ handlers can dump registers. Factory near 0xffffff8008c5a124 initializes debug before IRQ publication too, but maps the master later on a branch; reconstruction moves master mapping earlier so debug setup has complete MMIO.

Previously verified register arrays and MT6877 match table route are reused. Complete instruction parity of every clock/error/IRQ path is not claimed. No compile, build or device operations.
