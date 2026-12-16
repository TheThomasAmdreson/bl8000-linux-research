# MTU3 endpoint/FIFO memory initialization review

## Evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Stock body is compiler-expanded into `ssusb_gadget_init()` (`ssusb-gadget-init-stock-disassembly-20261202.s`, Image VA `0xffffff8008ca67dc..0xffffff8008ca70b8`).
- Source: `drivers/usb/mtu3/mtu3_core.c`, `mtu3_mem_alloc()` and `get_ep_fifo_config()`; `mtu3_qmu_init()` has its own bounded review.

## Image-derived layout and decisions

- Reads `CAP_EPINFO`, extracts TX count from bits 0–4 and RX count from bits 8–12, then uses `min(TX,RX)+1` endpoints. It allocates `2*num_eps` endpoint records. Correction from the raw listing: `0x1b0` is the combined IN+OUT allocation per endpoint number; each record stride is `0xd8`, with `in_eps` at the allocation base and `out_eps` at `base + num_eps*0xd8`. Thus the Image's `num_eps*0x1b0` allocation equals `2*num_eps*0xd8`, matching the source expression `kcalloc(num_eps * 2, sizeof(*ep_array), ...)` at the source-semantic level. EP0 is `in_eps[0]`, gets the MTU pointer and endpoint number zero. For endpoint indices 1 onward, the source's TX/RX FIFO pointers are initialized; the assembly's repeated endpoint-field writes are consistent with the source's slot-dependent offsets. Exact compiler record-layout validation remains open.
- FIFO unit is 512 bytes. When the packed `is_u3_ip` flag is set, TX and RX use independent capability registers, base zero, and limits `cap/512`; slot value is 2. The source zeros each 128-bit FIFO bitmap.
- For U2-only IP, EP0 reserves 64 bytes; TX limit is `(TX capability/512)/2`; RX starts after the TX partition and has the same limit; slot value is 1. The Image stores these field values and clears both bitmap words, matching the two source branches.
- Calls `mtu3_qmu_init()` after endpoint/FIFO setup. If QMU pool creation fails, it frees the endpoint array and returns the error; this matches `mtu3_mem_alloc()`.

The branch, size, and field-offset evidence agrees with the active source's constants and assignments. This confirms the low-level endpoint-memory setup used before UDC registration, but does not establish run-time capability-register values for attempt #103. Queue transfer programming, endpoint allocation/use/free lifecycle, and all MTU3 source/compiler parity remain open. No build or device operation was performed.
