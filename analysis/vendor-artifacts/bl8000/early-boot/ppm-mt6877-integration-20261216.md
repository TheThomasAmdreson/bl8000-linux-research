# MT6877 PPM integration correction

Corrected ppm_v3/src/mach/Makefile to select mt6877 for MACH_MT6877 before falling back to CONFIG_MTK_PLATFORM (mt6853). Previously the top source compilation used mt6877 headers but the platform objects came from mt6853. Also made the final source include fallback mutually exclusive with MT6877.

Factory ppm_platform_init 0xffffff800890f590..0xffffff800890f5dc registers a CPUFREQ transition notifier then cpuhp callbacks with state 0x43, matching the existing MT6877 function sequence. Existing cpufreq_v1/src/v2/mtk_cpufreq_api.c implements mt_cpufreq_get_cur_phy_freq_no_lock and mt_cpufreq_find_Vboot_idx; no replacement dummy API was introduced.

Parent must connect obj-$(CONFIG_MACH_MT6877) += ppm_v3/ in base/power/Makefile. This fixes concrete routing, not all PPM source parity. COBRA power tables and all policy callbacks have not been compared completely. No build, compile or device operation.
