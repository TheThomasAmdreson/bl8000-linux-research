# Ghidra raw Image import attempt — 2026-12-01

Target: `../vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Requested procedure: `driver_probe_device`  
Import mapping: raw ARM64, file offset 0 → `0xffffff8008080000`.

## Result

The Image was not accepted by the ELF-format route, so a read-only Ghidra raw-binary session was opened using the address mapping already used by the project's Image listings. The `analyze_function(driver_probe_device)` request ended with the client error `timed out awaiting tools/call after 450s`; it returned no procedure dossier, pseudocode, CFG, or new binary evidence. The session was then closed without saving a snapshot.

This timeout is a tooling/import limitation, not evidence about `driver_probe_device`. Continue from the retained exact-Image listing `driver-probe-device-stock-disassembly-20261201.s` and the existing annotated driver-core audit. Do not infer that analysis stopped at a specific function or that the candidate source differs based on this failed request.

No target bytes were modified. No build, test, or device operation was performed.
