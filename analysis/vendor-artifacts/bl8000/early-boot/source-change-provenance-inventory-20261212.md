# Source-change provenance inventory — 2026-12-12

## Why this inventory exists

At the time this inventory was first made, the active reconstruction tree had no
Git metadata. The preserved comparison tree is
`sources/linux-4.19.191-kernel103-baseline/linux-4.19.191-kernel70-usb`; comparing
its current files with `sources/linux-4.19.191-stock-reconstruction` found **209
changed C/header/assembly/device-tree/config paths**. This is a content comparison,
not a historical patch log: it does not prove that every difference was introduced
for attempt #103, nor that the comparison tree is a pristine parent of the active
tree. The original intent/provenance of each old delta cannot be recovered from
these two snapshots alone.

After this inventory, a local repository was initialized in the active source
tree. Commit `bd97461e952e2488210f183674952aecb99cbe02` is explicitly an
unclassified starting snapshot; tag `audit-start-unverified-20261212` points to
it. This creates a forward history and does not change the limits above.

## Evidence-backed corrections checked in this pass

These entries have dedicated factory-Image reviews that identify the binary and
specific instructions/call edges. #103 behavior is not their acceptance criterion.

| Active source correction | Factory evidence | Current file SHA-256 |
|---|---|---|
| `drivers/usb/mtu3/mtu3_plat.c::ssusb_ip_sw_reset`: set `CTRL2.DEV_PDN` after reset pulse | `ssusb-ip-sw-reset-image-source-review-20261211.md`; factory Image SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`, function offset `0xc22ae4` | `956944f0b1b1b9f8b65ac09a9becb38cf69ceba2dbaa69498ccfd200dfce3953` |
| `drivers/usb/mtu3/mtu3_plat.c::mtu3_suspend/resume`: SMC request ordering, PHY-error unwind, and suspend `ssusb_ip_sleep()` call | `mtu3-system-pm-image-source-review-20261211.md`; saved Image exports and addresses recorded there | same file hash above |
| `drivers/of/platform.c::of_platform_device_create_pdata`: ignored-result `of_reserved_mem_device_init_by_idx(dev, node, 0)` between MSI setup and `of_device_add` | `of-platform-device-create-pdata-image-source-review-20261212.md`; Image offset `0xdf2c64` | `78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e` |

## Classification limits and rule for continuing

The entries above establish those bounded corrections only. The remaining changed
paths have **not** been classified by this inventory; their presence in the active
tree is not proof of factory parity. Before treating any such behavior as restored,
compare that function/branch with the hash-identified factory Image and relevant
factory KALLSYMS/FDT/DTBO/LK/config provenance. Xiaomi or experiment-#103 sources
and logs may guide navigation, but cannot establish BL8000 behavior. Do not remove
an unclassified change merely because provenance is missing; first determine its
factory behavior and the source consequence.

For forward traceability, make one focused commit per Image-backed source
correction, with the evidence report and binary hash referenced in the commit.
The baseline provides prospective history; it cannot reconstruct the missing
historical sequence.

## Changed source/config paths relative to the comparison snapshot

- `arch/arm64/include/asm/device.h`
- `arch/arm64/include/asm/topology.h`
- `arch/arm64/kernel/setup.c`
- `arch/arm64/mm/dma-mapping.c`
- `arch/arm64/mm/mmu.c`
- `block/bio.c`
- `block/blk-core.c`
- `block/blk-merge.c`
- `block/bounce.c`
- `drivers/acpi/device_pm.c`
- `drivers/android/binder.c`
- `drivers/android/binder_alloc.c`
- `drivers/android/binder_alloc.h`
- `drivers/base/arch_topology.c`
- `drivers/base/core.c`
- `drivers/base/dd.c`
- `drivers/base/platform.c`
- `drivers/base/power/wakeup.c`
- `drivers/clk/clk-composite.c`
- `drivers/clk/clk-devres.c`
- `drivers/clk/clk-divider.c`
- `drivers/clk/clk-fixed-factor.c`
- `drivers/clk/clk-fixed-rate.c`
- `drivers/clk/clk-fractional-divider.c`
- `drivers/clk/clk-gate.c`
- `drivers/clk/clk-mux.c`
- `drivers/clk/clk-xgene.c`
- `drivers/clk/clk.c`
- `drivers/clk/mediatek/clk-cpumux.c`
- `drivers/clk/mediatek/clk-gate.c`
- `drivers/clk/mediatek/clk-gate.h`
- `drivers/clk/mediatek/clk-mtk.c`
- `drivers/clk/mediatek/clk-mtk.h`
- `drivers/clk/mediatek/clk-pll.c`
- `drivers/cpufreq/cpufreq.c`
- `drivers/cpuidle/cpuidle.c`
- `drivers/gpu/drm/mediatek/mtk_cec.c`
- `drivers/gpu/drm/mediatek/mtk_disp_color.c`
- `drivers/gpu/drm/mediatek/mtk_disp_ovl.c`
- `drivers/gpu/drm/mediatek/mtk_disp_rdma.c`
- `drivers/gpu/drm/mediatek/mtk_dpi.c`
- `drivers/gpu/drm/mediatek/mtk_dpi_regs.h`
- `drivers/gpu/drm/mediatek/mtk_drm_crtc.c`
- `drivers/gpu/drm/mediatek/mtk_drm_crtc.h`
- `drivers/gpu/drm/mediatek/mtk_drm_ddp.c`
- `drivers/gpu/drm/mediatek/mtk_drm_ddp.h`
- `drivers/gpu/drm/mediatek/mtk_drm_ddp_comp.c`
- `drivers/gpu/drm/mediatek/mtk_drm_ddp_comp.h`
- `drivers/gpu/drm/mediatek/mtk_drm_drv.c`
- `drivers/gpu/drm/mediatek/mtk_drm_drv.h`
- `drivers/gpu/drm/mediatek/mtk_drm_fb.c`
- `drivers/gpu/drm/mediatek/mtk_drm_fb.h`
- `drivers/gpu/drm/mediatek/mtk_drm_gem.c`
- `drivers/gpu/drm/mediatek/mtk_drm_gem.h`
- `drivers/gpu/drm/mediatek/mtk_drm_plane.c`
- `drivers/gpu/drm/mediatek/mtk_drm_plane.h`
- `drivers/gpu/drm/mediatek/mtk_dsi.c`
- `drivers/gpu/drm/mediatek/mtk_hdmi.c`
- `drivers/gpu/drm/mediatek/mtk_mipi_tx.c`
- `drivers/iommu/dma-iommu.c`
- `drivers/iommu/io-pgtable-arm-v7s.c`
- `drivers/iommu/iommu.c`
- `drivers/iommu/mtk_iommu.h`
- `drivers/mailbox/mtk-cmdq-mailbox.c`
- `drivers/md/dm-linear.c`
- `drivers/md/dm-table.c`
- `drivers/md/dm.c`
- `drivers/misc/mediatek/extcon/extcon-mtk-usb.c`
- `drivers/misc/mediatek/extcon/extcon-mtk-usb.h`
- `drivers/misc/mediatek/typec/switch/fusb304.c`
- `drivers/misc/mediatek/typec/switch/mux_switch.c`
- `drivers/misc/mediatek/typec/switch/mux_switch.h`
- `drivers/misc/mediatek/typec/tcpc/inc/tcpci_typec.h`
- `drivers/misc/mediatek/typec/tcpc/tcpc_mt6360.c`
- `drivers/misc/mediatek/typec/tcpc/tcpci_core.c`
- `drivers/misc/mediatek/typec/tcpc/tcpci_timer.c`
- `drivers/misc/mediatek/typec/tcpc/tcpci_typec.c`
- `drivers/of/of_reserved_mem.c`
- `drivers/of/platform.c`
- `drivers/of/property.c`
- `drivers/phy/allwinner/phy-sun4i-usb.c`
- `drivers/phy/amlogic/phy-meson-gxl-usb2.c`
- `drivers/phy/amlogic/phy-meson-gxl-usb3.c`
- `drivers/phy/marvell/phy-mvebu-cp110-comphy.c`
- `drivers/phy/mediatek/phy-mtk-tphy.c`
- `drivers/phy/mediatek/phy-mtk-xsphy.c`
- `drivers/phy/phy-core.c`
- `drivers/phy/qualcomm/phy-qcom-qmp.c`
- `drivers/phy/qualcomm/phy-qcom-qusb2.c`
- `drivers/phy/qualcomm/phy-qcom-ufs-qmp-14nm.c`
- `drivers/phy/qualcomm/phy-qcom-ufs-qmp-20nm.c`
- `drivers/phy/qualcomm/phy-qcom-usb-hs.c`
- `drivers/phy/ti/phy-da8xx-usb.c`
- `drivers/phy/ti/phy-tusb1210.c`
- `drivers/regulator/core.c`
- `drivers/scsi/ufs/ufs-sysfs.c`
- `drivers/scsi/ufs/ufs.h`
- `drivers/scsi/ufs/ufs_quirks.h`
- `drivers/scsi/ufs/ufshcd-pltfrm.c`
- `drivers/scsi/ufs/ufshcd.c`
- `drivers/scsi/ufs/ufshcd.h`
- `drivers/scsi/ufs/ufshci.h`
- `drivers/soc/mediatek/mtk-pmic-wrap.c`
- `drivers/tty/serial/8250/8250_mtk.c`
- `drivers/usb/gadget/composite.c`
- `drivers/usb/gadget/configfs.c`
- `drivers/usb/gadget/function/f_acm.c`
- `drivers/usb/gadget/function/f_mass_storage.c`
- `drivers/usb/gadget/function/f_mass_storage.h`
- `drivers/usb/gadget/function/storage_common.h`
- `drivers/usb/gadget/udc/core.c`
- `drivers/usb/mtu3/mtu3.h`
- `drivers/usb/mtu3/mtu3_core.c`
- `drivers/usb/mtu3/mtu3_dr.c`
- `drivers/usb/mtu3/mtu3_gadget.c`
- `drivers/usb/mtu3/mtu3_gadget_ep0.c`
- `drivers/usb/mtu3/mtu3_host.c`
- `drivers/usb/mtu3/mtu3_hw_regs.h`
- `drivers/usb/mtu3/mtu3_plat.c`
- `drivers/usb/mtu3/mtu3_qmu.c`
- `drivers/usb/mtu3/mtu3_qmu.h`
- `drivers/usb/roles/class.c`
- `drivers/usb/typec/bus.h`
- `drivers/usb/typec/class.c`
- `drivers/usb/typec/mux/pi3usb30532.c`
- `drivers/usb/typec/mux.c`
- `drivers/watchdog/mtk_wdt.c`
- `drivers/watchdog/watchdog_dev.c`
- `fs/buffer.c`
- `fs/crypto/bio.c`
- `fs/crypto/crypto.c`
- `fs/crypto/fscrypt_private.h`
- `fs/crypto/keyinfo.c`
- `fs/crypto/policy.c`
- `fs/direct-io.c`
- `fs/eventpoll.c`
- `fs/ext4/inode.c`
- `fs/ext4/ioctl.c`
- `fs/ext4/page-io.c`
- `fs/ext4/readpage.c`
- `fs/f2fs/data.c`
- `fs/f2fs/f2fs.h`
- `fs/f2fs/file.c`
- `fs/f2fs/super.c`
- `fs/iomap.c`
- `fs/pstore/ram.c`
- `fs/super.c`
- `include/linux/arch_topology.h`
- `include/linux/bio.h`
- `include/linux/blk_types.h`
- `include/linux/blkdev.h`
- `include/linux/cgroup.h`
- `include/linux/cgroup_subsys.h`
- `include/linux/clk-provider.h`
- `include/linux/clk.h`
- `include/linux/cpufreq.h`
- `include/linux/cpuidle.h`
- `include/linux/cpumask.h`
- `include/linux/cpuset.h`
- `include/linux/device-mapper.h`
- `include/linux/device.h`
- `include/linux/dma-mapping.h`
- `include/linux/fs.h`
- `include/linux/fscrypt.h`
- `include/linux/fscrypt_notsupp.h`
- `include/linux/fscrypt_supp.h`
- `include/linux/fwnode.h`
- `include/linux/iommu.h`
- `include/linux/ioport.h`
- `include/linux/kobject.h`
- `include/linux/lsm_hooks.h`
- `include/linux/mailbox/mtk-cmdq-mailbox.h`
- `include/linux/phy/phy.h`
- `include/linux/pm_wakeup.h`
- `include/linux/printk.h`
- `include/linux/regulator/driver.h`
- `include/linux/sched/cpufreq.h`
- `include/linux/sched/sysctl.h`
- `include/linux/sched.h`
- `include/linux/security.h`
- `include/linux/timer.h`
- `include/linux/usb/composite.h`
- `include/linux/usb/gadget.h`
- `include/linux/usb/typec_mux.h`
- `include/linux/workqueue.h`
- `include/soc/mediatek/smi.h`
- `include/trace/events/sched.h`
- `include/uapi/linux/android/binder.h`
- `include/uapi/linux/magic.h`
- `include/uapi/linux/sched/types.h`
- `include/uapi/linux/sched.h`
- `init/main.c`
- `kernel/cgroup/cgroup.c`
- `kernel/cgroup/cpuset.c`
- `kernel/fork.c`
- `kernel/printk/printk.c`
- `kernel/sched/core.c`
- `kernel/sched/cpufreq_schedutil.c`
- `kernel/sched/deadline.c`
- `kernel/sched/fair.c`
- `kernel/sched/features.h`
- `kernel/sched/idle.c`
- `kernel/sched/rt.c`
- `kernel/sched/sched.h`
- `kernel/sched/stop_task.c`
- `kernel/sched/topology.c`
- `kernel/sysctl.c`
- `security/security.c`
- `security/selinux/hooks.c`
