# MTU3 QMU reviewed source migrated to primary tree

Date: 2026-12-02

## Discovered source gap

The bounded QMU reviews in this directory had been performed against
`sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_qmu.c`,
but the primary `sources/linux-4.19.191-kernel6` tree still contained its
older donor version. In particular, that file called `qmu_calc_checksum()`
for ordinary TX/RX descriptors and again after the TX ZLP bypass update. The
exact Image listings reviewed in `mtu3-gadget-qmu-queue-source-review-20261202.md`
and `mtu3-qmu-isr-source-review-20261202.md` show no checksum calculation or
checksum-byte store at those sites: ordinary descriptors retain the zero byte
from descriptor initialization, and the ZLP exception sets BPS and HWO in one
flag update while preserving the checksum byte.

## Migration and verification

Copied the already reviewed `mtu3_qmu.c` into the primary kernel6 tree. The
source SHA-256 now matches the reviewed reconstruction file exactly:

`18c08f0fee1779161dcf961f4b5d3d3e27d3bb2c8f6a89f933817fce75179eb5`

The active primary file now uses `smp_mb()` before setting HWO for TX and RX,
performs the combined `GPD_FLAGS_BPS | GPD_FLAGS_HWO` update in the TX ZLP
handler, and includes the already reviewed QMU tracepoints. A direct search
confirms no remaining `qmu_calc_checksum`, `gpd->chksum`, or
`gpd_current->chksum` references in this file. The trace definitions and
Makefile wiring were previously migrated with the MTU3 role-switch slice.

This migration brings the QMU source reviews for pool initialization,
descriptor publication, queueing, start/stop/flush, and ISR into the primary
source line. It does not establish complete register-helper/CFI or compiler
parity, whole-controller dependency closure, #103 endpoint attribution, or
object-byte identity. Static source migration only; no build, test, device
operation, or flash was performed.
