# Factory `xhci_stream_id_to_ring()` versus active source

## Identity and evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`.
- Exact KALLSYMS symbol `xhci_stream_id_to_ring`, address `0xffffff8008cb80a4`, body `0xffffff8008cb80a4..0xffffff8008cb80e3`.
- Ghidra export `xhci-stream-id-to-ring-ghidra-evidence-20261215.txt`, SHA-256 `b700d646bef27bbb9bb3bbf0c2173f9e37549aa162a7f8c5953f80a54e09569d`, includes raw instructions, pseudocode and direct references. Three incoming refs are recorded (two direct calls and one data ref); computed/indirect refs are not excluded.
- Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/host/xhci-mem.c`, SHA-256 `7e626269c064635967389760adbbb50dd8146eb67026294c700c611e0dbe2eba`, lines 586–601.

## Compared behavior

The function computes the endpoint slot from `(dev, ep_index)`. `stream_id == 0` returns the endpoint's ordinary ring immediately, without requiring stream metadata. For nonzero IDs, a NULL `stream_info` returns NULL; then `stream_id >= num_streams` also returns NULL; otherwise it returns `stream_rings[stream_id]`. The Image's unsigned `cmp`/`b.ls` range check implements the same inclusive rejection boundary (`num_streams <= stream_id`). All branches match the active source at bounded control-flow scope.

This establishes only the static lookup result for its inputs. It does not show what `stream_info` or `num_streams` held at runtime, whether a ring exists on the device, or whether the returned ring was usable. No source discrepancy or patch was found.
