# Factory Type-C switch/mux unregister Image/source review

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`. The
complete saved listing is
`typec-mux-core-get-put-stock-disassembly-20261203.s` (SHA-256
`98868474daf5ea4e5ec6fe9e43480dfc79ac41a2950da072bc4efaf5bda1e819`). It
contains `typec_switch_unregister` at `0xffffff8008cfe0f4` and
`typec_mux_unregister` at `0xffffff8008cfe410`. Active source
`drivers/usb/typec/mux.c` SHA-256 is
`5eb6174fde74efcf6ccd6b1676bca87a1f9682b38ef62f272e627e4c83d035b2`.

## Checked branch

Each Image helper first returns for a NULL handle. It next checks the standard
error-pointer range; error pointers also return without a call. For a non-NULL,
non-error handle, it calls `device_unregister()` with the same child-device
pointer, then returns. The active source's `!IS_ERR_OR_NULL(handle)` guard and
`device_unregister(&handle->dev)` call match both bodies at
`mux.c:159-164,343-348`.

No additional references, pseudocode, or table were needed to decide these
short branches; the saved raw listing fully contains them. No source
discrepancy or patch was found. This confirms the generic switch unregister
rollback target used by the MTK mux-switch probe, but does not prove runtime
device removal or release callback execution. Static only; no build, test,
configuration generation, device access, boot, or flash.
